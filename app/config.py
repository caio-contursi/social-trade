import os
import re
from pathlib import Path
from urllib.parse import urlparse
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
DATABASE_URL = os.getenv("SOCIALTRADE_DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("Configure SOCIALTRADE_DATABASE_URL para um banco PostgreSQL migrado com Alembic.")
if make_url(DATABASE_URL).drivername != "postgresql+psycopg":
    raise RuntimeError("SOCIALTRADE_DATABASE_URL deve usar postgresql+psycopg://.")
DATABASE_SCHEMA = os.getenv("SOCIALTRADE_DATABASE_SCHEMA")
if DATABASE_SCHEMA and not re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", DATABASE_SCHEMA):
    raise RuntimeError("SOCIALTRADE_DATABASE_SCHEMA deve ser um identificador PostgreSQL simples.")
TOKEN_SECRET = os.getenv("SOCIALTRADE_TOKEN_SECRET", "development-secret-change-before-deploy")
TOKEN_TTL_SECONDS = 60 * 60 * 24 * 7
DEMO_USERS_ENABLED = os.getenv("SOCIALTRADE_DEMO_USERS", "false").lower() == "true"
SOLANA_CLUSTER_RPC_URLS = {
    "devnet": "https://api.devnet.solana.com",
    "mainnet-beta": "https://api.mainnet.solana.com",
}
_SOLANA_HOST_MARKERS = {"devnet": "devnet", "testnet": "testnet", "mainnet": "mainnet-beta"}
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def resolve_solana_network(cluster: str | None, rpc_url: str | None) -> tuple[str, str]:
    """Valida o cluster Solana e garante que a RPC configurada pertence a ele.

    Sem cluster explícito, usa a devnet: a mainnet movimenta SOL real e precisa ser escolhida
    de propósito. Sem RPC explícita, usa o endpoint público oficial do cluster.
    """
    cluster = (cluster or "").strip().lower() or "devnet"
    if cluster not in SOLANA_CLUSTER_RPC_URLS:
        raise RuntimeError("SOCIALTRADE_SOLANA_CLUSTER deve ser 'devnet' ou 'mainnet-beta'.")
    rpc_url = (rpc_url or "").strip() or SOLANA_CLUSTER_RPC_URLS[cluster]
    parsed = urlparse(rpc_url)
    host = (parsed.hostname or "").lower()
    if not host or parsed.scheme not in {"https", "http"} or (parsed.scheme == "http" and host not in _LOCAL_HOSTS):
        raise RuntimeError("SOCIALTRADE_SOLANA_RPC_URL deve ser uma URL https:// válida.")
    named = {network for marker, network in _SOLANA_HOST_MARKERS.items() if marker in host}
    if named and named != {cluster}:
        raise RuntimeError(
            f"SOCIALTRADE_SOLANA_RPC_URL aponta para outra rede que não '{cluster}'. "
            "Ajuste SOCIALTRADE_SOLANA_CLUSTER ou a URL da RPC."
        )
    return cluster, rpc_url


SOLANA_CLUSTER, SOLANA_RPC_URL = resolve_solana_network(
    os.getenv("SOCIALTRADE_SOLANA_CLUSTER"), os.getenv("SOCIALTRADE_SOLANA_RPC_URL"),
)
SOLANA_WALLET_ADDRESS = os.getenv(
    "SOCIALTRADE_SOLANA_WALLET_ADDRESS",
    "4BwSYD8V8KffnCBYYdP4rRXiaRn55UMpUPMbgUzbVRry",
).strip()
