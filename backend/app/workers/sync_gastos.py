import asyncio
import logging
from datetime import date

import httpx
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError

from app.core.config import settings

logger = logging.getLogger(__name__)


def _ano_corrente() -> int:
    return date.today().year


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


def parse_gasto(raw: dict, politico_id: int) -> dict:
    return {
        "politico_id": politico_id,
        "data": date.fromisoformat(raw["dataDocumento"].split("T")[0]) if raw.get("dataDocumento") else None,
        "valor": valor_gasto(raw),
        "categoria": raw.get("tipoDespesa"),
        "fornecedor": raw.get("nomeFornecedor"),
        "cnpj_fornecedor": raw.get("cnpjCpfFornecedor"),
        "documento_url": raw.get("urlDocumento"),
    }


TENTATIVAS = 3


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
    return (politico_id, data, round(float(valor), 2), cnpj)


async def _gastos_existentes(db, politico_ids: list[int], ano: int) -> dict[Chave, int]:
    """Gastos já gravados perto do ano, por chave (politico, data, valor, cnpj) → id.

    A API filtra pelo ano da despesa, mas a data gravada é a do documento: uma nota de dezembro
    pode sair no ano seguinte. Por isso o mapa cobre também o ano anterior e o seguinte; sem isso
    o job tentava inserir de novo lançamentos que já estavam gravados (UniqueViolation).
    """
    from app.models.gasto import Gasto

    if not politico_ids:
        return {}
    rows = (await db.execute(
        select(Gasto.id, Gasto.politico_id, Gasto.data, Gasto.valor, Gasto.cnpj_fornecedor).where(
            Gasto.politico_id.in_(politico_ids),
            Gasto.data >= date(ano - 1, 1, 1),
            Gasto.data <= date(ano + 1, 12, 31),
        )
    )).all()
    return {_chave(r.politico_id, r.data, r.valor, r.cnpj_fornecedor): r.id for r in rows}


async def _gravar_gastos(db, politico_id: int, raws: list[dict], existentes: dict[Chave, int]) -> tuple[int, int]:
    """Insere os gastos novos e corrige no lugar os que estavam gravados com o sinal trocado.

    Devolve (novos, corrigidos). Só toca em linhas que batem com um lançamento da Câmara,
    então gastos do Senado do mesmo parlamentar ficam como estão.
    """
    from app.models.gasto import Gasto

    novos = corrigidos = 0
    lancamentos = [p for p in (parse_gasto(raw, politico_id) for raw in raws) if p["data"] and p["valor"]]
    chaves_da_camara = {_chave(politico_id, p["data"], p["valor"], p["cnpj_fornecedor"]) for p in lancamentos}
    for parsed in lancamentos:
        chave = _chave(politico_id, parsed["data"], parsed["valor"], parsed["cnpj_fornecedor"])
        invertida = _chave(politico_id, parsed["data"], -parsed["valor"], parsed["cnpj_fornecedor"])
        if chave in existentes:
            # Cópia negativa que sobrou de uma rodada anterior: a Câmara não tem esse lançamento negativo
            if parsed["valor"] > 0 and invertida in existentes and invertida not in chaves_da_camara:
                await db.execute(delete(Gasto).where(Gasto.id == existentes.pop(invertida)))
                corrigidos += 1
            continue
        if invertida in existentes and invertida not in chaves_da_camara:
            gasto_id = existentes.pop(invertida)
            await db.execute(update(Gasto).where(Gasto.id == gasto_id).values(valor=parsed["valor"]))
            existentes[chave] = gasto_id
            corrigidos += 1
            continue
        gasto = Gasto(**parsed)
        db.add(gasto)
        existentes[chave] = 0  # id só existe depois do flush; basta marcar como gravado
        novos += 1
    return novos, corrigidos


async def _sincronizar(deputados: list[tuple[int, str]], ano: int) -> tuple[int, int]:
    from app.core.database import async_session

    novos = corrigidos = 0
    falharam: list[str] = []
    async with async_session() as db:
        existentes = await _gastos_existentes(db, [pid for pid, _ in deputados], ano)
        for politico_id, id_externo in deputados:
            try:
                raws = await fetch_gastos_deputado(id_externo, ano)
            except httpx.HTTPError as e:
                logger.warning("Failed to fetch gastos for %s: %s", id_externo, e)
                falharam.append(str(id_externo))
                continue
            # Um parlamentar com problema não derruba o lote inteiro
            try:
                async with db.begin_nested():
                    n, c = await _gravar_gastos(db, politico_id, raws, existentes)
                    await db.flush()
            except IntegrityError as e:
                logger.warning("Gastos de %s (%d) não gravados: %s", id_externo, ano, e.orig)
                continue
            novos += n
            corrigidos += c
        await db.commit()
    if falharam:
        # depois do commit: o que deu certo fica gravado, e quem chamou fica sabendo do buraco
        raise ConsultasFalharam(ano, falharam, len(deputados))
    return novos, corrigidos


async def _sync_gastos_batch(offset: int = 0, limit: int = 50) -> int:
    """Sync gastos for a batch of deputados. Returns count of deputados processed."""
    from app.core.database import async_session
    from app.models.politico import Politico

    async with async_session() as db:
        result = await db.execute(
            select(Politico.id, Politico.id_externo_camara).where(
                Politico.cargo_atual == "deputado",
                Politico.id_externo_camara.isnot(None),
            ).order_by(Politico.id).offset(offset).limit(limit)
        )
        deputados = [tuple(r) for r in result.all()]

    logger.info("Syncing gastos for %d deputados (offset=%d)", len(deputados), offset)
    novos, corrigidos = await _sincronizar(deputados, _ano_corrente())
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
                Politico.cargo_atual == "deputado",
                Politico.id_externo_camara.isnot(None),
            )
        )
        deputados = [tuple(r) for r in result.all()]

    logger.info("Syncing gastos for %d deputados", len(deputados))
    novos, corrigidos = await _sincronizar(deputados, _ano_corrente())
    logger.info("Gastos sync complete: %d new records, %d corrected", novos, corrigidos)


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
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
