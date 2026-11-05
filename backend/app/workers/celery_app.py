try:
    from celery import Celery

    from app.core.config import settings

    celery_app = Celery("clareza", broker=settings.REDIS_URL)

    celery_app.conf.beat_schedule = {
        "sync-camara-daily": {
            "task": "app.workers.sync_camara.sync_deputados",
            "schedule": 86400.0,
        },
        "sync-senado-daily": {
            "task": "app.workers.sync_senado.sync_senadores",
            "schedule": 86400.0,
        },
        "sync-gastos-camara-daily": {
            "task": "app.workers.sync_gastos.sync_gastos_camara",
            "schedule": 86400.0,
        },
        "sync-votacoes-daily": {
            "task": "app.workers.sync_votacoes.sync_votacoes_camara",
            "schedule": 86400.0,
        },
        "sync-orientacoes-daily": {
            "task": "app.workers.sync_orientacoes.sync_orientacoes_camara",
            "schedule": 86400.0,
        },
        "sync-etica-daily": {
            "task": "app.workers.sync_etica.sync_etica_camara",
            "schedule": 86400.0,
        },
        "sync-presenca-camara-daily": {
            "task": "app.workers.sync_presenca.sync_presenca_camara",
            "schedule": 86400.0,
        },
        "sync-presenca-senado-daily": {
            "task": "app.workers.sync_presenca_senado.sync_presenca_senado",
            "schedule": 86400.0,
        },
        "sync-indicadores-weekly": {
            "task": "app.workers.sync_indicadores.sync_indicadores_ibge",
            "schedule": 604800.0,  # Weekly (indicators update infrequently)
        },
    }
    celery_app.conf.timezone = "America/Sao_Paulo"
except ImportError:
    celery_app = None
