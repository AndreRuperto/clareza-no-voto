import asyncio
import logging
import re
import unicodedata
from datetime import date

import httpx
from sqlalchemy import select

from app.core.config import settings

logger = logging.getLogger(__name__)

# Registros criados por estas rotinas são atualizados aqui; curadoria e correção manual nunca são tocadas
ORIGENS_SYNC = ("sync_etica_camara", "sync_etica_local", "sync_all_local")

# Regex to extract deputy name from ementa
# Patterns: "em desfavor do(a) (Senhor(a)) Deputado(a) NOME"
# O nome pode começar com título abreviado ("Dr. Frederico"): o ponto do título não encerra o nome.
_DESFAVOR_RE = re.compile(
    r"em desfavor\s+d[oa]\s+(?:Senhor[a]?\s+)?Deputad[oa]\s+"
    r"((?:(?:Dra?|Profa?|Pr|Gen|Cel|Cap|Sgt|Ten)\.\s*)?.+?)(?:,|\.|$)",
    re.IGNORECASE,
)


def _normalize_name(name: str) -> str:
    """Normalize name for comparison: uppercase, no accents, strip, collapse spaces."""
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", name) if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sem_acento.strip().upper())


def _extract_deputy_name(ementa: str) -> str | None:
    """Extract the deputy name mentioned in the REP ementa."""
    match = _DESFAVOR_RE.search(ementa)
    if match:
        return _normalize_name(match.group(1))
    return None


def _extract_tipo(ementa: str, keywords: list[str]) -> str:
    """Determine the type of ethical issue from ementa and keywords."""
    ementa_lower = ementa.lower()
    if "condenação criminal" in ementa_lower or "condenação" in ementa_lower:
        return "condenação criminal"
    if "quebra de decoro" in ementa_lower or "decoro parlamentar" in ementa_lower:
        return "quebra de decoro"
    if "incompatib" in ementa_lower:
        return "conduta incompatível"
    for kw in keywords:
        kw_lower = kw.lower()
        if "decoro" in kw_lower:
            return "quebra de decoro"
        if "disciplin" in kw_lower:
            return "processo disciplinar"
    return "representação"


def _map_status(situacao: str | None, tramitacao: str | None = None) -> str:
    """Situação da representação na Câmara -> status do apontamento."""
    if not situacao:
        return "em_andamento"
    s = situacao.lower()
    if "arquiv" in s or "devolvid" in s:
        return "arquivado"
    if "retirad" in s:
        return "retirado"
    if "prejudicialidade" in (tramitacao or "").lower():
        return "prejudicado"
    # A Câmara usa "Tramitação Finalizada" quando o Conselho termina a parte dele, tanto no arquivamento
    # quanto na punição aprovada (que ainda pode ter recurso): o status não diz qual foi o resultado
    if "finalizad" in s:
        return "encerrado_conselho"
    # "aprovad" não quer dizer condenação ("parecer aprovado" pode ser pelo arquivamento):
    # "condenado" só por decisão explícita, conferida à mão
    return "em_andamento"


def _url_ficha(rep_id: int) -> str:
    """Página da representação na Câmara: traz a tramitação e o número que identifica a REP."""
    return f"https://www.camara.leg.br/propostas-legislativas/{rep_id}"


def _achar_politico(deputy_name: str, ids_por_nome: dict[str, set[int]]) -> set[int]:
    """Candidatos ao nome da ementa: o nome exato ou, sem ele, trecho com palavras inteiras."""
    if deputy_name in ids_por_nome:
        return ids_por_nome[deputy_name]
    return {
        pid for db_name, ids in ids_por_nome.items() for pid in ids
        if f" {deputy_name} " in f" {db_name} " or f" {db_name} " in f" {deputy_name} "
    }


async def fetch_reps(ano_inicio: int = 2020) -> list[dict]:
    """Fetch all REP (Representação) propositions from Camara API.

    Sem `ano`, a API só devolve o que tramitou nos últimos 30 dias: em 20/12/2026 eram 2 de 111.
    """
    url = f"{settings.CAMARA_API_BASE_URL}/proposicoes"
    params = {
        "siglaTipo": "REP",
        "itens": 100,
        "pagina": 1,
        "ordem": "DESC",
        "ordenarPor": "ano",
        "ano": ",".join(str(a) for a in range(ano_inicio, date.today().year + 1)),
    }
    all_reps: list[dict] = []

    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            items = data.get("dados", [])

            all_reps.extend(item for item in items if item.get("ano", 0) >= ano_inicio)

            links = {link["rel"]: link["href"] for link in data.get("links", [])}
            if "next" not in links:
                break
            params["pagina"] += 1

    return all_reps


async def fetch_rep_details(rep_id: int) -> dict:
    """Fetch details of a specific REP proposition (keywords, status, links)."""
    url = f"{settings.CAMARA_API_BASE_URL}/proposicoes/{rep_id}"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()
        return data.get("dados", {})


async def fetch_ultima_tramitacao(rep_id: int) -> dict:
    """Andamento mais recente do histórico da REP (vazio se a Câmara não listar nenhum)."""
    url = f"{settings.CAMARA_API_BASE_URL}/proposicoes/{rep_id}/tramitacoes"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        dados = response.json().get("dados") or []
        return max(dados, key=lambda t: t.get("sequencia") or 0, default={})


async def _sync_etica_camara() -> int:
    """Sync ethical issues from Camara REP propositions: grava as novas e atualiza a situação das que já estão.

    Devolve quantos registros foram criados ou mudaram. Falha ao listar as REPs sobe para o job registrar.
    """
    from app.core.database import async_session
    from app.models.etica import ApontamentoEtico
    from app.models.politico import Politico

    logger.info("Starting etica sync from Camara REP propositions")
    reps = await fetch_reps()
    logger.info("Fetched %d REP propositions", len(reps))

    async with async_session() as db:
        # Nome -> ids (inclui ex-deputados); homônimos ficam com mais de um id e não são ligados
        result = await db.execute(
            select(Politico.id, Politico.nome).where(
                Politico.cargo_atual.in_(["deputado", "ex-deputado"])
            )
        )
        ids_por_nome: dict[str, set[int]] = {}
        for row in result.all():
            ids_por_nome.setdefault(_normalize_name(row.nome), set()).add(row.id)

        existentes: dict[str, list[ApontamentoEtico]] = {}
        for a in (await db.execute(
            select(ApontamentoEtico).where(ApontamentoEtico.fonte_url.isnot(None))
        )).scalars():
            existentes.setdefault(a.fonte_url, []).append(a)

        novos = atualizados = 0
        for rep in reps:
            ementa = rep.get("ementa", "")
            rep_id = rep.get("id")
            if not ementa or not rep_id:
                continue

            deputy_name = _extract_deputy_name(ementa)
            if not deputy_name:
                logger.debug("Could not extract deputy name from REP %d: %s", rep_id, ementa[:80])
                continue

            # "SILVA" com vários SILVA, ou "DR" dentro de "ANDRÉ", poria a representação na ficha de
            # outra pessoa: só liga com um único candidato
            candidatos = _achar_politico(deputy_name, ids_por_nome)
            if len(candidatos) != 1:
                logger.warning("Deputy name '%s' matches %d politicos, skipping (REP %d)",
                               deputy_name, len(candidatos), rep_id)
                continue
            politico_id = next(iter(candidatos))

            # Sem os detalhes não dá para saber a situação nem reconhecer o registro antigo, gravado com o
            # endereço do inteiro teor: gravar assim mesmo criava duplicata. Fica para a próxima rodada.
            try:
                details = await fetch_rep_details(rep_id)
                status_prop = details.get("statusProposicao") or {}
                if not status_prop.get("descricaoSituacao"):
                    # A ficha às vezes traz a situação em branco, e o histórico tem a do mesmo andamento.
                    # Só vale o mais recente: um anterior poderia já estar superado.
                    status_prop = await fetch_ultima_tramitacao(rep_id)
            except httpx.HTTPError as e:
                logger.warning("Failed to fetch details for REP %d, skipping: %s", rep_id, e)
                continue

            situacao = status_prop.get("descricaoSituacao")
            status = _map_status(situacao, status_prop.get("descricaoTramitacao"))
            ficha = _url_ficha(rep_id)

            registros = list(existentes.get(ficha, []))
            if details.get("urlInteiroTeor"):
                registros += existentes.get(details["urlInteiroTeor"], [])
            if registros:
                for a in registros:
                    if a.verificado_por not in ORIGENS_SYNC:
                        continue
                    mudou = False
                    if a.fonte_url != ficha:
                        a.fonte_url, mudou = ficha, True
                    # Em branco na ficha e no histórico: vale a última conhecida
                    if situacao and a.status != status:
                        logger.info("Etica %d (REP %d): %s -> %s", a.id, rep_id, a.status, status)
                        a.status, mudou = status, True
                    a.data_verificacao = date.today()
                    atualizados += mudou
                continue

            data_str = rep.get("dataApresentacao", "")
            data_apresentacao = None
            if data_str:
                try:
                    data_apresentacao = date.fromisoformat(data_str.split("T")[0])
                except ValueError:
                    pass

            keywords = [kw.strip() for kw in (details.get("keywords") or "").split(",") if kw.strip()]
            apontamento = ApontamentoEtico(
                politico_id=politico_id,
                tipo=_extract_tipo(ementa, keywords),
                descricao=ementa,
                fonte_url=ficha,
                data=data_apresentacao,
                status=status,
                verificado_por="sync_etica_camara",
                data_verificacao=date.today(),
            )
            db.add(apontamento)
            existentes[ficha] = [apontamento]
            novos += 1
            logger.info("Added etica for '%s': %s (REP %d)", deputy_name, apontamento.tipo, rep_id)

        await db.commit()

    logger.info("Etica sync complete: %d new, %d updated", novos, atualizados)
    return novos + atualizados


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_etica_camara(self):
            """Sync ethical issues from Camara REP propositions."""
            try:
                asyncio.run(_sync_etica_camara())
            except Exception as exc:
                logger.error("Failed to sync etica: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
