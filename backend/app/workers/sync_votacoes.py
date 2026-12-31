import asyncio
import logging
import re
from collections.abc import Callable
from datetime import date, timedelta

import httpx
from sqlalchemy import func, select

from app.core.config import settings
from app.services.legislatura import legislatura_em

logger = logging.getLogger(__name__)

# Nos primeiros dias da legislatura, a votação pode ser gravada antes de os deputados novos estarem no
# cadastro, e os votos deles ficariam de fora para sempre se ela já contasse como completa (ADR 011).
RELER_NO_INICIO = timedelta(days=30)


# Nas votações nominais, a descrição termina com quantos votaram ("Total: 494.", ou o quórum nas comissões).
# Com menos votos gravados que isso, falta alguém que não estava no cadastro quando a votação foi lida.
_TOTAL_VOTOS = re.compile(r"(?:\btotal|qu[óo]rum de vota[çc][ãa]o):\s*(\d+)", re.IGNORECASE)
# Só estes entram no total: a obstrução e o presidente (art. 17) ficam de fora
VOTOS_NO_TOTAL = ("sim", "não", "nao", "abstenção", "abstencao")


def total_de_votos(descricao: str | None) -> int:
    """Total publicado na descrição, ou 0 quando ela não traz (votação simbólica)."""
    achados = _TOTAL_VOTOS.findall(descricao or "")
    return int(achados[-1]) if achados else 0


def _hoje() -> date:
    return date.today()


def _inicio_de_legislatura(data: date) -> bool:
    """Votação do primeiro mês da legislatura em curso, enquanto esse começo é recente."""
    inicio = legislatura_em(data).inicio
    return data - inicio < RELER_NO_INICIO and _hoje() - inicio < 2 * RELER_NO_INICIO


def parse_votacao_camara(raw: dict, detalhe: dict | None = None) -> dict:
    # Build resumo_simples from proposicoesAfetadas ementa or descUltimaAberturaVotacao
    resumo = None
    if detalhe:
        afetadas = detalhe.get("proposicoesAfetadas") or []
        if afetadas:
            ementa = afetadas[0].get("ementa", "")
            sigla = afetadas[0].get("siglaTipo", "")
            numero = afetadas[0].get("numero", "")
            ano = afetadas[0].get("ano", "")
            prefixo = f"{sigla} {numero}/{ano}" if sigla and numero else ""
            resumo = f"{prefixo}: {ementa}".strip(": ") if ementa else prefixo or None
        if not resumo:
            resumo = detalhe.get("descUltimaAberturaVotacao")

    aprovacao = raw.get("aprovacao")
    resultado = "aprovado" if aprovacao == 1 else "rejeitado" if aprovacao == 0 else str(aprovacao) if aprovacao is not None else None

    return {
        "id_externo": str(raw.get("id", "")),
        "proposicao_id": str(raw["proposicao"]["id"]) if raw.get("proposicao") and raw["proposicao"].get("id") else None,
        "data": date.fromisoformat(raw.get("data", "").split("T")[0]) if raw.get("data") else None,
        "descricao": raw.get("descricao"),
        # Sem o detalhe não dá para saber se a fonte informa: fica None e a próxima rodada tenta de novo
        "texto_abertura": (detalhe.get("descUltimaAberturaVotacao") or "").strip() if detalhe else None,
        "resumo_simples": resumo,
        "resultado": resultado,
        "casa": "camara",
    }


def parse_voto(raw: dict) -> dict:
    # A API às vezes devolve tipoVoto (ou deputado_) como null: vira voto vazio, que é ignorado
    dep = raw.get("deputado_") or {}
    return {
        "id_externo_camara": str(dep.get("id", "")),
        "voto": (raw.get("tipoVoto") or "").strip().lower(),
    }


async def fetch_votacoes_camara(data_inicio: str, data_fim: str) -> list[dict]:
    url = f"{settings.CAMARA_API_BASE_URL}/votacoes"
    params = {
        "dataInicio": data_inicio,
        "dataFim": data_fim,
        "itens": 100,
        "pagina": 1,
        "ordem": "DESC",
        "ordenarPor": "dataHoraRegistro",
    }
    all_votacoes = []

    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            all_votacoes.extend(data["dados"])

            links = {link["rel"]: link["href"] for link in data.get("links", [])}
            if "next" not in links:
                break
            params["pagina"] += 1

    return all_votacoes


async def fetch_votacao_detalhe(client: httpx.AsyncClient, votacao_id: str) -> dict | None:
    try:
        dados = await _get_dados(client, f"{settings.CAMARA_API_BASE_URL}/votacoes/{votacao_id}")
        return dados or {}
    except httpx.HTTPError:
        return None


async def fetch_votos(votacao_id: str, client: httpx.AsyncClient | None = None) -> list[dict]:
    url = f"{settings.CAMARA_API_BASE_URL}/votacoes/{votacao_id}/votos"
    if client is not None:
        return await _get_dados(client, url) or []
    async with httpx.AsyncClient(timeout=30.0) as proprio:
        return await _get_dados(proprio, url) or []


async def _get_dados(client: httpx.AsyncClient, url: str, tentativas: int = 3):
    """GET com novas tentativas para os 5xx e timeouts intermitentes da API da Câmara."""
    for tentativa in range(1, tentativas + 1):
        try:
            response = await client.get(url)
            if response.status_code >= 500 and tentativa < tentativas:
                await asyncio.sleep(2 * tentativa)
                continue
            response.raise_for_status()
            return response.json().get("dados")
        except (httpx.TimeoutException, httpx.TransportError):
            if tentativa == tentativas:
                raise
            await asyncio.sleep(2 * tentativa)


# Chamadas simultâneas à API da Câmara e tamanho do lote gravado de uma vez no banco
CONCORRENCIA = 12
LOTE = 50
RESULTADOS_INCOMPLETOS = (None, "1", "0", "True", "False")


def _acrescentar_votos(db, votacao_id: int, votos: list[dict], politico_map: dict, ja_gravados: dict) -> int:
    """Grava os votos de quem está no cadastro e ainda não tem voto nesta votação. Nunca apaga nem troca."""
    from app.models.votacao import VotoPolitico

    novos = 0
    for voto_raw in votos:
        voto = parse_voto(voto_raw)
        politico_id = politico_map.get(voto["id_externo_camara"])
        if politico_id and voto["voto"] and politico_id not in ja_gravados:
            db.add(VotoPolitico(politico_id=politico_id, votacao_id=votacao_id, voto=voto["voto"]))
            ja_gravados[politico_id] = voto["voto"]
            novos += 1
    return novos


async def _mapa_deputados(db) -> dict[str, int]:
    from app.models.politico import Politico

    result = await db.execute(
        select(Politico.id, Politico.id_externo_camara).where(Politico.id_externo_camara.isnot(None))
    )
    return {row.id_externo_camara: row.id for row in result.all()}


async def _sync_votacoes_chunk(
    data_inicio: str,
    data_fim: str,
    progresso: Callable[[int, int], None] | None = None,
) -> int:
    """Sync votacoes for a single date range chunk.

    Busca detalhe e votos de várias votações em paralelo e grava em lotes. Votação que já
    está completa no banco (resumo, resultado, texto de abertura e todos os votos) não é buscada de novo.
    `progresso(feitas, total)` é chamado a cada lote, se informado.
    """
    from app.core.database import async_session
    from app.models.votacao import Votacao, VotoPolitico

    try:
        raw_votacoes = await fetch_votacoes_camara(data_inicio, data_fim)
    except httpx.HTTPError as e:
        logger.error("Failed to fetch votacoes for %s to %s: %s", data_inicio, data_fim, e)
        raise  # sem a lista não há o que gravar; o passo precisa aparecer com erro, não "0 novos"

    logger.info("Fetched %d votacoes for %s to %s", len(raw_votacoes), data_inicio, data_fim)
    total = len(raw_votacoes)

    async with async_session() as db:
        politico_map = await _mapa_deputados(db)

        # O que já existe no banco para este bloco, em poucas consultas
        ids_ext = [str(r.get("id", "")) for r in raw_votacoes if r.get("id")]
        existentes: dict[str, Votacao] = {}
        for k in range(0, len(ids_ext), 1000):
            for v in (await db.execute(
                select(Votacao).where(Votacao.id_externo.in_(ids_ext[k:k + 1000]))
            )).scalars():
                existentes[v.id_externo] = v
        # Fallback descricao+data só para registros antigos, gravados antes de existir id_externo.
        # Votações de comissão distintas no mesmo dia costumam ter a mesma descrição, então
        # uma votação que já tem id_externo nunca é casada por descrição.
        por_descricao: dict[tuple, Votacao] = {}
        for v in (await db.execute(
            select(Votacao).where(
                Votacao.casa == "camara",
                Votacao.id_externo.is_(None),
                Votacao.data >= date.fromisoformat(data_inicio),
                Votacao.data <= date.fromisoformat(data_fim),
            )
        )).scalars():
            por_descricao.setdefault((v.descricao, v.data), v)
        votos_gravados: dict[int, dict[int, str]] = {}  # votação -> {político: voto}
        ids_int = list({v.id for v in existentes.values()} | {v.id for v in por_descricao.values()})
        for k in range(0, len(ids_int), 1000):
            for vid, pid, voto in (await db.execute(
                select(VotoPolitico.votacao_id, VotoPolitico.politico_id, VotoPolitico.voto).where(
                    VotoPolitico.votacao_id.in_(ids_int[k:k + 1000])
                )
            )).all():
                votos_gravados.setdefault(vid, {})[pid] = voto

        def completa(v: Votacao | None) -> bool:
            return bool(
                v is not None
                and v.resumo_simples
                and v.resultado not in RESULTADOS_INCOMPLETOS
                and v.texto_abertura is not None
                and votos_gravados.get(v.id)
                and sum(x in VOTOS_NO_TOTAL for x in votos_gravados[v.id].values()) >= total_de_votos(v.descricao)
                and not _inicio_de_legislatura(v.data)
            )

        sem = asyncio.Semaphore(CONCORRENCIA)

        async with httpx.AsyncClient(timeout=30.0) as client:

            async def baixar(ext_id: str):
                async with sem:
                    detalhe = await fetch_votacao_detalhe(client, ext_id)
                    try:
                        votos = await fetch_votos(ext_id, client)
                    except httpx.HTTPError:
                        votos = None
                    return detalhe, votos

            for inicio in range(0, total, LOTE):
                lote = [
                    r for r in raw_votacoes[inicio:inicio + LOTE]
                    if not completa(existentes.get(str(r.get("id", ""))))
                ]
                baixados = await asyncio.gather(*(baixar(str(r.get("id", ""))) for r in lote))

                prontos = []
                for raw, (detalhe, votos) in zip(lote, baixados, strict=False):
                    parsed = parse_votacao_camara(raw, detalhe)
                    if not parsed["data"]:
                        continue

                    # Match by id_externo first, fallback to descricao+data
                    votacao = existentes.get(parsed["id_externo"]) or por_descricao.pop(
                        (parsed["descricao"], parsed["data"]), None
                    )
                    if votacao:
                        if not votacao.id_externo:
                            votacao.id_externo = parsed["id_externo"]
                        if not votacao.resumo_simples and parsed.get("resumo_simples"):
                            votacao.resumo_simples = parsed["resumo_simples"]
                        if votacao.texto_abertura is None:
                            votacao.texto_abertura = parsed["texto_abertura"]
                        if votacao.resultado in RESULTADOS_INCOMPLETOS and parsed.get("resultado"):
                            votacao.resultado = parsed["resultado"]
                    else:
                        votacao = Votacao(**parsed)
                        db.add(votacao)
                    existentes[parsed["id_externo"]] = votacao
                    prontos.append((votacao, votos))

                await db.flush()  # um flush para o lote inteiro: as votações novas ganham id aqui

                for votacao, votos in prontos:
                    if votos is None:
                        continue
                    _acrescentar_votos(
                        db, votacao.id, votos, politico_map, votos_gravados.setdefault(votacao.id, {})
                    )

                # Grava por lote: o progresso fica visível e uma falha não perde o mês inteiro
                await db.commit()
                if progresso:
                    progresso(min(inicio + LOTE, total), total)

    return total


async def _completar_votos_camara(progresso: Callable[[int, int], None] | None = None) -> int:
    """Recupera votos que faltam em votações já gravadas, de qualquer data. Devolve quantos entraram.

    Busca só os votos, e só das votações com menos votos que o total publicado. Só acrescenta. Quem
    continuar fora do cadastro faz a votação ser relida apenas na próxima vez que alguém rodar isto.
    """
    from app.core.database import async_session
    from app.models.votacao import Votacao, VotoPolitico

    async with async_session() as db:
        politico_map = await _mapa_deputados(db)
        gravados = dict((await db.execute(
            select(VotoPolitico.votacao_id, func.count())
            .where(VotoPolitico.voto.in_(VOTOS_NO_TOTAL))
            .group_by(VotoPolitico.votacao_id)
        )).all())
        pendentes = [
            (v.id, v.id_externo)
            for v in (await db.execute(
                select(Votacao.id, Votacao.id_externo, Votacao.descricao)
                .where(Votacao.casa == "camara", Votacao.id_externo.isnot(None))
                .order_by(Votacao.data.desc(), Votacao.id)
            )).all()
            if gravados.get(v.id, 0) < total_de_votos(v.descricao)
        ]
        logger.info("Completar votos: %d votacoes com menos votos que o total", len(pendentes))

        novos, falhas = 0, 0
        sem = asyncio.Semaphore(CONCORRENCIA)
        async with httpx.AsyncClient(timeout=30.0) as client:

            async def baixar(ext_id: str):
                async with sem:
                    try:
                        return await fetch_votos(ext_id, client)
                    except httpx.HTTPError:
                        return None

            for inicio in range(0, len(pendentes), LOTE):
                lote = pendentes[inicio:inicio + LOTE]
                baixados = await asyncio.gather(*(baixar(ext_id) for _, ext_id in lote))
                for (votacao_id, _), votos in zip(lote, baixados, strict=True):
                    if votos is None:
                        falhas += 1
                        continue
                    ja_gravados = dict((await db.execute(
                        select(VotoPolitico.politico_id, VotoPolitico.voto)
                        .where(VotoPolitico.votacao_id == votacao_id)
                    )).all())
                    novos += _acrescentar_votos(db, votacao_id, votos, politico_map, ja_gravados)
                await db.commit()
                if progresso:
                    progresso(min(inicio + LOTE, len(pendentes)), len(pendentes))

    logger.info("Completar votos: %d votos gravados, %d votacoes sem resposta da Camara", novos, falhas)
    if falhas:
        raise RuntimeError(f"{novos} votos gravados; a Câmara não respondeu em {falhas} votações: rode de novo")
    return novos


async def _sync_votacoes_batch(
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> int:
    """Sync votacoes em blocos de até 90 dias, sem atravessar a virada do ano."""
    # Padrão: últimos 30 dias. Antes ficava preso em fev–dez/2025 e nunca pegava o ano corrente.
    end = date.fromisoformat(data_fim) if data_fim else date.today()
    start = date.fromisoformat(data_inicio) if data_inicio else end - timedelta(days=30)
    chunk_days = 90
    total = 0

    current = start
    while current <= end:
        # A API da Câmara exige início e fim no mesmo ano
        chunk_end = min(current + timedelta(days=chunk_days), end, date(current.year, 12, 31))
        count = await _sync_votacoes_chunk(current.isoformat(), chunk_end.isoformat())
        total += count
        logger.info("Chunk %s to %s: %d votacoes", current.isoformat(), chunk_end.isoformat(), count)
        current = chunk_end + timedelta(days=1)

    logger.info("Total votacoes synced: %d", total)
    return total


async def _sync_votacoes_camara():
    """Sync all votacoes (non-batched, for Celery)."""
    await _sync_votacoes_batch()


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_votacoes_camara(self):
            """Sync recent votacoes from Camara API."""
            try:
                asyncio.run(_sync_votacoes_camara())
            except Exception as exc:
                logger.error("Failed to sync votacoes: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
