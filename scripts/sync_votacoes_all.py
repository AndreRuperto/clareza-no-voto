"""Script to sync all votacoes in 7-day chunks. Auto-refreshes JWT token."""
import os
import requests
import time
from datetime import date, timedelta

API_URL = "https://clareza-no-voto-api.up.railway.app"
EMAIL = os.environ["SYNC_ADMIN_EMAIL"]
SENHA = os.environ["SYNC_ADMIN_PASSWORD"]


def get_token():
    resp = requests.post(f"{API_URL}/auth/login", json={"email": EMAIL, "senha": SENHA})
    resp.raise_for_status()
    return resp.json()["access_token"]


token = get_token()
token_time = time.time()

# Failed ranges from previous run + remaining
start = date(2025, 7, 8)
end = date(2026, 3, 16)
chunk_days = 7

current = start
total_ok = 0
total_fail = 0
failed_ranges = []

while current < end:
    chunk_end = min(current + timedelta(days=chunk_days), end)

    # Refresh token every 20 minutes
    if time.time() - token_time > 1200:
        print("Refreshing token...", end=" ", flush=True)
        token = get_token()
        token_time = time.time()
        print("OK")

    headers = {"Authorization": f"Bearer {token}"}
    print(f"Syncing {current.isoformat()} to {chunk_end.isoformat()}...", end=" ", flush=True)

    retries = 0
    success = False
    while retries < 3 and not success:
        try:
            resp = requests.post(
                f"{API_URL}/sync/votacoes",
                params={"data_inicio": current.isoformat(), "data_fim": chunk_end.isoformat()},
                headers=headers,
                timeout=180,
            )
            if resp.status_code == 200:
                data = resp.json()
                print(f"OK - {data.get('message', '')}")
                total_ok += 1
                success = True
            elif resp.status_code == 401:
                print("Token expired, refreshing...", end=" ", flush=True)
                token = get_token()
                token_time = time.time()
                headers = {"Authorization": f"Bearer {token}"}
                retries += 1
            else:
                retries += 1
                if retries < 3:
                    print(f"ERROR {resp.status_code}, retrying...", end=" ", flush=True)
                    time.sleep(5)
                else:
                    print(f"ERROR {resp.status_code} - SKIPPED")
                    total_fail += 1
                    failed_ranges.append(f"{current.isoformat()} to {chunk_end.isoformat()}")
        except requests.exceptions.Timeout:
            retries += 1
            if retries < 3:
                print("TIMEOUT, retrying...", end=" ", flush=True)
                time.sleep(5)
            else:
                print("TIMEOUT - SKIPPED")
                total_fail += 1
                failed_ranges.append(f"{current.isoformat()} to {chunk_end.isoformat()}")
        except Exception as e:
            print(f"FAILED - {e}")
            total_fail += 1
            failed_ranges.append(f"{current.isoformat()} to {chunk_end.isoformat()}")
            break

    current = chunk_end + timedelta(days=1)
    time.sleep(3)

print(f"\nDone! OK: {total_ok}, Failed: {total_fail}")
if failed_ranges:
    print("Failed ranges:")
    for r in failed_ranges:
        print(f"  - {r}")
