"""Testes da integração com a API do Mercado Livre."""

import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from echotik_agent.config import Settings
from echotik_agent.mercadolivre import MercadoLivreClient
from echotik_agent.main import create_app
from echotik_agent.store import Store
from echotik_agent.rag import RAG
from echotik_agent.llm import NullLLM

TOKEN = "t" * 32


@pytest.fixture
def fake_settings(tmp_path):
    return Settings(
        token=TOKEN,
        data_dir=tmp_path,
        sqlite_path=tmp_path / "t.db",
        lancedb_path=tmp_path / "lancedb",
        mercadolivre_access_token="APP_USR-1234567890-test-token",
        mercadolivre_site_id="MLB",
    )


def test_meli_client_init_and_status(fake_settings):
    client = MercadoLivreClient(fake_settings)
    assert client.available is True
    assert client.site_id == "MLB"
    st = client.status()
    assert st["configured"] is True
    assert st["siteId"] == "MLB"
    assert "APP_" in st["token"]


@pytest.mark.anyio
async def test_meli_search_refreshes_expired_access_token(fake_settings):
    client = MercadoLivreClient(fake_settings)
    client.client_id = "client-id"
    client.client_secret = "client-secret"
    client._search_products_catalog = AsyncMock(return_value=None)
    unauthorized = type("Response", (), {"status_code": 401, "text": "expired"})()
    success = type("Response", (), {
        "status_code": 200,
        "json": lambda self: {"results": [], "paging": {"total": 0}},
    })()
    client._search_sites = AsyncMock(side_effect=[unauthorized, success])
    with patch.object(client, "ensure_token", new_callable=AsyncMock) as refresh:
        result = await client.search("phone", sort="price_asc")
    refresh.assert_any_await(force_refresh=True)
    assert client._search_sites.await_count == 2
    assert result["count"] == 0


def test_meli_normalize_item(fake_settings):
    client = MercadoLivreClient(fake_settings)
    raw_item = {
        "id": "MLB99887766",
        "title": "Fone Bluetooth Sem Fio TWS",
        "price": 89.90,
        "original_price": 120.00,
        "currency_id": "BRL",
        "sold_quantity": 450,
        "thumbnail": "http://http2.mlstatic.com/D_1234.jpg",
        "permalink": "https://produto.mercadolivre.com.br/MLB-99887766",
        "seller": {"nickname": "LOJA_TECH_OFICIAL"},
        "official_store_id": 1234,
        "shipping": {"free_shipping": True},
        "condition": "new",
    }
    normalized = client.normalize_item(raw_item, query="fone bluetooth")
    assert normalized["id"] == "MLB99887766"
    assert normalized["name"] == "Fone Bluetooth Sem Fio TWS"
    assert normalized["price"] == 89.90
    assert normalized["originalPrice"] == 120.00
    assert normalized["discountPercent"] == 25.1
    assert normalized["soldQuantity"] == 450
    assert normalized["officialStore"] is True
    assert normalized["freeShipping"] is True
    assert normalized["coverUrl"].startswith("https://")
    assert normalized["source"]["system"] == "mercadolivre_api"


@pytest.mark.anyio
async def test_meli_analyze_prices_computation(fake_settings):
    client = MercadoLivreClient(fake_settings)
    fake_products = [
        {"price": 10.0, "originalPrice": 20.0, "discountPercent": 50.0, "freeShipping": True, "officialStore": True, "soldQuantity": 100},
        {"price": 20.0, "originalPrice": None, "discountPercent": None, "freeShipping": False, "officialStore": False, "soldQuantity": 50},
        {"price": 30.0, "originalPrice": 40.0, "discountPercent": 25.0, "freeShipping": True, "officialStore": False, "soldQuantity": 200},
        {"price": 40.0, "originalPrice": None, "discountPercent": None, "freeShipping": True, "officialStore": True, "soldQuantity": 300},
        {"price": 50.0, "originalPrice": 60.0, "discountPercent": 16.7, "freeShipping": True, "officialStore": True, "soldQuantity": 500},
    ]

    with patch.object(client, "search", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = {
            "query": "teste",
            "products": fake_products,
            "count": len(fake_products),
        }
        res = await client.analyze_prices(query="teste", limit=5)
        assert res["ok"] is True
        assert res["totalAnalyzed"] == 5
        prices = res["prices"]
        assert prices["min"] == 10.0
        assert prices["max"] == 50.0
        assert prices["avg"] == 30.0
        assert prices["median"] == 30.0
        assert res["marketMetrics"]["freeShippingCount"] == 4
        assert "estrategiaTikTokShop" in res["recommendation"]


def test_meli_endpoints(fake_settings, tmp_path):
    fake_client = MercadoLivreClient(fake_settings)
    fake_products = [
        fake_client.normalize_item(
            {
                "id": "MLB123",
                "title": "Produto Teste ML",
                "price": 49.99,
                "currency_id": "BRL",
                "permalink": "https://ml.com/test",
                "shipping": {"free_shipping": True},
            },
            query="teste",
        )
    ]
    fake_client.search = AsyncMock(
        return_value={
            "query": "teste",
            "siteId": "MLB",
            "paging": {"total": 1, "offset": 0, "limit": 20},
            "count": 1,
            "products": fake_products,
            "raw": [],
        }
    )
    fake_client.analyze_prices = AsyncMock(
        return_value={
            "ok": True,
            "query": "teste",
            "totalAnalyzed": 1,
            "prices": {"min": 49.99, "median": 49.99, "max": 49.99, "avg": 49.99},
            "marketMetrics": {"freeShippingCount": 1},
            "recommendation": {"tierVolumeSweetSpot": "R$ 49.99"},
        }
    )
    fake_client.get_item = AsyncMock(return_value={"id": "MLB123", "title": "Produto Teste ML"})
    fake_client.get_item_description = AsyncMock(return_value="Descrição detalhada do produto teste")

    app = create_app(
        fake_settings,
        Store(fake_settings.sqlite_path),
        RAG(fake_settings.lancedb_path, dim=fake_settings.embedding_dim),
        llm=NullLLM(),
        mercadolivre=fake_client,
    )
    tc = TestClient(app)

    # 1. Status
    r = tc.get("/mercadolivre/status", headers={"Authorization": f"Bearer {TOKEN}"})
    assert r.status_code == 200
    assert r.json()["configured"] is True
    assert r.json()["siteId"] == "MLB"

    # 2. Search
    r = tc.get("/mercadolivre/search?q=teste", headers={"Authorization": f"Bearer {TOKEN}"})
    assert r.status_code == 200
    assert r.json()["count"] == 1
    assert r.json()["products"][0]["id"] == "MLB123"

    # 3. Prices
    r = tc.get("/mercadolivre/prices?q=teste", headers={"Authorization": f"Bearer {TOKEN}"})
    assert r.status_code == 200
    assert r.json()["ok"] is True
    assert r.json()["prices"]["median"] == 49.99

    # 4. Item detail
    r = tc.get("/mercadolivre/items/MLB123", headers={"Authorization": f"Bearer {TOKEN}"})
    assert r.status_code == 200
    assert r.json()["item"]["id"] == "MLB123"
    assert r.json()["description"] == "Descrição detalhada do produto teste"

    # 5. Sync catalog
    r = tc.post(
        "/mercadolivre/sync-catalog",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={"q": "teste", "limit": 10},
    )
    assert r.status_code == 200
    assert r.json()["saved"] >= 1
    assert r.json()["count"] == 1

