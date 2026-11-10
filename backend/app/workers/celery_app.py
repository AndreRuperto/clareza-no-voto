try:
    from celery import Celery

    from app.core.config import settings

    celery_app = Celery("clareza", broker=settings.REDIS_URL)
    celery_app.conf.include = (
        "app.workers.sync_camara",
        "app.workers.sync_senado",
        "app.workers.sync_gastos",
        "app.workers.sync_votacoes",
        "app.workers.sync_orientacoes",
        "app.workers.sync_etica",
        "app.workers.sync_presenca",
        "app.workers.sync_presenca_senado",
        "app.workers.sync_indicadores",
        "app.workers.sync_eleitos_tse",
        "app.workers.painel_jobs",
    )
    from app.services.sync_audit import registrar_sinais_celery
    registrar_sinais_celery()

    # A rotina diária (votações, presença, orientações, gastos, ética, cadastro) é um job só,
    # o mesmo do painel /admin/sincronizacao. O beat confere de hora em hora se ela está devida;
    # a API tem um agendador equivalente, e o registro no banco impede rodar duas vezes.
    celery_app.conf.beat_schedule = {
        "rotina-diaria-se-devida": {
            "task": "app.workers.painel_jobs.rotina_se_devida",
            "schedule": 3600.0,
        },
        "sync-indicadores-weekly": {
            "task": "app.workers.sync_indicadores.sync_indicadores_ibge",
            "schedule": 604800.0,  # Weekly (indicators update infrequently)
        },
    }
    celery_app.conf.timezone = "America/Sao_Paulo"
except ImportError:
    celery_app = None
