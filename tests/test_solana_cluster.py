"""Seleção do cluster Solana (devnet/mainnet) e sua exposição pela API."""
import json
from unittest.mock import patch

import pytest

from tests.test_solana_payments_api import create_payment


@pytest.mark.parametrize("cluster,rpc_url,expected", [
    (None, None, ("devnet", "https://api.devnet.solana.com")),
    ("", "", ("devnet", "https://api.devnet.solana.com")),
    (" DevNet ", None, ("devnet", "https://api.devnet.solana.com")),
    ("mainnet-beta", None, ("mainnet-beta", "https://api.mainnet.solana.com")),
    ("mainnet-beta", "https://api.mainnet-beta.solana.com", ("mainnet-beta", "https://api.mainnet-beta.solana.com")),
    ("devnet", "https://devnet.helius-rpc.com/?api-key=sandbox", ("devnet", "https://devnet.helius-rpc.com/?api-key=sandbox")),
    ("devnet", "https://rpc.provedor-sem-nome-de-rede.example", ("devnet", "https://rpc.provedor-sem-nome-de-rede.example")),
    ("devnet", "http://127.0.0.1:8899", ("devnet", "http://127.0.0.1:8899")),
])
def test_resolves_cluster_and_default_rpc(cluster, rpc_url, expected):
    from app.config import resolve_solana_network
    assert resolve_solana_network(cluster, rpc_url) == expected


@pytest.mark.parametrize("cluster,rpc_url,message", [
    ("testnet", None, "SOCIALTRADE_SOLANA_CLUSTER"),
    ("mainnet", None, "SOCIALTRADE_SOLANA_CLUSTER"),
    ("devnet", "https://api.mainnet.solana.com", "outra rede"),
    ("devnet", "https://api.mainnet-beta.solana.com", "outra rede"),
    ("devnet", "https://api.testnet.solana.com", "outra rede"),
    ("mainnet-beta", "https://api.devnet.solana.com", "outra rede"),
    (None, "https://api.mainnet.solana.com", "outra rede"),
    ("devnet", "http://rpc.example.com", "https://"),
    ("devnet", "ftp://api.devnet.solana.com", "https://"),
    ("devnet", "api.devnet.solana.com", "https://"),
])
def test_rejects_unknown_cluster_and_rpc_from_another_network(cluster, rpc_url, message):
    from app.config import resolve_solana_network
    with pytest.raises(RuntimeError, match=message):
        resolve_solana_network(cluster, rpc_url)


def test_isolated_tests_run_on_devnet():
    from app import config, solana
    assert config.SOLANA_CLUSTER == solana.SOLANA_CLUSTER == "devnet"
    assert solana.SOLANA_RPC_URL == "https://api.devnet.solana.com"


def test_rpc_requests_go_to_the_configured_devnet_endpoint(monkeypatch):
    from app import solana
    sent = []

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({"jsonrpc": "2.0", "id": 1, "result": []}).encode()

    def fake_urlopen(request, timeout):
        sent.append((request.full_url, json.loads(request.data)))
        return FakeResponse()

    monkeypatch.setattr(solana, "urlopen", fake_urlopen)
    assert solana.find_confirmed_payment("reference", "recipient", 1_000_000) is None
    assert sent == [("https://api.devnet.solana.com", {
        "jsonrpc": "2.0", "id": 1, "method": "getSignaturesForAddress",
        "params": ["reference", {"commitment": "confirmed", "limit": 5}],
    })]


def test_intents_and_quote_report_the_active_cluster(client, user_factory, organization_factory, login):
    donor = user_factory(kind="person", email="cluster-donor@example.test")
    owner = user_factory(kind="project", email="cluster-project@example.test")
    project = organization_factory(owner)
    headers = login(donor)

    created = create_payment(client, headers, project["id"])
    assert created.status_code == 201, created.text
    intent = created.json()
    assert intent["cluster"] == "devnet"
    assert not intent["payment_uri"].count("cluster")  # Solana Pay não define cluster na URI.

    with patch("app.main.find_confirmed_payment", return_value="devnet-signature"):
        verified = client.post(f"/api/solana-payments/intents/{intent['id']}/verify", headers=headers)
    assert verified.json()["status"] == "confirmed"
    assert verified.json()["cluster"] == "devnet"

    cancelled = create_payment(client, headers, project["id"]).json()
    response = client.post(f"/api/solana-payments/intents/{cancelled['id']}/cancel", headers=headers)
    assert response.json()["cluster"] == "devnet"

    quote = {"brl_per_sol": "500", "updated_at": 1000, "expires_at": 1300, "source": "CoinGecko"}
    with patch("app.main.sol_brl_quote", return_value=quote):
        response = client.get("/api/solana-payments/quote", headers=headers)
    assert response.status_code == 200
    assert response.json() == {**quote, "cluster": "devnet"}
    assert "cluster" not in quote  # o cache da cotação não é alterado pela resposta.


def test_mainnet_cluster_is_reported_when_configured(client, user_factory, organization_factory, login, monkeypatch):
    from app import main, solana
    monkeypatch.setattr(solana, "SOLANA_CLUSTER", "mainnet-beta")
    monkeypatch.setattr(main, "SOLANA_CLUSTER", "mainnet-beta")
    donor = user_factory(kind="person", email="mainnet-donor@example.test")
    owner = user_factory(kind="project", email="mainnet-project@example.test")
    project = organization_factory(owner)
    headers = login(donor)
    assert create_payment(client, headers, project["id"]).json()["cluster"] == "mainnet-beta"
    with patch("app.main.sol_brl_quote", return_value={"brl_per_sol": "500", "updated_at": 1, "expires_at": 2, "source": "CoinGecko"}):
        assert client.get("/api/solana-payments/quote", headers=headers).json()["cluster"] == "mainnet-beta"
