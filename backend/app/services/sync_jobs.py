"""Jobs de sincronização disparados pelo painel /admin/sincronizacao e pelo agendador diário.

Cada execução fica registrada em `sync_executions` (status, passo atual, executor, erros).
Quem roda o job, em ordem de preferência:
  1. o worker Celery (serviço separado no Railway), se responder ao ping;
  2. a própria API, em segundo plano (asyncio), quando não há worker disponível.
O mesmo job também pode ser rodado por linha de comando:
  python -m app.services.sync_jobs rotina_diaria
Em produção, um Cron do Railway roda de hora em hora o que estiver devido (ADR 014):
  python -m app.services.sync_jobs agendados
"""
import asyncio
import logging
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import or_, select, update

logger = logging.getLogger(__name__)

INICIO_MANDATO = date(2023, 2, 1)
ATIVOS = ("na_fila", "executando")
# Uma execução ativa sem sinal de vida por este tempo é considerada interrompida (deploy, queda)
SEM_SINAL = timedelta(minutes=5)
BATIMENTO_SEGUNDOS = 60
INTERVALO_ROTINA = timedelta(hours=24)
INTERVALO_INDICADORES = timedelta(days=7)
# A API só assume a rotina se o Cron, que confere de hora em hora, tiver deixado passar este tempo
FOLGA_DA_API = timedelta(hours=3)

Progresso = Callable[[str], Awaitable[None]]


@dataclass(frozen=True)
class Job:
    chave: str
    titulo: str
    descricao: str
    executar: Callable[..., Awaitable[dict]]
    aceita_periodo: bool = False
    periodo_padrao: int | None = None


def _agora() -> datetime:
    return datetime.now(UTC)


def meses(inicio: date, fim: date):
    """Blocos mensais [ini, fim]; a API da Câmara exige início e fim no mesmo ano."""
    d = inicio
    while d <= fim:
        prox = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
        yield d.isoformat(), min(prox - timedelta(days=1), fim).isoformat()
        d = prox


def _janela(dias: int | None, padrao: int) -> tuple[date, date]:
    fim = date.today()
    inicio = fim - timedelta(days=dias or padrao)
    return max(inicio, INICIO_MANDATO), fim


class Passos:
    """Roda passos isolados: a falha de um é registrada e os seguintes continuam."""

    def __init__(self, progresso: Progresso):
        self.progresso = progresso
        self.registros = 0
        self.erros: list[str] = []
        self.ok = 0

    async def __call__(self, nome: str, coro_fn: Callable[[], Awaitable]):
        await self.progresso(nome)
        try:
            r = await coro_fn()
            if isinstance(r, int):
                self.registros += r
            self.ok += 1
        except Exception as e:  # noqa: BLE001 — um passo nunca derruba o job inteiro
            logger.exception("Passo %s falhou", nome)
            self.erros.append(f"{nome}: {type(e).__name__}: {e}"[:300])

    def resultado(self) -> dict:
        return {"registros": self.registros, "erros": self.erros, "passos_ok": self.ok}


# ---------- passos ----------

async def _camara(p: Passos, dias: int | None, padrao: int = 30):
    from app.workers.sync_presenca import _limpar_sessoes_fora_plenario, _sync_presenca_camara
    from app.workers.sync_votacoes import _sync_votacoes_chunk

    ini, fim = _janela(dias, padrao)
    for a, b in meses(ini, fim):
        nome = f"Votações da Câmara {a[:7]}"

        async def votacoes(a=a, b=b, nome=nome):
            ultimo = {"t": 0.0}

            def prog(feitas, total):
                agora = asyncio.get_running_loop().time()
                if agora - ultimo["t"] > 10:  # não grava progresso a cada lote
                    ultimo["t"] = agora
                    asyncio.ensure_future(p.progresso(f"{nome}: {feitas}/{total}"))

            return await _sync_votacoes_chunk(a, b, progresso=prog)

        await p(nome, votacoes)
        # Tira registros de sessões que não estão encerradas (ex.: gravadas ainda convocadas),
        # para a presença ser gravada de novo quando a Câmara publicar a lista
        await p(f"Sessões não encerradas {a[:7]}", lambda a=a, b=b: _limpar_sessoes_fora_plenario(a, b))
        await p(f"Presença na Câmara {a[:7]}", lambda a=a, b=b: _sync_presenca_camara(data_inicio=a, data_fim=b))


async def _senado(p: Passos, dias: int | None, padrao: int = 60):
    from app.workers.sync_presenca_senado import _sync_presenca_senado
    from app.workers.sync_votacoes_senado import _sync_votacoes_senado_chunk

    ini, fim = _janela(dias, padrao)
    for a, b in meses(ini, fim):
        await p(f"Votações do Senado {a[:7]}", lambda a=a, b=b: _sync_votacoes_senado_chunk(a, b))
        await p(f"Presença no Senado {a[:7]}", lambda a=a, b=b: _sync_presenca_senado(data_inicio=a, data_fim=b))


async def _orientacoes(p: Passos, dias: int | None, padrao: int = 60):
    from app.workers.sync_orientacoes import _sync_orientacoes_camara

    ini, _ = _janela(dias, padrao)

    async def rodar():
        async def prog_async(f, t):
            await p.progresso(f"Orientações das bancadas: {f}/{t}")
        return await _sync_orientacoes_camara(
            desde=ini, progresso=lambda f, t: asyncio.ensure_future(prog_async(f, t))
        )

    await p("Orientações das bancadas", rodar)


async def _gastos(p: Passos):
    from sqlalchemy import func

    from app.core.database import async_session
    from app.models.politico import Politico
    from app.workers.sync_gastos import _sync_gastos_batch, deputados_a_reler
    from app.workers.sync_gastos_senado import _sync_gastos_senado

    async with async_session() as db:
        total = await db.scalar(select(func.count()).select_from(Politico).where(deputados_a_reler()))
    for off in range(0, total or 0, 50):
        await p(f"Gastos da Câmara: deputados {off + 1}–{min(off + 50, total)} de {total}",
                lambda off=off: _sync_gastos_batch(offset=off, limit=50))
    # O Senado lança despesas com atraso, inclusive em anos já fechados: relê todos os anos do mandato
    # (cada ano é um arquivo só, de poucos segundos) e completa o ano informado das linhas antigas.
    for ano in range(INICIO_MANDATO.year, date.today().year + 1):
        await p(f"Gastos do Senado: {ano}", lambda ano=ano: _sync_gastos_senado(ano=ano))
    await _marcar_atipicos(p)


async def _marcar_atipicos(p: Passos):
    from app.services.gastos_atipicos import marcar_atipicos

    await p("Marcar gastos fora do padrão", marcar_atipicos)


PARLAMENTARES = ("deputado", "senador")


async def _total_parlamentares() -> int:
    from sqlalchemy import func

    from app.core.database import async_session
    from app.models.politico import Politico

    async with async_session() as db:
        return await db.scalar(select(func.count()).select_from(Politico).where(
            Politico.cargo_atual.in_(PARLAMENTARES))) or 0


async def _noticias(p: Passos):
    from app.workers.sync_noticias import _sync_noticias

    total = await _total_parlamentares()
    for off in range(0, total, 50):
        await p(f"Notícias: parlamentares {off + 1}–{min(off + 50, total)} de {total}",
                lambda off=off: _sync_noticias(offset=off, limit=50, cargos=PARLAMENTARES))


async def _emendas(p: Passos, anos: list[int]):
    from app.workers.sync_emendas import _sync_emendas

    rotulo = "–".join(str(a) for a in (anos[0], anos[-1])) if len(anos) > 1 else str(anos[0])
    await p(f"Emendas {rotulo}", lambda: _sync_emendas(anos=anos))


async def _cadastro(p: Passos):
    from app.workers.sync_camara import _sync_deputados
    from app.workers.sync_senado import _sync_senadores

    await p("Cadastro de deputados", _sync_deputados)
    await p("Cadastro de senadores", _sync_senadores)


async def _fidelidade(p: Passos):
    from app.core.database import async_session
    from app.services.rankings_extras import recalcular_fidelidade

    async def rodar():
        async with async_session() as db:
            return await recalcular_fidelidade(db)

    await p("Fidelidade partidária (pré-cálculo do ranking)", rodar)


# ---------- jobs ----------

async def job_rotina_diaria(progresso: Progresso, dias: int | None = None) -> dict:
    p = Passos(progresso)
    # Primeiro quem está no cargo: na troca de legislatura, os votos e as presenças da primeira
    # sessão só são gravados para quem já está no cadastro (ADR 011).
    await _cadastro(p)
    await _camara(p, None)
    await _senado(p, None)
    await _orientacoes(p, None)
    await _gastos(p)
    from app.workers.sync_etica import _sync_etica_camara
    await p("Ética (representações na Câmara)", _sync_etica_camara)
    await _noticias(p)
    # As emendas não entram aqui: a fonte bloqueia o servidor, e quem coleta é o PC, toda semana (ADR 012)
    await _fidelidade(p)
    await p("Conferir se os dados de hoje chegaram", _conferir_frescor)
    return p.resultado()


class DadosAtrasados(RuntimeError):
    pass


async def _conferir_frescor() -> int:
    """Teste de dados da rotina: falha o passo (e a execução fica marcada) se uma fonte parou de chegar."""
    from app.core.database import async_session
    from app.services.data_quality import conferir_frescor

    async with async_session() as db:
        problemas = await conferir_frescor(db)
    if problemas:
        raise DadosAtrasados("REVISAR: " + "; ".join(problemas))
    return 0


async def job_fidelidade(progresso: Progresso, dias: int | None = None) -> dict:
    p = Passos(progresso)
    await _fidelidade(p)
    return p.resultado()


async def job_compactar(progresso: Progresso, dias: int | None = None) -> dict:
    from app.services.manutencao import compactar_banco

    r = await compactar_banco(progresso)
    return {"registros": 0, "erros": r["erros"], "passos_ok": r["tabelas"] - len(r["erros"])}


async def job_camara(progresso: Progresso, dias: int | None = None) -> dict:
    p = Passos(progresso)
    await _camara(p, dias)
    return p.resultado()


async def job_votos_faltando(progresso: Progresso, dias: int | None = None) -> dict:
    from app.workers.sync_votacoes import _completar_votos_camara

    p = Passos(progresso)

    async def rodar():
        def prog(feitas, total):
            asyncio.ensure_future(p.progresso(f"Votos que faltam: {feitas}/{total} votações"))

        return await _completar_votos_camara(progresso=prog)

    await p("Votos que faltam na Câmara", rodar)
    await _fidelidade(p)
    return p.resultado()


async def job_senado(progresso: Progresso, dias: int | None = None) -> dict:
    p = Passos(progresso)
    await _senado(p, dias)
    return p.resultado()


async def job_orientacoes(progresso: Progresso, dias: int | None = None) -> dict:
    p = Passos(progresso)
    await _orientacoes(p, dias)
    return p.resultado()


async def job_gastos(progresso: Progresso, dias: int | None = None) -> dict:
    p = Passos(progresso)
    await _gastos(p)
    return p.resultado()


async def job_cadastro(progresso: Progresso, dias: int | None = None) -> dict:
    p = Passos(progresso)
    await _cadastro(p)
    return p.resultado()


async def job_etica(progresso: Progresso, dias: int | None = None) -> dict:
    from app.workers.sync_etica import _sync_etica_camara
    p = Passos(progresso)
    await p("Ética (representações na Câmara)", _sync_etica_camara)
    return p.resultado()


async def job_emendas(progresso: Progresso, dias: int | None = None) -> dict:
    p = Passos(progresso)
    ano = date.today().year
    await _emendas(p, [ano - 1, ano])
    return p.resultado()


async def job_noticias(progresso: Progresso, dias: int | None = None) -> dict:
    p = Passos(progresso)
    await _noticias(p)
    return p.resultado()


async def job_processos(progresso: Progresso, dias: int | None = None) -> dict:
    from app.core.config import settings
    from app.workers.sync_processos import _sync_processos

    p = Passos(progresso)
    if not settings.DATAJUD_API_KEY:
        async def sem_chave():
            raise RuntimeError("DATAJUD_API_KEY não está configurada no serviço da API")
        await p("Processos no DataJud", sem_chave)
        return p.resultado()
    total = await _total_parlamentares()
    for off in range(0, total, 50):
        await p(f"Processos: parlamentares {off + 1}–{min(off + 50, total)} de {total}",
                lambda off=off: _sync_processos(offset=off, limit=50))
    return p.resultado()


async def job_redes(progresso: Progresso, dias: int | None = None) -> dict:
    from sqlalchemy import func

    from app.core.database import async_session
    from app.models.politico import Politico
    from app.models.rede_social import RedeSocial
    from app.workers.sync_redes_sociais import SCRAPERS, _atualizar_seguidores, _importar_redes_camara

    p = Passos(progresso)
    async with async_session() as db:
        deputados = await db.scalar(select(func.count()).select_from(Politico).where(
            Politico.cargo_atual == "deputado", Politico.id_externo_camara.isnot(None)))
    for off in range(0, deputados or 0, 50):
        await p(f"Perfis informados à Câmara: deputados {off + 1}–{min(off + 50, deputados)} de {deputados}",
                lambda off=off: _importar_redes_camara(offset=off, limit=50))

    async with async_session() as db:
        perfis = await db.scalar(
            select(func.count()).select_from(RedeSocial)
            .join(Politico, Politico.id == RedeSocial.politico_id)
            .where(Politico.cargo_atual.in_(PARLAMENTARES), RedeSocial.plataforma.in_(tuple(SCRAPERS))))
    for off in range(0, perfis or 0, 100):
        await p(f"Seguidores: perfis {off + 1}–{min(off + 100, perfis)} de {perfis}",
                lambda off=off: _atualizar_seguidores(PARLAMENTARES, offset=off, limit=100))
    return p.resultado()


ANO_ELEICAO_GERAL = 2026


async def job_campanha(progresso: Progresso, dias: int | None = None) -> dict:
    from app.workers.sync_campanha_tse import sync_campanha_tse

    p = Passos(progresso)
    await p(f"Campanha {ANO_ELEICAO_GERAL}: dados abertos do TSE",
            lambda: sync_campanha_tse(ANO_ELEICAO_GERAL, progresso=progresso))
    return p.resultado()


async def job_indicadores(progresso: Progresso, dias: int | None = None) -> dict:
    from app.workers.sync_indicadores import _sync_indicadores_ibge
    p = Passos(progresso)
    await p("Indicadores do IBGE", _sync_indicadores_ibge)
    return p.resultado()


async def job_presenca_exercicio(progresso: Progresso, dias: int | None = None) -> dict:
    from app.workers.sync_presenca import _limpar_faltas_fora_exercicio, _limpar_sessoes_fora_plenario

    p = Passos(progresso)
    ini, fim = _janela(dias, (date.today() - INICIO_MANDATO).days)
    for a, b in meses(ini, fim):
        await p(f"Reuniões de comissão {a[:7]}", lambda a=a, b=b: _limpar_sessoes_fora_plenario(a, b))
        await p(f"Faltas fora do mandato {a[:7]}", lambda a=a, b=b: _limpar_faltas_fora_exercicio(a, b))
    return p.resultado()


async def job_gastos_sinal(progresso: Progresso, dias: int | None = None) -> dict:
    """Corrige o sinal dos gastos da Câmara gravados a partir de valorLiquido, do início do mandato até hoje."""
    from sqlalchemy import func

    from app.core.database import async_session
    from app.models.politico import Politico
    from app.workers.sync_gastos import _corrigir_sinal_gastos_camara

    p = Passos(progresso)
    async with async_session() as db:
        total = await db.scalar(
            select(func.count()).select_from(Politico).where(Politico.id_externo_camara.isnot(None)))
    for ano in range(INICIO_MANDATO.year, date.today().year + 1):
        for off in range(0, total or 0, 50):
            await p(f"Gastos da Câmara {ano}: parlamentares {off + 1}–{min(off + 50, total)} de {total}",
                    lambda ano=ano, off=off: _corrigir_sinal_gastos_camara(ano, offset=off, limit=50))
    # Só com todos os anos sem erro: aí o que ficou sem id_lancamento a Câmara não publica mais.
    # Com qualquer erro, uma linha antiga pode ser de um lote que não rodou, e nada é apagado.
    if not p.erros:
        from app.workers.sync_gastos import retirar_legadas_orfas

        await p("Retirar linhas antigas que a Câmara não publica mais",
                lambda: retirar_legadas_orfas(INICIO_MANDATO))
    await _marcar_atipicos(p)
    return p.resultado()


# Ordem do "Rodar tudo": a rotina primeiro (cadastro atualizado), depois as cargas longas
SEQUENCIA_TUDO = ("rotina_diaria", "processos", "redes", "campanha", "indicadores")


async def job_tudo(progresso: Progresso, dias: int | None = None) -> dict:
    """Roda as partes em sequência numa execução só; a falha de uma não interrompe as outras."""
    total = {"registros": 0, "erros": [], "passos_ok": 0}
    for i, chave in enumerate(SEQUENCIA_TUDO, 1):
        job = JOBS[chave]
        prefixo = f"{i}/{len(SEQUENCIA_TUDO)} {job.titulo}"

        async def prog(msg: str, prefixo=prefixo):
            await progresso(f"{prefixo}: {msg}")

        try:
            r = await job.executar(prog)
        except Exception as e:  # noqa: BLE001 — uma parte nunca derruba as seguintes
            logger.exception("Parte %s falhou", chave)
            total["erros"].append(f"{job.titulo}: {type(e).__name__}: {e}"[:300])
            continue
        total["registros"] += r.get("registros", 0)
        total["passos_ok"] += r.get("passos_ok", 0)
        total["erros"] += [f"{job.titulo} · {erro}" for erro in r.get("erros", [])]
    return total


JOBS: dict[str, Job] = {j.chave: j for j in (
    Job("rotina_diaria", "Atualização diária",
        "Cadastro, votações e presença dos últimos 30 dias (Câmara) e 60 dias (Senado), orientações recentes, "
        "gastos do ano, ética, notícias e o ranking de fidelidade. Roda sozinha uma vez por dia.", job_rotina_diaria),
    Job("camara", "Câmara: votações e presença",
        "Votações nominais, votos de cada deputado e presença em plenário.", job_camara,
        aceita_periodo=True, periodo_padrao=30),
    Job("votos_faltando", "Completar votos da Câmara",
        "Acrescenta, em votações já gravadas de qualquer data, o voto de quem não estava no cadastro na época "
        "(suplentes e posses posteriores). Relê só as votações com menos votos que o total publicado e não apaga nada.",
        job_votos_faltando),
    Job("senado", "Senado: votações e presença",
        "Votações do plenário, votos de cada senador e presença.", job_senado,
        aceita_periodo=True, periodo_padrao=60),
    Job("orientacoes", "Orientações das bancadas",
        "Como cada partido, bloco e o governo orientaram o voto nas votações da Câmara.", job_orientacoes,
        aceita_periodo=True, periodo_padrao=60),
    Job("gastos", "Gastos da cota parlamentar",
        "Despesas do ano corrente de deputados e senadores.", job_gastos),
    Job("gastos_sinal", "Corrigir sinal dos gastos da Câmara",
        "A Câmara publica o valor líquido de muitas despesas com o sinal trocado, e isso deixava o total "
        "de gastos negativo. Refaz o valor (documento menos glosa) dos gastos da Câmara de 2023 até hoje, "
        "inclusive de ex-deputados, e inclui os que faltavam. Não mexe nos gastos do Senado. Demora cerca de uma hora.",
        job_gastos_sinal),
    Job("cadastro", "Cadastro de parlamentares",
        "Dados pessoais, partido, foto e mandato de deputados e senadores.", job_cadastro),
    Job("etica", "Ética", "Representações e processos no Conselho de Ética da Câmara.", job_etica),
    Job("emendas", "Emendas parlamentares", "Emendas do ano corrente e do anterior. Chegam toda semana por uma tarefa no PC (origem \"pc\"). Rodar por aqui "
        "só funciona se o TransfereGov voltar a aceitar o servidor.", job_emendas),
    Job("noticias", "Notícias", "Notícias recentes sobre deputados e senadores.", job_noticias),
    Job("presenca_exercicio", "Corrigir presença na Câmara",
        "Apaga registros de reuniões de comissão (só o Plenário conta) e faltas de deputados que não "
        "estavam em exercício no dia (licenciados, ministros, suplentes fora e ex-deputados).",
        job_presenca_exercicio),
    Job("processos", "Processos judiciais",
        "Processos de deputados e senadores no DataJud (STJ, TSE, TRF1 e TRF3). Demora de três a quatro horas.",
        job_processos),
    Job("redes", "Redes sociais",
        "Perfis que os deputados informam à Câmara e número de seguidores dos parlamentares.",
        job_redes),
    Job("campanha", f"Campanha de {ANO_ELEICAO_GERAL} (TSE)",
        f"Receitas e despesas declaradas ao TSE pelos parlamentares que disputaram a eleição de "
        f"{ANO_ELEICAO_GERAL} para deputado federal ou senador, lidas dos arquivos de dados abertos do TSE "
        "(o TSE os atualiza com frequência; rode de novo para pegar correções). Demora alguns minutos.",
        job_campanha),
    Job("fidelidade", "Fidelidade partidária",
        "Recalcula o ranking de fidelidade ao partido a partir dos votos e orientações já importados. "
        "Já roda no fim da atualização diária; leva poucos segundos.", job_fidelidade),
    Job("compactar", "Compactar o banco",
        "Reescreve as tabelas sem o espaço deixado por linhas apagadas, o que reduz disco e memória do "
        "banco. Cada tabela fica travada enquanto é reescrita, então o site pode ficar lento por alguns "
        "minutos. Rode de vez em quando, depois de limpezas grandes.", job_compactar),
    Job("indicadores", "Indicadores do IBGE", "PIB, população e indicadores sociais por estado.", job_indicadores),
    Job("tudo", "Rodar tudo",
        "Atualização diária, processos judiciais, redes sociais, campanha de 2026 e indicadores do IBGE, "
        "um depois do outro. Demora de cinco a seis horas.", job_tudo),
)}


# ---------- registro e execução ----------

async def _atualizar(execucao_id: int, **campos):
    from app.core.database import async_session
    from app.models.sync_execution import SyncExecution

    async with async_session() as db:
        await db.execute(update(SyncExecution).where(SyncExecution.id == execucao_id).values(**campos))
        await db.commit()


async def em_andamento(chave: str | None = None):
    """Execuções do painel ativas e com sinal de vida recente."""
    from app.core.database import async_session
    from app.models.sync_execution import SyncExecution

    limite = _agora() - SEM_SINAL
    async with async_session() as db:
        stmt = select(SyncExecution).where(
            SyncExecution.status.in_(ATIVOS),
            SyncExecution.source.in_(list(JOBS)),
            SyncExecution.origin != "celery",  # auditoria das tarefas do Celery, não job do painel
            or_(SyncExecution.heartbeat_at >= limite, SyncExecution.started_at >= limite),
        )
        if chave:
            stmt = stmt.where(SyncExecution.source == chave)
        return list((await db.execute(stmt.order_by(SyncExecution.id.desc()))).scalars())


async def marcar_interrompidas() -> int:
    """Execuções ativas sem sinal de vida (o processo caiu ou houve deploy) viram 'interrompido'."""
    from app.core.database import async_session
    from app.models.sync_execution import SyncExecution

    limite = _agora() - SEM_SINAL
    async with async_session() as db:
        r = await db.execute(
            update(SyncExecution)
            .where(
                SyncExecution.status.in_(ATIVOS),
                SyncExecution.source.in_(list(JOBS)),
                or_(SyncExecution.heartbeat_at.is_(None), SyncExecution.heartbeat_at < limite),
                SyncExecution.started_at < limite,
            )
            .values(status="interrompido", finished_at=_agora(),
                    error_message="Execução parou sem terminar (reinício ou deploy do serviço).")
        )
        await db.commit()
        return r.rowcount or 0


# error_message é Text: guarda todos os erros (o corte antigo de 2.000 escondia os passos do fim)
LIMITE_ERROS = 100_000


def juntar_erros(erros: list[str], limite: int = LIMITE_ERROS) -> str | None:
    """Um erro por linha; se passar do limite, corta em linha inteira e diz quantos ficaram de fora."""
    if not erros:
        return None
    linhas, usado = [], 0
    for i, e in enumerate(erros):
        if usado + len(e) + 1 > limite:
            linhas.append(f"… e mais {len(erros) - i} erro(s) que não couberam aqui (ver o log do worker)")
            break
        linhas.append(e)
        usado += len(e) + 1
    return "\n".join(linhas)


async def _comecar(execucao_id: int, executor: str) -> bool:
    """Passa a execução de 'na_fila' para 'executando'; False se ela já não estava na fila."""
    from app.core.database import async_session
    from app.models.sync_execution import SyncExecution

    async with async_session() as db:
        r = await db.execute(
            update(SyncExecution)
            .where(SyncExecution.id == execucao_id, SyncExecution.status == "na_fila")
            .values(status="executando", executor=executor, heartbeat_at=_agora(), progresso="Começando")
        )
        await db.commit()
        return bool(r.rowcount)


async def executar(execucao_id: int, chave: str, dias: int | None = None, executor: str = "api") -> dict | None:
    """Roda o job registrado em `execucao_id`, mantendo status, passo atual e batimento.

    None se a execução já não estava na fila: a tarefa esperou tanto no Celery que virou 'interrompido'
    (e outro disparo pode já estar rodando), então não roda de novo.
    """
    job = JOBS[chave]
    if not await _comecar(execucao_id, executor):
        logger.warning("Execução %s de %s não está mais na fila; tarefa descartada", execucao_id, chave)
        return None

    async def progresso(texto: str):
        await _atualizar(execucao_id, progresso=texto[:300], heartbeat_at=_agora())

    async def batimento():
        while True:
            await asyncio.sleep(BATIMENTO_SEGUNDOS)
            try:
                await _atualizar(execucao_id, heartbeat_at=_agora())
            except Exception:  # noqa: BLE001
                logger.warning("Falha ao registrar batimento da execução %s", execucao_id)

    pulso = asyncio.create_task(batimento())
    try:
        resultado = await job.executar(progresso, dias=dias)
        erros = resultado["erros"]
        status = "sucesso" if not erros else ("parcial" if resultado["passos_ok"] else "erro")
        await _atualizar(
            execucao_id, status=status, records=resultado["registros"], finished_at=_agora(),
            progresso=f"{resultado['passos_ok']} passos concluídos, {len(erros)} com erro",
            error_message=juntar_erros(erros),
        )
        return resultado
    except Exception as e:  # noqa: BLE001
        logger.exception("Job %s falhou", chave)
        await _atualizar(execucao_id, status="erro", finished_at=_agora(),
                         error_message=f"{type(e).__name__}: {e}"[:LIMITE_ERROS])
        raise
    finally:
        pulso.cancel()


async def registrar(chave: str, origem: str, dias: int | None = None) -> int:
    """Cria o registro 'na_fila' do job e devolve o id; JaEmAndamento se ele já está na fila ou rodando.

    A conferência antes do insert dá a resposta rápida. Quem garante é o índice único parcial
    `uq_sync_execucao_ativa_por_job`: se dois agendadores conferirem no mesmo instante, o banco recusa o segundo.
    """
    from sqlalchemy.exc import IntegrityError

    from app.core.database import async_session
    from app.models.sync_execution import SyncExecution

    if chave not in JOBS:
        raise KeyError(chave)
    await marcar_interrompidas()
    ativos = await em_andamento(chave)
    if ativos:
        raise JaEmAndamento(ativos[0])
    async with async_session() as db:
        ex = SyncExecution(source=chave, origin=origem, status="na_fila", task_id=uuid.uuid4().hex,
                           started_at=_agora(), heartbeat_at=_agora(),
                           progresso=f"Período: últimos {dias} dias" if dias else None)
        db.add(ex)
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()
            ativa = await db.scalar(
                select(SyncExecution).where(SyncExecution.source == chave, SyncExecution.status.in_(ATIVOS),
                                            SyncExecution.origin != "celery").order_by(SyncExecution.id.desc()))
            raise JaEmAndamento(ativa) from None
        return ex.id


class JaEmAndamento(Exception):
    def __init__(self, execucao):
        self.execucao = execucao


_tarefas_locais: set[asyncio.Task] = set()


def _worker_celery_disponivel() -> bool:
    try:
        from app.workers.celery_app import celery_app
        if celery_app is None:
            return False
        # Antes do ping do Celery (que fica tentando reconectar), confere o Redis com prazo curto
        import redis

        from app.core.config import settings
        redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=1, socket_timeout=1).ping()
        return bool(celery_app.control.ping(timeout=1.0))
    except Exception:  # noqa: BLE001 — Redis fora do ar, sem worker etc.
        return False


async def disparar(chave: str, origem: str = "painel", dias: int | None = None) -> dict:
    """Registra e inicia um job. Usa o worker Celery se houver; senão roda na própria API."""
    execucao_id = await registrar(chave, origem, dias)

    executor = "api"
    motivo_fallback = None
    try:  # o ping do Celery pode demorar para conectar; o clique não espera mais que isso
        worker_ok = await asyncio.wait_for(asyncio.to_thread(_worker_celery_disponivel), timeout=3)
    except TimeoutError:
        worker_ok = False
    if worker_ok:
        try:
            from app.workers.celery_app import celery_app
            celery_app.send_task("app.workers.painel_jobs.executar_job",
                                 kwargs={"execucao_id": execucao_id, "chave": chave, "dias": dias})
            executor = "celery"
        except Exception as e:  # noqa: BLE001
            motivo_fallback = f"Fila Celery falhou ({type(e).__name__}); rodando na API"
    else:
        motivo_fallback = "Nenhum worker Celery respondeu; rodando na API"

    if executor == "api":
        await _atualizar(execucao_id, executor="api", progresso=motivo_fallback)
        tarefa = asyncio.create_task(executar(execucao_id, chave, dias, executor="api"))
        _tarefas_locais.add(tarefa)
        tarefa.add_done_callback(_tarefas_locais.discard)

    return {"execucao_id": execucao_id, "job": chave, "executor": executor, "aviso": motivo_fallback}


async def _devido(chave: str, intervalo: timedelta) -> bool:
    """O job está devido se nenhum (nem um "Rodar tudo") começou dentro do intervalo, exceto os interrompidos."""
    from app.core.database import async_session
    from app.models.sync_execution import SyncExecution

    async with async_session() as db:
        ultima = await db.scalar(
            select(SyncExecution.started_at)
            # "Rodar tudo" inclui os dois agendados: conta como feito e evita dois ao mesmo tempo
            .where(SyncExecution.source.in_((chave, "tudo")),
                   SyncExecution.status.notin_(("interrompido",)))
            .order_by(SyncExecution.started_at.desc()).limit(1)
        )
    if ultima is None:
        return True
    if ultima.tzinfo is None:
        ultima = ultima.replace(tzinfo=UTC)
    return _agora() - ultima >= intervalo


async def rotina_devida(folga: timedelta = timedelta(0)) -> bool:
    return await _devido("rotina_diaria", INTERVALO_ROTINA + folga)


async def agendador(intervalo_segundos: int = 900):
    """Laço da API, reserva do Cron: a cada 15 min, dispara a rotina diária se ela estiver atrasada."""
    await asyncio.sleep(60)  # deixa a API subir antes
    while True:
        try:
            await marcar_interrompidas()
            if await rotina_devida(FOLGA_DA_API):
                r = await disparar("rotina_diaria", origem="agendado")
                logger.info("Rotina diária disparada: %s", r)
        except JaEmAndamento:
            pass
        except Exception:  # noqa: BLE001 — o agendador nunca pode morrer
            logger.exception("Falha no agendador de sincronização")
        await asyncio.sleep(intervalo_segundos)


async def rodar_aqui(chave: str, origem: str, executor: str, dias: int | None = None) -> dict | None:
    """Registra e roda o job no processo atual (Cron do Railway, beat do Celery). None se já roda."""
    try:
        execucao_id = await registrar(chave, origem, dias)
    except JaEmAndamento:
        return None
    return await executar(execucao_id, chave, dias, executor=executor)


async def rodar_agendados() -> bool:
    """O que o Cron do Railway roda de hora em hora: só o que estiver devido. False se algum job falhou."""
    await marcar_interrompidas()  # um Cron derrubado no meio não pode segurar a rotina por 24 h
    tudo_certo = True
    for chave, intervalo in (("rotina_diaria", INTERVALO_ROTINA), ("indicadores", INTERVALO_INDICADORES)):
        try:
            if not await _devido(chave, intervalo):
                print(f"{chave}: ainda não está na hora.")
                continue
            r = await rodar_aqui(chave, "agendado", "cron")
            print(f"{chave}: já está em andamento." if r is None else f"{chave}: {r['registros']} registros")
        except Exception:  # noqa: BLE001 — a falha de um não impede o outro
            logger.exception("Falha no agendado %s", chave)
            tudo_certo = False
    return tudo_certo


async def _rodar_cli(chave: str, dias: int | None):
    if chave == "rotina_diaria" and not await rotina_devida():
        print("A rotina diária já rodou nas últimas 24 h; nada a fazer.")
        return
    r = await rodar_aqui(chave, "cron", "cron", dias)
    if r is None:
        print(f"{chave} já está em andamento; nada a fazer.")
    else:
        print(f"{chave}: {r['registros']} registros, {r['passos_ok']} passos ok, {len(r['erros'])} erros")


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO)
    chave = sys.argv[1] if len(sys.argv) > 1 else "rotina_diaria"
    if chave == "agendados":
        sys.exit(0 if asyncio.run(rodar_agendados()) else 1)
    dias = int(sys.argv[2]) if len(sys.argv) > 2 else None
    asyncio.run(_rodar_cli(chave, dias))
