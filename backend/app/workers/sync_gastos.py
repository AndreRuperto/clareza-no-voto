import asyncio
import hashlib
import logging
from collections import Counter
from datetime import date, timedelta

import httpx
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import DBAPIError

from app.core.config import settings

logger = logging.getLogger(__name__)


# A cota aceita nota até 90 dias depois da despesa, e a Câmara ainda corrige lançamentos do ano
# que fechou. Até o fim de março a rotina diária relê também o ano anterior (ADR 009).
ULTIMO_MES_DE_RELEITURA = 3
PRAZO_DAS_NOTAS = timedelta(days=90)


def _hoje() -> date:
    return date.today()


def _ano_corrente() -> int:
    return _hoje().year


def _anos_a_reler() -> list[int]:
    """Anos que a rotina diária relê: o corrente e, de janeiro a março, também o anterior."""
    hoje = _hoje()
    if hoje.month <= ULTIMO_MES_DE_RELEITURA:
        return [hoje.year - 1, hoje.year]
    return [hoje.year]


def valor_gasto(raw: dict) -> float:
    """Quanto a despesa custou à cota: valor do documento menos a glosa.

    A API da Câmara publica `valorLiquido` com o sinal trocado em boa parte das despesas
    (nota de R$ 589 sem glosa sai como -589), mas o módulo bate sempre com documento - glosa.
    O sinal certo vem do documento: ele só é negativo em compensação de bilhete aéreo.
    """
    doc = raw.get("valorDocumento")
    if doc is None:
        return float(raw.get("valorLiquido") or 0)
    return round(float(doc) - float(raw.get("valorGlosa") or 0), 2)


def _texto(v) -> str | None:
    return None if v in (None, "") else str(v)


def parse_gasto(raw: dict, politico_id: int) -> dict:
    parcela = raw.get("parcela")
    return {
        "politico_id": politico_id,
        "data": date.fromisoformat(raw["dataDocumento"].split("T")[0]) if raw.get("dataDocumento") else None,
        "valor": valor_gasto(raw),
        "categoria": raw.get("tipoDespesa"),
        "fornecedor": raw.get("nomeFornecedor"),
        "cnpj_fornecedor": raw.get("cnpjCpfFornecedor"),
        "documento_url": raw.get("urlDocumento"),
        "cod_documento": _texto(raw.get("codDocumento")),
        "cod_lote": _texto(raw.get("codLote")),
        "parcela": int(parcela) if parcela is not None else None,
        "num_documento": _texto(raw.get("numDocumento")),
    }


def _base_lancamento(raw: dict) -> str:
    """Tudo o que a Câmara publica para identificar o lançamento.

    `codDocumento` + `parcela` sozinhos não bastam: a compensação de uma passagem sai com o mesmo
    código do bilhete, e há lançamentos com código 0 (ADR 005).
    """
    partes = (
        raw.get("codDocumento"), raw.get("codLote"), raw.get("parcela"), raw.get("numDocumento"),
        raw.get("dataDocumento"), raw.get("valorDocumento"), raw.get("valorGlosa"),
        raw.get("ano"), raw.get("mes"), raw.get("cnpjCpfFornecedor"), raw.get("tipoDespesa"),
    )
    return "|".join("" if p is None else str(p) for p in partes)


def ids_lancamento(raws: list[dict]) -> list[str]:
    """Um id por lançamento, na ordem de `raws`.

    Lançamentos idênticos em tudo (três passagens iguais no mesmo dia, por exemplo) são reais e
    contam separados: cada um recebe o número da sua ocorrência. Como são idênticos, não importa
    qual fica com qual número, e o id não muda entre rodadas.
    """
    vistos: Counter[str] = Counter()
    ids = []
    for raw in raws:
        h = hashlib.sha1(_base_lancamento(raw).encode("utf-8")).hexdigest()[:40]
        ids.append(f"{h}:{vistos[h]}")
        vistos[h] += 1
    return ids


TENTATIVAS = 3
# 100 itens por página: 200 páginas são 20 mil despesas de um deputado num ano, muito acima do real.
# Se a Câmara mandar "next" para sempre (link em loop), o job para com erro em vez de girar sem fim.
MAX_PAGINAS = 200


class PaginacaoSemFim(RuntimeError):
    """A Câmara continuou mandando "next" depois de MAX_PAGINAS páginas."""


class ConsultasFalharam(RuntimeError):
    """Parte dos parlamentares ficou sem os gastos do ano porque a consulta à Câmara falhou.

    Os outros já foram gravados; o erro existe para o job não terminar "ok" com buraco nos dados.
    """

    def __init__(self, ano: int, ids: list[str], total: int):
        self.ids = ids
        mostra = ", ".join(ids[:10]) + (" …" if len(ids) > 10 else "")
        super().__init__(f"Gastos de {ano}: a consulta à Câmara falhou para {len(ids)} de {total} "
                         f"parlamentares (ids na Câmara: {mostra}). Rode de novo para completar.")


async def _get_com_tentativas(client: httpx.AsyncClient, url: str, params: dict) -> httpx.Response:
    """A API da Câmara às vezes demora ou devolve 5xx; tenta de novo antes de desistir."""
    for tentativa in range(1, TENTATIVAS + 1):
        try:
            response = await client.get(url, params=dict(params))
            response.raise_for_status()
            return response
        except httpx.HTTPStatusError as e:
            passageiro = e.response.status_code >= 500 or e.response.status_code == 429
            if not passageiro or tentativa == TENTATIVAS:
                raise
        except httpx.TransportError:
            if tentativa == TENTATIVAS:
                raise
        await asyncio.sleep(2 * tentativa)
    raise AssertionError("inalcançável")


async def fetch_gastos_deputado(id_externo: str, ano: int) -> list[dict]:
    url = f"{settings.CAMARA_API_BASE_URL}/deputados/{id_externo}/despesas"
    params = {"ano": ano, "itens": 100, "pagina": 1, "ordem": "DESC", "ordenarPor": "dataDocumento"}
    all_gastos = []

    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            if params["pagina"] > MAX_PAGINAS:
                raise PaginacaoSemFim(f"Gastos do deputado {id_externo} em {ano}: mais de {MAX_PAGINAS} páginas")
            response = await _get_com_tentativas(client, url, params)
            data = response.json()
            all_gastos.extend(data["dados"])

            links = {link["rel"]: link["href"] for link in data.get("links", [])}
            if "next" not in links:
                break
            params["pagina"] += 1

    return all_gastos


Chave = tuple[int, date, float, str | None]


def _chave(politico_id: int, data: date, valor: float, cnpj: str | None) -> Chave:
    """Chave antiga (ADR 001), usada só para adotar linhas gravadas antes do id_lancamento."""
    return (politico_id, data, round(float(valor), 2), cnpj)


CAMPOS_ATUALIZAVEIS = ("data", "valor", "categoria", "fornecedor", "cnpj_fornecedor", "documento_url",
                       "cod_documento", "cod_lote", "parcela", "num_documento", "ano_competencia",
                       "id_lancamento")


def _igual(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        return a is not None and b is not None and round(float(a), 2) == round(float(b), 2)
    return a == b


def _lancamentos(raws: list[dict], politico_id: int, ano: int) -> list[dict]:
    lancamentos = []
    for raw, id_lanc in zip(raws, ids_lancamento(raws), strict=False):
        p = parse_gasto(raw, politico_id)
        if not p["valor"]:
            continue
        ano_comp = int(raw.get("ano") or ano)
        if p["data"] is None:
            # Sem data do documento (acontece em telefonia): vale o mês de competência
            mes = int(raw.get("mes") or 1)
            p["data"] = date(ano_comp, mes, 1)
        p["ano_competencia"] = ano_comp
        p["id_lancamento"] = id_lanc
        lancamentos.append(p)
    return lancamentos


# Quanto do ano a Câmara pode "retirar" numa rodada antes de a gente desconfiar da resposta
LIMITE_QUEDA = 0.20
MINIMO_PARA_LIMITE = 5  # em anos com poucas linhas, 1 ou 2 retiradas não são suspeitas


async def _gravar_gastos(db, politico_id: int, ano: int, raws: list[dict],
                         suspeitas: list[tuple[int, int]] | None = None) -> tuple[int, int]:
    """Deixa os gastos de um parlamentar num ano igual ao que a Câmara publica, sem apagar a ficha.

    Tudo acontece na transação de quem chama: quem lê a ficha vê o estado antigo ou o novo, nunca zero.
    - lançamento já gravado (mesmo id_lancamento): atualiza no lugar, mantendo `flag_atipico`;
    - linha antiga sem id (gravada pela chave da ADR 001): é adotada pela chave antiga, ou pela chave
      com o sinal invertido (correção da ADR 002);
    - lançamento novo: insere;
    - lançamento gravado que a Câmara não publica mais naquele ano: apaga, a não ser que a resposta
      pareça incompleta (vazia, ou sem mais de 20% do que já estava gravado). Aí nada é apagado e o caso
      vai para `suspeitas` como (retirados, gravados), para o job terminar pedindo revisão.
    Só toca em linhas da Câmara; gastos do Senado do mesmo parlamentar ficam como estão.
    Devolve (novos, corrigidos), onde corrigidos inclui valores mudados e linhas apagadas.
    """
    from app.models.gasto import Gasto

    lancamentos = _lancamentos(raws, politico_id, ano)

    colunas = [getattr(Gasto, c) for c in CAMPOS_ATUALIZAVEIS]
    com_id = {
        r.id_lancamento: (r.id, {c: getattr(r, c) for c in CAMPOS_ATUALIZAVEIS})
        for r in (await db.execute(
            select(Gasto.id, *colunas).where(
                Gasto.politico_id == politico_id,
                Gasto.ano_competencia == ano,
                Gasto.id_lancamento.isnot(None),
            )
        )).all()
    }
    # Linhas antigas: a API filtra pelo ano da despesa, mas a data é a do documento, que pode cair
    # no ano anterior ou no seguinte (PR #39)
    legadas: dict[Chave, list[int]] = {}
    for r in (await db.execute(
        select(Gasto.id, Gasto.data, Gasto.valor, Gasto.cnpj_fornecedor).where(
            Gasto.politico_id == politico_id,
            Gasto.id_lancamento.is_(None),
            Gasto.data >= date(ano - 1, 1, 1),
            Gasto.data <= date(ano + 1, 12, 31),
        ).order_by(Gasto.id)
    )).all():
        legadas.setdefault(_chave(politico_id, r.data, r.valor, r.cnpj_fornecedor), []).append(r.id)

    chaves_da_camara = Counter(
        _chave(politico_id, p["data"], p["valor"], p["cnpj_fornecedor"]) for p in lancamentos
    )
    novos = corrigidos = 0
    vistos: set[str] = set()
    adotadas: set[Chave] = set()
    for p in lancamentos:
        vistos.add(p["id_lancamento"])
        valores = {k: p[k] for k in CAMPOS_ATUALIZAVEIS}
        if p["id_lancamento"] in com_id:
            gasto_id, atual = com_id[p["id_lancamento"]]
            mudou = {k: v for k, v in valores.items() if not _igual(atual[k], v)}
            if mudou:  # quase sempre vazio: a rotina diária não reescreve o ano inteiro
                await db.execute(update(Gasto).where(Gasto.id == gasto_id).values(**mudou))
                corrigidos += "valor" in mudou
            continue
        chave = _chave(politico_id, p["data"], p["valor"], p["cnpj_fornecedor"])
        invertida = _chave(politico_id, p["data"], -p["valor"], p["cnpj_fornecedor"])
        if legadas.get(chave):
            await db.execute(update(Gasto).where(Gasto.id == legadas[chave].pop(0)).values(**valores))
            adotadas.add(chave)
            continue
        # Linha antiga com o sinal trocado (ADR 002), desde que a Câmara não tenha esse lançamento negativo
        if legadas.get(invertida) and invertida not in chaves_da_camara:
            await db.execute(update(Gasto).where(Gasto.id == legadas[invertida].pop(0)).values(**valores))
            adotadas.add(chave)
            corrigidos += 1
            continue
        # Linha antiga gravada com CNPJ vazio: a Câmara passou a mandar o CNPJ (visto em 2025 e 2026,
        # sobretudo em passagens), e a chave com CNPJ não casava. Sem isso a linha velha ficava ao lado
        # da nova e o gasto contava duas vezes.
        sem_cnpj = next(
            (k for k in (_chave(politico_id, p["data"], p["valor"], v) for v in ("", None))
             if p["cnpj_fornecedor"] and legadas.get(k)),
            None,
        )
        if sem_cnpj:
            await db.execute(update(Gasto).where(Gasto.id == legadas[sem_cnpj].pop(0)).values(**valores))
            adotadas.add(chave)
            continue
        db.add(Gasto(**p))
        novos += 1

    # Cópia negativa que sobrou de uma rodada antiga ao lado da positiva certa
    for chave, ids in legadas.items():
        positiva = _chave(politico_id, chave[1], -chave[2], chave[3])
        if ids and chave[2] < 0 and chave not in chaves_da_camara and positiva in adotadas:
            await db.execute(delete(Gasto).where(Gasto.id.in_(ids)))
            corrigidos += len(ids)

    sumiram = [gasto_id for id_lanc, (gasto_id, _) in com_id.items() if id_lanc not in vistos]
    queda_grande = len(sumiram) >= MINIMO_PARA_LIMITE and len(sumiram) > LIMITE_QUEDA * len(com_id)
    if sumiram and (not lancamentos or queda_grande):
        # Resposta vazia ou curta sem erro HTTP (paginação cortada, instabilidade da Câmara): apagar
        # zeraria a ficha. Fica tudo como está até alguém conferir.
        logger.error("Gastos %d do político %d: a Câmara deixou de trazer %d de %d lançamentos; nada apagado",
                     ano, politico_id, len(sumiram), len(com_id))
        if suspeitas is not None:
            suspeitas.append((len(sumiram), len(com_id)))
    elif sumiram:
        await db.execute(delete(Gasto).where(Gasto.id.in_(sumiram)))
        corrigidos += len(sumiram)
    return novos, corrigidos


class GravacaoFalhou(RuntimeError):
    """O banco recusou os gastos de parte dos parlamentares (restrição violada).

    Os outros já foram gravados; o erro existe para o job não terminar "ok" com dado faltando.
    """

    def __init__(self, ano: int, ids: list[str], total: int):
        self.ids = ids
        mostra = ", ".join(ids[:10]) + (" …" if len(ids) > 10 else "")
        super().__init__(f"Gastos de {ano}: o banco recusou a gravação de {len(ids)} de {total} "
                         f"parlamentares (ids na Câmara: {mostra}).")


class QuedaSuspeita(RuntimeError):
    """A Câmara deixou de trazer boa parte dos gastos já gravados de alguém; nada foi apagado.

    O resto foi gravado normalmente. O erro existe para a execução do job ficar marcada para revisão.
    """

    def __init__(self, ano: int, casos: list[tuple[str, int, int]], total: int):
        self.casos = casos
        mostra = ", ".join(f"{i} ({r} de {g})" for i, r, g in casos[:10]) + (" …" if len(casos) > 10 else "")
        super().__init__(f"REVISAR gastos de {ano}: a Câmara deixou de trazer muitos lançamentos já gravados de "
                         f"{len(casos)} de {total} parlamentares, e nada foi apagado (ids na Câmara, retirados de "
                         f"gravados: {mostra}). Confira na Câmara e rode de novo.")


async def duplicatas_legadas(db, desde: date) -> list[int]:
    """Linhas antigas da Câmara (sem id_lancamento, CNPJ vazio) que já têm o lançamento novo ao lado.

    Ficaram do reprocesso de 06/12/2026, antes da adoção por CNPJ vazio: mesmo parlamentar, data e valor
    que uma linha com id_lancamento. Com cópias iguais, só sai quantas o lado novo tiver.
    """
    from sqlalchemy import text

    linhas = await db.execute(text("""
        WITH leg AS (
            SELECT g.id, g.politico_id, g.data, g.valor,
                   row_number() OVER (PARTITION BY g.politico_id, g.data, g.valor ORDER BY g.id) AS rn
            FROM gastos g JOIN politicos p ON p.id = g.politico_id
            WHERE p.id_externo_camara IS NOT NULL AND g.id_lancamento IS NULL
              AND coalesce(g.cnpj_fornecedor, '') = '' AND g.data >= :desde
        ), novos AS (
            SELECT politico_id, data, valor, count(*) AS n FROM gastos
            WHERE id_lancamento IS NOT NULL GROUP BY politico_id, data, valor
        )
        SELECT leg.id FROM leg JOIN novos
          ON novos.politico_id = leg.politico_id AND novos.data = leg.data AND novos.valor = leg.valor
        WHERE leg.rn <= novos.n ORDER BY leg.id
    """), {"desde": desde})
    return [r[0] for r in linhas]


async def legadas_orfas(db, desde: date) -> list[int]:
    """Linhas antigas da Câmara (sem id_lancamento) que nenhum lançamento publicado adotou.

    Depois de um reprocesso completo e sem erro, todo lançamento que a Câmara publica tem id_lancamento;
    o que sobra sem id é algo que ela não publica mais (cancelado ou com valor corrigido, caso das 160 de
    06/12/2026). Fica de fora quem também tem id do Senado, para nunca tocar em gasto do Senado.
    """
    from app.models.gasto import Gasto
    from app.models.politico import Politico

    return list((await db.execute(
        select(Gasto.id).join(Politico, Politico.id == Gasto.politico_id).where(
            Politico.id_externo_camara.isnot(None),
            Politico.id_externo_senado.is_(None),
            Gasto.id_lancamento.is_(None),
            Gasto.data >= desde,
        ).order_by(Gasto.id)
    )).scalars().all())


async def retirar_legadas_orfas(desde: date) -> int:
    from app.core.database import async_session
    from app.models.gasto import Gasto

    async with async_session() as db:
        ids = await legadas_orfas(db, desde)
        if ids:
            logger.warning("Retirando %d linhas antigas da Câmara sem lançamento publicado (desde %s)", len(ids), desde)
            await db.execute(delete(Gasto).where(Gasto.id.in_(ids)))
            await db.commit()
    return len(ids)


class DadosInconsistentes(RuntimeError):
    """Depois de gravar, os gastos de alguém não batem com o que a Câmara mandou.

    Testes de dados da carga: contagem e total gravados diferentes da resposta, e total anual negativo
    que não vem da própria Câmara (negativo igual ao da fonte é compensação lançada noutro ano: só aviso).
    """

    def __init__(self, ano: int, problemas: list[str]):
        self.problemas = problemas
        mostra = "; ".join(problemas[:10]) + (" …" if len(problemas) > 10 else "")
        super().__init__(f"REVISAR gastos de {ano}: {len(problemas)} problema(s) nos dados gravados: {mostra}")


async def conferir_gastos(db, ano: int, esperados: dict[int, tuple]) -> list[str]:
    """Confere o que acabou de ser gravado.

    `esperados`: politico_id → (id na Câmara, lançamentos da resposta[, total da resposta]).
    """
    from app.models.gasto import Gasto

    if not esperados:
        return []
    linhas = (await db.execute(
        select(Gasto.politico_id, func.count(Gasto.id), func.sum(Gasto.valor)).where(
            Gasto.politico_id.in_(list(esperados)),
            Gasto.ano_competencia == ano,
            Gasto.id_lancamento.isnot(None),
        ).group_by(Gasto.politico_id)
    )).all()
    gravados = {pid: (int(n), float(total or 0)) for pid, n, total in linhas}
    problemas = []
    for pid, (id_externo, esperado, *resto) in esperados.items():
        total_fonte = resto[0] if resto else None
        n, total = gravados.get(pid, (0, 0.0))
        if n != esperado:
            problemas.append(f"{id_externo}: {n} lançamentos gravados, a Câmara mandou {esperado}")
        bate = total_fonte is not None and abs(total - total_fonte) < 0.01
        if total_fonte is not None and not bate:
            problemas.append(f"{id_externo}: total gravado R$ {total:.2f}, a Câmara soma R$ {total_fonte:.2f}")
        elif total < 0 and not bate:
            problemas.append(f"{id_externo}: total do ano negativo (R$ {total:.2f})")
        elif total < 0:
            logger.warning("Gastos de %s em %d: total negativo (R$ %.2f) igual ao da Câmara", id_externo, ano, total)
    return problemas


async def _sincronizar(deputados: list[tuple[int, str]], ano: int) -> tuple[int, int]:
    from app.core.database import async_session

    novos = corrigidos = 0
    falharam: list[str] = []
    recusados: list[str] = []
    quedas: list[tuple[str, int, int]] = []
    esperados: dict[int, tuple[str, int, float]] = {}
    async with async_session() as db:
        for politico_id, id_externo in deputados:
            try:
                raws = await fetch_gastos_deputado(id_externo, ano)
            except httpx.HTTPError as e:
                logger.warning("Failed to fetch gastos for %s: %s", id_externo, e)
                falharam.append(str(id_externo))
                continue
            # Um parlamentar com problema não derruba o lote inteiro, mas o job termina com falha.
            # Uma transação por deputado, aberta só depois da consulta: nenhuma conexão fica presa,
            # com locks, enquanto o sync espera a API da Câmara.
            try:
                suspeitas: list[tuple[int, int]] = []
                n, c = await _gravar_gastos(db, politico_id, ano, raws, suspeitas)
                await db.commit()
                quedas += [(str(id_externo), r, g) for r, g in suspeitas]
                if not suspeitas:  # com queda suspeita, a contagem já não bate de propósito
                    lanc = _lancamentos(raws, politico_id, ano)
                    esperados[politico_id] = (str(id_externo), len(lanc), round(sum(x["valor"] for x in lanc), 2))
            except DBAPIError as e:
                # Restrição única, campo longo demais, tipo errado: qualquer recusa do banco fica
                # neste parlamentar (o rollback desfaz só o dele) e o job termina pedindo revisão
                await db.rollback()
                logger.error("Gastos de %s (%d) não gravados: %s", id_externo, ano, e.orig)
                recusados.append(str(id_externo))
                continue
            novos += n
            corrigidos += c
        problemas = await conferir_gastos(db, ano, esperados)
    # depois do commit: o que deu certo fica gravado, e quem chamou fica sabendo do buraco
    if falharam:
        raise ConsultasFalharam(ano, falharam, len(deputados))
    if recusados:
        raise GravacaoFalhou(ano, recusados, len(deputados))
    if quedas:
        raise QuedaSuspeita(ano, quedas, len(deputados))
    if problemas:
        raise DadosInconsistentes(ano, problemas)
    return novos, corrigidos


async def _sincronizar_anos(deputados: list[tuple[int, str]]) -> tuple[int, int]:
    """Roda a sincronização para cada ano de `_anos_a_reler`.

    Um ano com problema não impede o outro: todos rodam, e o primeiro erro sobe no fim,
    para a execução não terminar "ok" com buraco nos dados.
    """
    novos = corrigidos = 0
    erro: Exception | None = None
    for ano in _anos_a_reler():
        try:
            n, c = await _sincronizar(deputados, ano)
        except (ConsultasFalharam, GravacaoFalhou, QuedaSuspeita, DadosInconsistentes) as e:
            logger.error("Gastos de %d terminaram com problema: %s", ano, e)
            erro = erro or e
            continue
        novos += n
        corrigidos += c
    if erro:
        raise erro
    return novos, corrigidos


def deputados_a_reler():
    """Condição de quem entra na rotina de gastos: os deputados e quem deixou o cargo há pouco.

    A nota pode chegar até 90 dias depois da despesa (ADR 009). Sem isto, os gastos dos últimos meses
    de quem não foi reeleito nunca entrariam (ADR 011). A Câmara não diz o dia em que alguém se
    afastou no meio do mandato: esse ex-deputado é relido até 90 dias depois do fim da legislatura.
    """
    from sqlalchemy import and_, or_

    from app.models.politico import Politico

    return and_(
        Politico.id_externo_camara.isnot(None),
        or_(
            Politico.cargo_atual == "deputado",
            and_(Politico.cargo_atual == "ex-deputado",
                 Politico.data_fim_mandato >= _hoje() - PRAZO_DAS_NOTAS),
        ),
    )


async def _sync_gastos_batch(offset: int = 0, limit: int = 50) -> int:
    """Sync gastos for a batch of deputados. Returns count of deputados processed."""
    from app.core.database import async_session
    from app.models.politico import Politico

    async with async_session() as db:
        result = await db.execute(
            select(Politico.id, Politico.id_externo_camara).where(
                deputados_a_reler(),
            ).order_by(Politico.id).offset(offset).limit(limit)
        )
        deputados = [tuple(r) for r in result.all()]

    logger.info("Syncing gastos for %d deputados (offset=%d)", len(deputados), offset)
    novos, corrigidos = await _sincronizar_anos(deputados)
    if corrigidos:
        logger.info("Gastos: %d com sinal corrigido", corrigidos)
    return len(deputados)


async def _corrigir_sinal_gastos_camara(ano: int, offset: int = 0, limit: int = 50) -> int:
    """Refaz o valor dos gastos da Câmara de um ano para quem tem cadastro na Câmara (inclusive ex-deputados).

    Corrige o sinal dos lançamentos gravados a partir de `valorLiquido` e completa os que faltam.
    Idempotente: rodar de novo não muda nada. Devolve quantos gastos foram corrigidos ou incluídos.
    """
    from app.core.database import async_session
    from app.models.politico import Politico

    async with async_session() as db:
        result = await db.execute(
            select(Politico.id, Politico.id_externo_camara).where(
                Politico.id_externo_camara.isnot(None),
            ).order_by(Politico.id).offset(offset).limit(limit)
        )
        politicos = [tuple(r) for r in result.all()]

    novos, corrigidos = await _sincronizar(politicos, ano)
    logger.info("Correção de gastos %d (offset=%d): %d corrigidos, %d novos", ano, offset, corrigidos, novos)
    return corrigidos + novos


async def _sync_gastos_camara():
    from app.core.database import async_session
    from app.models.politico import Politico

    async with async_session() as db:
        result = await db.execute(
            select(Politico.id, Politico.id_externo_camara).where(
                deputados_a_reler(),
            )
        )
        deputados = [tuple(r) for r in result.all()]

    logger.info("Syncing gastos for %d deputados", len(deputados))
    novos, corrigidos = await _sincronizar_anos(deputados)
    logger.info("Gastos sync complete: %d new records, %d corrected", novos, corrigidos)


def deve_repetir(exc: BaseException) -> bool:
    """Só vale repetir a tarefa inteira quando o erro é passageiro (consulta à Câmara que falhou, rede).

    QuedaSuspeita pede revisão humana e erro de banco ou de dados repete igual: repetir só gasta horas
    de coleta e esconde o motivo no meio de quatro execuções iguais (banca 08/12/2026, r137).
    """
    return isinstance(exc, (ConsultasFalharam, httpx.TransportError))


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_gastos_camara(self):
            """Sync CEAP expenses for all deputados."""
            try:
                asyncio.run(_sync_gastos_camara())
            except Exception as exc:
                logger.error("Failed to sync gastos: %s", exc)
                if not deve_repetir(exc):
                    raise
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
