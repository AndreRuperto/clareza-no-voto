from types import SimpleNamespace

from kombu.transport.redis import Channel
from redis import Redis


def test_celery_redis_transport_accepts_installed_client():
    # Building the transport must work before a worker opens a network connection.
    client = Channel._get_client(SimpleNamespace(global_keyprefix=""))
    assert issubclass(client, Redis)
