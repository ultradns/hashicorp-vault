import os
import sys
import json
import requests

def getenv(name, default=None, required=False):
    val = os.getenv(name, default)
    if required and (val is None or str(val).strip() == ""):
        print(f"ERROR: Missing required env var: {name}", file=sys.stderr)
        sys.exit(2)
    return val

def get_vault_secret_kvv2(vault_addr, vault_token, secret_path):
    mount, inner = secret_path.split("/", 1)
    url = f"{vault_addr}/v1/{mount}/data/{inner}"
    resp = requests.get(url, headers={"X-Vault-Token": vault_token}, timeout=10)
    resp.raise_for_status()
    return resp.json()["data"]["data"]

def get_ultradns_token(api_base, username, password, expire_in=None):
    url = f"{api_base.rstrip('/')}/authorization/token"
    form = {"grant_type": "password", "username": username, "password": password}
    if expire_in:
        form["expire_in"] = expire_in
    resp = requests.post(url, data=form, timeout=15)
    resp.raise_for_status()
    body = resp.json()
    token = body.get("access_token") or body.get("accessToken")
    if not token:
        raise RuntimeError(f"No access token in response: {body}")
    return token, body

def ultradns_status(api_base, bearer):
    url = f"{api_base.rstrip('/')}/status"
    resp = requests.get(url, headers={"Authorization": f"Bearer {bearer}"}, timeout=10)
    resp.raise_for_status()
    return resp.json()

def main():
    VAULT_ADDR = getenv("VAULT_ADDR", "http://127.0.0.1:8200", required=True)
    VAULT_TOKEN = getenv("VAULT_TOKEN", required=True)
    VAULT_SECRET_PATH = getenv("VAULT_SECRET_PATH", "secret/ultradns")
    USERNAME_KEY = getenv("VAULT_USERNAME_KEY", "username")
    PASSWORD_KEY = getenv("VAULT_PASSWORD_KEY", "password")

    API_BASE = getenv("ULTRADNS_API_BASE", "https://api.ultradns.com")
    EXPIRE_IN = getenv("ULTRADNS_EXPIRE_IN")

    secrets = get_vault_secret_kvv2(VAULT_ADDR, VAULT_TOKEN, VAULT_SECRET_PATH)
    username = secrets[USERNAME_KEY]
    password = secrets[PASSWORD_KEY]
    print(f"[vault] Got username '{username}' from Vault (password length {len(password)} chars)")

    token, body = get_ultradns_token(API_BASE, username, password, EXPIRE_IN)
    print(f"[auth] Received bearer token, expires_in={body.get('expires_in') or body.get('expiresIn')}")

    status = ultradns_status(API_BASE, token)
    print("[status] Response:", json.dumps(status, indent=2))

if __name__ == "__main__":
    main()
