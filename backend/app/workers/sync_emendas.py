import asyncio
import logging
from datetime import date

import httpx
from sqlalchemy import and_, or_, select, update

from app.core.config import settings
from app.workers.sync_processos import normalizar_nome

logger = logging.getLogger(__name__)

PAGE_SIZE = 15


# O tratamento na frente do nome pode estar só na fonte ("Dep. Roseana Sarney") ou só no cadastro ("Dr. Ismael")
_TRATAMENTOS = {"DEP", "DEPUTADO", "DEPUTADA", "SEN", "SENADOR", "SENADORA", "DR", "DRA"}


# Buscas seguidas com erro, sem nenhuma resposta boa, para desistir: a fonte está fora ou bloqueou o servidor
_DESISTIR_APOS = 10


class FonteIndisponivel(RuntimeError):
    """Nenhuma busca no TransfereGov funcionou."""


def _sem_tratamento(nome: str) -> str:
    primeiro, _, resto = nome.partition(" ")
    return resto if resto and primeiro in _TRATAMENTOS else nome


def achar_dono(autor: str | None, ids_por_nome: dict[str, set[int]]) -> int | None:
    """Id do parlamentar com o nome igual ao do autor da emenda, ou None se não houver um só.

    Parte do nome não basta: "Otto Alencar" está dentro de "Otto Alencar Filho", que é outra pessoa.
    Sem ninguém com o nome igual, compara de novo sem o tratamento da frente, dos dois lados.
    """
    nome = normalizar_nome(autor)
    ids = ids_por_nome.get(nome)
    if nome and not ids:
        curto = _sem_tratamento(nome)
        ids = {i for n, do_nome in ids_por_nome.items() if _sem_tratamento(n) == curto for i in do_nome}
    return next(iter(ids)) if ids and len(ids) == 1 else None


def indexar_nomes(politicos) -> dict[str, set[int]]:
    """Nome normalizado -> ids, no formato que achar_dono espera."""
    ids_por_nome: dict[str, set[int]] = {}
    for politico in politicos:
        ids_por_nome.setdefault(normalizar_nome(politico.nome), set()).add(politico.id)
    return ids_por_nome


async def parlamentares_dos_anos(db, anos: list[int]):
    """Quem pode ser dono de emenda desses anos: id, nome e cargo."""
    from app.models.politico import Politico

    result = await db.execute(
        select(Politico.id, Politico.nome, Politico.cargo_atual).where(
            # A emenda do ano da troca foi proposta por quem estava no cargo no ano anterior: sem os
            # deputados que saíram nesse ano, as emendas deles não entrariam (ADR 011)
            or_(
                Politico.cargo_atual.in_(["deputado", "senador"]),
                and_(Politico.cargo_atual == "ex-deputado",
                     Politico.data_fim_mandato >= date(min(anos), 1, 1)),
            ),
        )
    )
    return result.all()


async def fetch_emendas_por_autor(nome: str, ano: int, pagina: int = 1) -> list[dict]:
    """Fetch parliamentary amendments by author name from TransfereGov API."""
    url = f"{settings.TRANSFEREGOV_API_BASE_URL}/transferenciasespeciais/plano_acao_especial"
    params = {
        "nome_parlamentar_emenda_plano_acao": f"ilike.*{nome}*",
        "ano_plano_acao": f"eq.{ano}",
        "limit": PAGE_SIZE,
        "offset": (pagina - 1) * PAGE_SIZE,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url, params=params)
        response.raise_for_status()
        return response.json()


async def fetch_all_emendas_autor(nome: str, ano: int) -> list[dict]:
    """Fetch all pages of amendments for an author in a given year."""
    all_emendas = []
    pagina = 1

    while True:
        batch = await fetch_emendas_por_autor(nome, ano, pagina)
        all_emendas.extend(batch)
        if len(batch) < PAGE_SIZE:
            break
        pagina += 1

    return all_emendas


def parse_emenda(raw: dict, politico_id: int) -> dict:
    """Parse TransfereGov response into our EmendaParlamentar model fields."""
    return {
        "politico_id": politico_id,
        "id_plano_acao": raw.get("id_plano_acao"),
        "codigo_plano_acao": raw.get("codigo_plano_acao"),
        "ano": raw.get("ano_plano_acao"),
        "numero_emenda": raw.get("numero_emenda_parlamentar_plano_acao"),
        "situacao": raw.get("situacao_plano_acao"),
        "valor_custeio": float(raw.get("valor_custeio_plano_acao", 0) or 0),
        "valor_investimento": float(raw.get("valor_investimento_plano_acao", 0) or 0),
        "cnpj_beneficiario": raw.get("cnpj_beneficiario_plano_acao"),
        "nome_beneficiario": raw.get("nome_beneficiario_plano_acao"),
        "uf_beneficiario": raw.get("uf_beneficiario_plano_acao"),
        "area_politica_publica": (
            raw.get("codigo_descricao_areas_politicas_publicas_plano_acao") or ""
        )[:500] or None,
    }


async def _sync_emendas(anos: list[int] | None = None) -> int:
    """Sync parliamentary amendments from TransfereGov for all politicians."""
    from app.core.database import async_session
    from app.models.emenda import EmendaParlamentar

    if anos is None:
        anos = [2024, 2023]

    logger.info("Starting emendas sync for anos: %s", anos)

    async with async_session() as db:
        politicos = await parlamentares_dos_anos(db, anos)

    logger.info("Found %d politicos to sync emendas", len(politicos))

    ids_por_nome = indexar_nomes(politicos)

    async with async_session() as db:
        # id_plano_acao -> dono gravado: evita duplicata e permite corrigir emenda ligada à pessoa errada
        existing_result = await db.execute(
            select(EmendaParlamentar.id_plano_acao, EmendaParlamentar.politico_id).where(
                EmendaParlamentar.id_plano_acao.isnot(None)
            )
        )
        dono_gravado = {r.id_plano_acao: r.politico_id for r in existing_result.all()}

        count = corrigidas = 0
        sem_dono: set[str] = set()
        buscas_ok = falhas = 0
        ultimo_erro: httpx.HTTPError | None = None
        for _id, nome, _cargo_atual in politicos:
            if not buscas_ok and falhas >= _DESISTIR_APOS:
                break
            for ano in anos:
                try:
                    raw_emendas = await fetch_all_emendas_autor(nome, ano)
                    buscas_ok += 1

                    for raw in raw_emendas:
                        id_plano = raw.get("id_plano_acao")
                        autor = raw.get("nome_parlamentar_emenda_plano_acao")
                        # O ilike traz todo nome que contém o buscado: quem decide é o nome inteiro
                        dono = achar_dono(autor, ids_por_nome)
                        if dono is None:
                            if autor:
                                sem_dono.add(autor)
                            continue

                        if id_plano in dono_gravado:
                            if dono_gravado[id_plano] != dono:
                                await db.execute(
                                    update(EmendaParlamentar)
                                    .where(EmendaParlamentar.id_plano_acao == id_plano)
                                    .values(politico_id=dono)
                                )
                                dono_gravado[id_plano] = dono
                                corrigidas += 1
                            continue

                        db.add(EmendaParlamentar(**parse_emenda(raw, dono)))
                        dono_gravado[id_plano] = dono
                        count += 1

                except httpx.HTTPError as e:
                    falhas += 1
                    ultimo_erro = e
                    logger.warning(
                        "Failed to fetch emendas for %s (%d): %s", nome, ano, e
                    )
                    continue

                # Be gentle with the API
                await asyncio.sleep(1.0)

        await db.commit()

    # Sem isto, a fonte bloqueada (403 da Cloudflare ao servidor) terminava como sucesso com zero emendas
    if falhas and not buscas_ok:
        raise FonteIndisponivel(f"TransfereGov: as {falhas} buscas feitas falharam ({ultimo_erro})") from ultimo_erro
    if falhas:
        logger.warning("Emendas: %d de %d buscas falharam", falhas, falhas + buscas_ok)

    if sem_dono:
        logger.warning("Emendas sem um parlamentar único de nome igual, não ligadas: %s", ", ".join(sorted(sem_dono)))
    logger.info("Emendas sync complete: %d new records, %d moved to the right author", count, corrigidas)
    return count + corrigidas


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_emendas(self):
            """Sync parliamentary amendments from TransfereGov."""
            try:
                asyncio.run(_sync_emendas())
            except Exception as exc:
                logger.error("Failed to sync emendas: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
