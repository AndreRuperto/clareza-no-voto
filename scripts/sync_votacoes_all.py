"""Enfileira a recarga das votações e da presença da Câmara para os últimos N dias.

Antes este script chamava /sync/votacoes em blocos de 7 dias, com a requisição aberta durante a coleta.
Desde 08/12/2026 a rota só enfileira o job "camara" do painel (que já percorre o período mês a mês)
e responde 202; o andamento fica no painel de sincronização. Se já houver uma execução, a API responde 409.

Uso: SYNC_ADMIN_EMAIL=... SYNC_ADMIN_PASSWORD=... python scripts/sync_votacoes_all.py [dias]
"""
import os
import sys

import requests

API_URL = os.environ.get("API_URL", "https://clareza-no-voto-api.up.railway.app")
EMAIL = os.environ["SYNC_ADMIN_EMAIL"]
SENHA = os.environ["SYNC_ADMIN_PASSWORD"]
DIAS = int(sys.argv[1]) if len(sys.argv) > 1 else 365

login = requests.post(f"{API_URL}/auth/login", json={"email": EMAIL, "senha": SENHA}, timeout=30)
login.raise_for_status()
cabecalho = {"Authorization": f"Bearer {login.json()['access_token']}"}

resp = requests.post(f"{API_URL}/sync/votacoes", params={"dias": DIAS}, headers=cabecalho, timeout=30)
if resp.status_code == 202:
    print(f"Enfileirado (últimos {DIAS} dias): {resp.json()}")
elif resp.status_code == 409:
    print(f"Já há uma execução em andamento: {resp.json()['detail']}")
else:
    print(f"Erro {resp.status_code}: {resp.text}")
    sys.exit(1)
