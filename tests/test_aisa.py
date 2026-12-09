import pytest
from unittest.mock import AsyncMock, patch

from echotik_agent.aisa_client import AisaClient, AisaResult
from echotik_agent.config import Settings
from echotik_agent.main import create_app
from echotik_agent.store import Store
from echotik_agent.llm import NullLLM
from fastapi.testclient import TestClient

TOKEN = "t" * 32


@pytest.fixture
def client_app(tmp_path):
    s = Settings(
        token=TOKEN,
        data_dir=tmp_path,
        sqlite_path=tmp_path / "t.db",
        lancedb_path=tmp_path / "ldb",
        aisa_api_key="test_aisa_key",
    )
    st = Store(s.sqlite_path)
    mock_aisa = AsyncMock(spec=AisaClient)
    mock_aisa.is_configured = True
    mock_aisa.base_url = "https://api.aisa.one/apis/v1"

    app = create_app(
        settings=s,
        store=st,
        llm=NullLLM(),
        aisa=mock_aisa,
    )
    return TestClient(app), mock_aisa


def test_aisa_client_initialization():
    client = AisaClient(api_key="test_key")
    assert client.is_configured is True
    assert client.base_url == "https://api.aisa.one/apis/v1"
    assert "Bearer test_key" in client._headers()["Authorization"]


def test_aisa_client_normalize_product():
    raw = {
        "product_id": "12345",
        "title": "Fone Bluetooth Sem Fio",
        "sale_price": "89.90",
        "sales": 150,
        "cover": "https://img.com/fone.jpg",
        "shop_name": "Loja Oficial Tech",
    }
    norm = AisaClient.normalize_tiktok_shop_product(raw)
    assert norm["id"] == "aisa_tt_12345"
    assert norm["title"] == "Fone Bluetooth Sem Fio"
    assert norm["price"] == 89.90
    assert norm["sales_30d"] == 150
    assert norm["channel"] == "tiktok"
    assert norm["source"] == "aisa_tikhub"


def test_aisa_client_normalize_amazon():
    raw = {
        "asin": "B08XYZ1234",
        "title": "Echo Dot 5ª Geração",
        "price": {"value": 299.00},
        "rating": {"value": 4.8, "votes_count": 5200},
        "image_url": "https://m.media-amazon.com/images/I/echo.jpg",
    }
    norm = AisaClient.normalize_amazon_product(raw)
    assert norm["id"] == "amz_B08XYZ1234"
    assert norm["title"] == "Echo Dot 5ª Geração"
    assert norm["price"] == 299.00
    assert norm["sales_30d"] == 5200
    assert norm["channel"] == "amazon"
    assert norm["source"] == "aisa_amazon"


def test_endpoint_aisa_status(client_app):
    tc, _ = client_app
    resp = tc.get("/aisa/status", headers={"Authorization": f"Bearer {TOKEN}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["configured"] is True


def test_endpoint_aisa_tiktok_hot(client_app):
    tc, mock_aisa = client_app
    mock_aisa.get_hot_selling_products.return_value = AisaResult(
        ok=True,
        data={"products": [{"product_id": "99", "title": "Hot Product"}]},
        status=200,
    )
    resp = tc.get("/aisa/tiktok/hot", headers={"Authorization": f"Bearer {TOKEN}"})
    assert resp.status_code == 200
    assert resp.json()["data"]["products"][0]["title"] == "Hot Product"


def test_endpoint_aisa_amazon_search(client_app):
    tc, mock_aisa = client_app
    mock_aisa.search_amazon_products.return_value = AisaResult(
        ok=True,
        data=[{"tasks": [{"result": [{"items": [{"asin": "B01", "title": "Amz Item"}]}]}]}],
        status=200,
    )
    resp = tc.get("/aisa/amazon/search?keyword=fone", headers={"Authorization": f"Bearer {TOKEN}"})
    assert resp.status_code == 200
    assert "data" in resp.json()


def test_endpoint_aisa_ads_intelligence(client_app):
    tc, mock_aisa = client_app
    mock_aisa.get_ad_intelligence.return_value = AisaResult(
        ok=True,
        data={"ads": [{"id": "ad_1", "headline": "Melhor Fone"}]},
        status=200,
    )
    resp = tc.get("/aisa/ads/intelligence?query=fone", headers={"Authorization": f"Bearer {TOKEN}"})
    assert resp.status_code == 200
    assert "data" in resp.json()
