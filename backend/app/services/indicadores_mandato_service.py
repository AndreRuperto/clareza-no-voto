"""Indicadores do mandato: cada número comparado com os colegas da mesma Casa no mesmo período.

"Colega" é quem tem registro daquela Casa no período, em exercício hoje ou não: a mediana de 2025
não pode mudar porque alguém deixou o cargo em 2027 (ADR 011).

Não há nota composta. Cada indicador traz valor bruto, mediana dos pares, percentil e status:
- "ok": calculado;
- "insuficiente": o parlamentar tem poucos registros no período;
- "indisponivel": falta fonte (ex.: Senado não publica orientação de bancada; teto da cota não cadastrado).
"""

from __future__ import annotations

import statistics
from collections import Counter
from dataclasses import dataclass
from datetime import date

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.gasto import Gasto, gasto_no_periodo
from app.models.orientacao import OrientacaoVotacao, TetoCota
from app.models.politico import Politico
from app.models.presenca import Presenca
from app.models.processo import VINCULO_CONFIRMADO, ProcessoJudicial
from app.models.votacao import Votacao, VotoPolitico
from app.services.legislatura import NUMERO_BASE, legislatura, legislatura_em

MIN_SESSOES = 10
MIN_VOTOS_ORIENTADOS = 10
SIGLAS_GOVERNO = ("GOVERNO", "GOV.", "LÍDER DO GOVERNO", "LIDER DO GOVERNO")
VOTOS_DIRETOS = ("sim", "não")


def orientacao_do_partido():
    """Orientação que vale para o partido do político: a do próprio partido ou a da federação.

    As siglas ficam em maiúsculas (ex.: "PL", "FDR PT-PCDOB-PV", "FDR PSOL-REDE"). Blocos vêm com
    nome abreviado e cortado pela Câmara ("BL PLFDRPTUNIPP...") e por isso não entram.
    """
    from sqlalchemy import literal

    partido = func.upper(Politico.partido)
    membros = literal("-") + func.substr(OrientacaoVotacao.sigla_bancada, 5) + literal("-")
    return or_(
        OrientacaoVotacao.sigla_bancada == partido,
        and_(
            OrientacaoVotacao.sigla_bancada.like("FDR %"),
            membros.like(literal("%-") + partido + literal("-%")),
        ),
    )

FONTE_CAMARA = "https://dadosabertos.camara.leg.br"
FONTE_SENADO = "https://legis.senado.leg.br/dadosabertos"
FONTE_DATAJUD = "https://datajud-wiki.cnj.jus.br/api-publica/"

# Quem está e quem já esteve em cada Casa: o cargo de hoje não diz onde a pessoa estava no período
CARGOS_DA_CASA = {"camara": ("deputado", "ex-deputado"), "senado": ("senador", "ex-senador")}
SESSAO_SENADO = "senado-%"


def casa_do_politico(politico: Politico) -> str | None:
    """"camara", "senado" ou None (vereador, prefeito, governador e deputado estadual ou distrital)."""
    return next((casa for casa, cargos in CARGOS_DA_CASA.items() if politico.cargo_atual in cargos), None)


def _colegas(politico: Politico):
    """Condição de quem entra na comparação: a mesma Casa ou, fora do Congresso, o mesmo cargo."""
    casa = casa_do_politico(politico)
    return Politico.cargo_atual.in_(CARGOS_DA_CASA[casa] if casa else (politico.cargo_atual,))


class PeriodoInvalido(ValueError):
    pass


@dataclass(frozen=True)
class Periodo:
    chave: str
    inicio: date
    fim: date
    # Legislatura a que o período corresponde inteiro; None em "ano:AAAA" e fora do Congresso
    legislatura: int | None = None


def _periodo_da_legislatura(chave: str, numero: int, hoje: date) -> Periodo:
    leg = legislatura(numero)
    return Periodo(chave, leg.inicio, min(leg.fim, hoje), leg.numero)


def parse_periodo(valor: str, politico: Politico, hoje: date | None = None) -> Periodo:
    """"mandato", "legislatura:NN" ou "ano:AAAA".

    Aqui "mandato" de deputado ou senador é a legislatura em curso. Na ficha, use `resolver_periodo`,
    que escolhe a legislatura pelos registros da pessoa.
    """
    hoje = hoje or date.today()
    atual = legislatura_em(hoje).numero
    if valor == "mandato":
        if casa_do_politico(politico):
            return _periodo_da_legislatura("mandato", atual, hoje)
        inicio = politico.data_inicio_mandato or legislatura(atual).inicio
        return Periodo("mandato", inicio, min(politico.data_fim_mandato or hoje, hoje))
    tipo, _, resto = valor.partition(":")
    try:
        numero = int(resto)
    except ValueError as e:
        raise PeriodoInvalido(valor) from e
    if tipo == "legislatura" and NUMERO_BASE <= numero <= atual:  # os dados começam na 57ª
        return _periodo_da_legislatura(valor, numero, hoje)
    if tipo == "ano" and 2000 <= numero <= hoje.year:
        return Periodo(valor, date(numero, 1, 1), min(date(numero, 12, 31), hoje))
    raise PeriodoInvalido(valor)


async def resolver_periodo(
    db: AsyncSession, valor: str, politico: Politico, hoje: date | None = None
) -> Periodo:
    """`parse_periodo`, com "mandato" valendo a legislatura que a pessoa já tem registros para mostrar.

    Em 1º de fevereiro a legislatura nova tem zero sessões. Trocar na hora deixaria a ficha de todo
    reeleito sem dados, e a de quem saiu, vazia para sempre. Vale a legislatura mais recente com
    MIN_SESSOES sessões; sem nenhuma assim, a mais recente com algum registro; sem registro, a atual.
    """
    hoje = hoje or date.today()
    periodo = parse_periodo(valor, politico, hoje)
    if valor != "mandato" or periodo.legislatura is None:
        return periodo
    datas = (await db.execute(
        select(Presenca.data).where(
            Presenca.politico_id == politico.id, _sessoes_da_casa(politico), Presenca.data <= hoje)
    )).scalars().all()
    sessoes = Counter(legislatura_em(d).numero for d in datas if d)
    com_dados = {n: q for n, q in sessoes.items() if n >= NUMERO_BASE}
    if not com_dados:
        return periodo
    suficientes = [n for n, q in com_dados.items() if q >= MIN_SESSOES]
    return _periodo_da_legislatura("mandato", max(suficientes or com_dados), hoje)


def _meses_no_periodo(periodo: Periodo) -> dict[int, int]:
    """Quantidade de meses (inteiros ou começados) por ano dentro do período."""
    meses: dict[int, int] = {}
    ano, mes = periodo.inicio.year, periodo.inicio.month
    while (ano, mes) <= (periodo.fim.year, periodo.fim.month):
        meses[ano] = meses.get(ano, 0) + 1
        mes += 1
        if mes > 12:
            ano, mes = ano + 1, 1
    return meses


def comparar(valor: float, valores_pares: list[float]) -> dict:
    """Mediana dos pares e percentil (fração de pares com valor estritamente menor)."""
    if not valores_pares:
        return {"mediana": None, "percentil": None, "n_pares": 0, "distribuicao": []}
    abaixo = sum(1 for v in valores_pares if v < valor)
    return {
        "mediana": round(statistics.median(valores_pares), 2),
        "percentil": round(abaixo / len(valores_pares) * 100),
        "n_pares": len(valores_pares),
        # Valores de todos os pares (inclui o próprio), arredondados, para desenhar a régua
        "distribuicao": sorted(round(v, 1) for v in valores_pares),
    }


def _indicador(chave, titulo, unidade, fonte_url, status="ok", valor=None, pares=None, detalhe=None,
               colegas=frozenset()):
    """`pares` é politico_id -> valor. Quem está em `colegas` e não em `pares` não tem dado suficiente:
    fica fora da mediana, nunca entra como zero, e é contado em `n_sem_dado`."""
    base = {
        "chave": chave,
        "titulo": titulo,
        "unidade": unidade,
        "status": status,
        "valor": None if valor is None else round(valor, 2),
        "mediana": None,
        "percentil": None,
        "n_pares": 0,
        "n_sem_dado": 0,
        "distribuicao": [],
        "detalhe": detalhe or {},
        "fonte_url": fonte_url,
    }
    if status == "ok" and valor is not None and pares is not None:
        base.update(comparar(valor, list(pares.values())))
        base["n_sem_dado"] = len(colegas - pares.keys())
    return base


def _sessoes_da_casa(politico: Politico):
    """Só as sessões da Casa da pessoa: quem passou pelas duas tem as duas no banco."""
    casa = casa_do_politico(politico)
    if casa == "senado":
        return Presenca.sessao_id.like(SESSAO_SENADO)
    return or_(Presenca.sessao_id.is_(None), Presenca.sessao_id.notlike(SESSAO_SENADO))


async def _presenca(
    db: AsyncSession, politico: Politico, periodo: Periodo, casa: str | None
) -> tuple[dict, set[int]]:
    """O indicador e quem esteve em pelo menos uma sessão da Casa no período: os colegas dos outros indicadores."""
    presentes = func.sum(case((Presenca.presente.is_(True), 1), else_=0))
    justificadas = func.sum(
        case((and_(Presenca.presente.is_(False), Presenca.justificativa.isnot(None)), 1), else_=0)
    )
    stmt = (
        select(Presenca.politico_id, func.count(Presenca.id), presentes, justificadas)
        .join(Politico, Politico.id == Presenca.politico_id)
        .where(_colegas(politico), _sessoes_da_casa(politico),
               Presenca.data.between(periodo.inicio, periodo.fim))
        .group_by(Presenca.politico_id)
    )
    linhas = {r[0]: (r[1], r[2] or 0, r[3] or 0) for r in (await db.execute(stmt)).all()}
    # Quem não tem nenhuma presença no período pode ter só faltas gravadas fora do exercício
    # (carga antiga, ver "Corrigir presença na Câmara"): não serve de comparação para os outros.
    colegas = {pid for pid, (_, p, _) in linhas.items() if p}
    fonte = FONTE_SENADO if casa == "senado" else FONTE_CAMARA
    titulo = "Presença em plenário"
    meu = linhas.get(politico.id)
    if not meu or meu[0] < MIN_SESSOES:
        return _indicador("presenca", titulo, "%", fonte, status="insuficiente",
                          detalhe={"sessoes": meu[0] if meu else 0, "minimo": MIN_SESSOES}), colegas
    total, pres, just = meu
    pares = {pid: p / t * 100 for pid, (t, p, _) in linhas.items()
             if t >= MIN_SESSOES and (pid in colegas or pid == politico.id)}
    faltas = total - pres
    # A Câmara só publica quem esteve presente: não diz o motivo da falta, então nenhuma falta de
    # deputado pode ser chamada de "sem justificativa". O Senado informa licença, missão etc.
    com_motivo = casa == "senado"
    return _indicador(
        "presenca", titulo, "%", fonte, valor=pres / total * 100, pares=pares, colegas=colegas,
        detalhe={"sessoes": total, "presencas": pres, "faltas": faltas,
                 "faltas_justificadas": just if com_motivo else None,
                 "faltas_nao_justificadas": faltas - just if com_motivo else None},
    ), colegas


async def _uso_cota(
    db: AsyncSession, politico: Politico, periodo: Periodo, casa: str | None, colegas: set[int]
) -> dict:
    titulo = "Uso da cota parlamentar"
    if casa != "camara":
        return _indicador("uso_cota", titulo, "%", FONTE_SENADO, status="indisponivel",
                          detalhe={"motivo": "Ainda não temos o limite mensal da cota dos senadores para comparar. Os gastos estão na aba Gastos."})

    meses = _meses_no_periodo(periodo)
    tetos = (await db.execute(select(TetoCota).where(TetoCota.ano.in_(list(meses))))).scalars().all()
    teto_por_uf: dict[str, float] = {}
    anos_por_uf: dict[str, set[int]] = {}
    for t in tetos:
        teto_por_uf[t.uf] = teto_por_uf.get(t.uf, 0.0) + t.valor_mensal * meses[t.ano]
        anos_por_uf.setdefault(t.uf, set()).add(t.ano)
    # Só vale a UF com teto cadastrado para todos os anos do período
    teto_por_uf = {uf: v for uf, v in teto_por_uf.items() if anos_por_uf[uf] == set(meses)}

    if politico.estado not in teto_por_uf:
        return _indicador("uso_cota", titulo, "%", FONTE_CAMARA, status="indisponivel",
                          detalhe={"motivo": f"Ainda não temos o limite mensal da cota de {politico.estado} neste período para comparar. Os gastos estão na aba Gastos."})

    stmt = (
        select(Gasto.politico_id, Politico.estado, func.sum(Gasto.valor))
        .join(Politico, Politico.id == Gasto.politico_id)
        .where(_colegas(politico), gasto_no_periodo(periodo.inicio, periodo.fim))
        .group_by(Gasto.politico_id, Politico.estado)
    )
    usos: dict[int, float] = {}
    gastos: dict[int, float] = {}
    for pid, uf, soma in (await db.execute(stmt)).all():
        if uf in teto_por_uf:
            usos[pid] = soma / teto_por_uf[uf] * 100
            gastos[pid] = soma
    if politico.id not in gastos:
        # Sem despesa gravada não dá para saber se gastou zero ou se falta o dado
        return _indicador("uso_cota", titulo, "%", FONTE_CAMARA, status="insuficiente",
                          detalhe={"motivo": "Nenhuma despesa registrada no período."})
    meu_gasto = gastos[politico.id]
    teto = teto_por_uf[politico.estado]
    meu_uso = meu_gasto / teto * 100
    return _indicador(
        "uso_cota", titulo, "%", FONTE_CAMARA, valor=meu_uso, pares=usos, colegas=colegas,
        detalhe={"gasto": round(meu_gasto, 2), "teto_periodo": round(teto, 2)},
    )


async def _gastos_atipicos(
    db: AsyncSession, politico: Politico, periodo: Periodo, casa: str | None, colegas: set[int]
) -> dict:
    stmt = (
        select(Gasto.politico_id, func.sum(case((Gasto.flag_atipico.is_(True), 1), else_=0)),
               func.sum(case((Gasto.flag_atipico.is_(True), Gasto.valor), else_=0.0)))
        .join(Politico, Politico.id == Gasto.politico_id)
        .where(_colegas(politico), gasto_no_periodo(periodo.inicio, periodo.fim))
        .group_by(Gasto.politico_id)
    )
    linhas = {r[0]: (r[1] or 0, r[2] or 0.0) for r in (await db.execute(stmt)).all()}
    fonte = FONTE_SENADO if casa == "senado" else FONTE_CAMARA
    titulo = "Gastos fora do padrão"
    if politico.id not in linhas:
        return _indicador("gastos_atipicos", titulo, "despesas", fonte, status="insuficiente",
                          detalhe={"motivo": "Nenhuma despesa registrada no período."})
    qtd, valor = linhas[politico.id]
    return _indicador(
        "gastos_atipicos", titulo, "despesas", fonte, valor=float(qtd),
        pares={pid: float(q) for pid, (q, _) in linhas.items()}, colegas=colegas, detalhe={"valor_total": round(valor, 2)},
    )


# A distribuição dos colegas é a mesma para todo deputado do período: guarda em memória.
# A chave inclui o último id de voto e de orientação, então dado novo invalida sozinho.
_CACHE_ALINHAMENTO: dict[tuple, tuple[float, dict[int, list[int]]]] = {}
CACHE_SEGUNDOS = 6 * 3600


def limpar_cache() -> None:
    _CACHE_ALINHAMENTO.clear()


async def _contagem_alinhamento(
    db: AsyncSession, periodo: Periodo, governo: bool, cond_bancada
) -> dict[int, list[int]]:
    """politico_id -> [iguais, comparáveis, obstruções, abstenções] de quem votou na Câmara no período."""
    import time

    versao = (await db.execute(
        select(select(func.max(VotoPolitico.id)).scalar_subquery(),
               select(func.max(OrientacaoVotacao.id)).scalar_subquery())
    )).one()
    chave = (periodo.inicio, periodo.fim, governo, tuple(versao))
    guardado = _CACHE_ALINHAMENTO.get(chave)
    if guardado and time.monotonic() - guardado[0] < CACHE_SEGUNDOS:
        return guardado[1]

    # Tudo no banco, uma linha por deputado (antes vinham todos os votos do mandato para o Python,
    # duas vezes, e a comparação levava de 4 a 7 s para aparecer na ficha).
    # 1º nível: um voto pode casar com a orientação do partido e da federação; conta uma vez só,
    # ficando com uma orientação "sim"/"não" se houver.
    ori_direta = case((OrientacaoVotacao.orientacao.in_(VOTOS_DIRETOS), OrientacaoVotacao.orientacao))
    por_voto = (
        select(
            VotoPolitico.politico_id.label("pid"),
            func.lower(func.coalesce(VotoPolitico.voto, "")).label("voto"),
            func.min(ori_direta).label("ori"),
        )
        .join(Politico, Politico.id == VotoPolitico.politico_id)
        .join(Votacao, Votacao.id == VotoPolitico.votacao_id)
        .join(OrientacaoVotacao, and_(OrientacaoVotacao.votacao_id == Votacao.id, cond_bancada))
        .where(Politico.cargo_atual.in_(CARGOS_DA_CASA["camara"]), Votacao.casa == "camara",
               Votacao.data.between(periodo.inicio, periodo.fim))
        .group_by(VotoPolitico.id, VotoPolitico.politico_id, VotoPolitico.voto)
        .subquery()
    )
    direto = por_voto.c.voto.in_(VOTOS_DIRETOS)
    um = lambda cond: func.sum(case((cond, 1), else_=0))  # noqa: E731
    stmt = select(
        por_voto.c.pid,
        um(and_(direto, por_voto.c.ori.isnot(None), por_voto.c.voto == por_voto.c.ori)),
        um(and_(direto, por_voto.c.ori.isnot(None))),
        um(por_voto.c.voto.like("obstru%")),
        um(por_voto.c.voto.like("absten%")),
    ).group_by(por_voto.c.pid)
    # politico_id -> [iguais, comparáveis, obstruções, abstenções]
    contagem: dict[int, list[int]] = {
        pid: [int(i or 0), int(n or 0), int(o or 0), int(a or 0)]
        for pid, i, n, o, a in (await db.execute(stmt)).all()
    }
    if len(_CACHE_ALINHAMENTO) > 64:
        _CACHE_ALINHAMENTO.clear()
    _CACHE_ALINHAMENTO[chave] = (time.monotonic(), contagem)
    return contagem


async def _alinhamento(
    db: AsyncSession, politico: Politico, periodo: Periodo, casa: str | None, colegas: set[int], *, governo: bool
) -> dict:
    chave = "alinhamento_governo" if governo else "fidelidade_partido"
    titulo = "Alinhamento ao governo" if governo else "Fidelidade ao partido"
    if casa != "camara":
        return _indicador(chave, titulo, "%", FONTE_SENADO, status="indisponivel",
                          detalhe={"motivo": "O Senado não publica a orientação das bancadas em dados abertos."})

    if governo:
        cond_bancada = OrientacaoVotacao.sigla_bancada.in_(SIGLAS_GOVERNO)
    else:
        cond_bancada = orientacao_do_partido()

    contagem = await _contagem_alinhamento(db, periodo, governo, cond_bancada)

    meu = contagem.get(politico.id)
    if not meu or meu[1] < MIN_VOTOS_ORIENTADOS:
        return _indicador(chave, titulo, "%", FONTE_CAMARA, status="insuficiente",
                          detalhe={"votos_comparaveis": meu[1] if meu else 0, "minimo": MIN_VOTOS_ORIENTADOS})
    pares = {pid: i / n * 100 for pid, (i, n, _, _) in contagem.items() if n >= MIN_VOTOS_ORIENTADOS}
    return _indicador(
        chave, titulo, "%", FONTE_CAMARA, valor=meu[0] / meu[1] * 100, pares=pares, colegas=colegas,
        detalhe={"votos_iguais": meu[0], "votos_comparaveis": meu[1],
                 "obstrucoes": meu[2], "abstencoes": meu[3]},
    )


async def _processos(db: AsyncSession, politico: Politico) -> dict:
    """Só exibição: DataJud não informa condenação de forma confiável, então não há comparação.

    Conta só os processos com identidade confirmada; os com nome igual sem documento vão à parte.
    """
    stmt = (
        select(ProcessoJudicial.polo, ProcessoJudicial.vinculo_status, func.count(ProcessoJudicial.id))
        .where(ProcessoJudicial.politico_id == politico.id)
        .group_by(ProcessoJudicial.polo, ProcessoJudicial.vinculo_status)
    )
    por_polo: dict[str, int] = {}
    nao_confirmados = 0
    for polo, status, n in (await db.execute(stmt)).all():
        if status == VINCULO_CONFIRMADO:
            por_polo[polo or "nao_informado"] = por_polo.get(polo or "nao_informado", 0) + n
        elif status == "nome_apenas":
            # Nome completo igual numa parte, sem documento: pode ser homônimo. Os antigos
            # ("sem_partes", ligados por trecho de nome) não entram nem nesta conta.
            nao_confirmados += n
    total = sum(por_polo.values())
    return _indicador("processos", "Processos judiciais", "processos", FONTE_DATAJUD,
                      valor=float(total), detalhe={"por_polo": por_polo, "nao_confirmados": nao_confirmados})


async def calcular_indicadores(db: AsyncSession, politico: Politico, periodo: Periodo) -> list[dict]:
    casa = casa_do_politico(politico)
    presenca, colegas = await _presenca(db, politico, periodo, casa)
    return [
        presenca,
        await _uso_cota(db, politico, periodo, casa, colegas),
        await _gastos_atipicos(db, politico, periodo, casa, colegas),
        await _alinhamento(db, politico, periodo, casa, colegas, governo=False),
        await _alinhamento(db, politico, periodo, casa, colegas, governo=True),
        await _processos(db, politico),
    ]
