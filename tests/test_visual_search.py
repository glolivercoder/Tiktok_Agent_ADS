"""Testes da Busca Visual de Produtos por Foto (AIsa, Amazon, TikTok, 1688 e Mercado Livre)."""

from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from echotik_agent.main import create_app
from echotik_agent.aisa_client import AisaClient, AisaResult


def test_normalize_visual_item_amazon():
    item = {
        "asin": "B0TEST123",
        "title": "Garrafa Térmica Inox 500ml",
        "display_price": {"amount": "19.99"},
        "image_url": "https://m.media-amazon.com/test.jpg",
        "country": "US",
        "rating_score": 4.7,
        "rating_count": 120,
    }
    norm = AisaClient.normalize_visual_item(item, channel="amazon")
    assert norm["id"] == "visual_amz_B0TEST123"
    assert norm["channel"] == "amazon"
    assert norm["price"] == 19.99
    assert norm["price_brl"] > 100.0  # convertido com cotação USD
    assert norm["rating"] == 4.7


def test_normalize_visual_item_tiktok():
    item = {
        "product_id": "1729837492",
        "title": "Mini Liquidificador Portátil USB",
        "cover_image_url": "https://p16-oec-va.ibyteimg.com/test.jpg",
        "min_price": {"amount": "49.90", "currency": "BRL"},
        "sales_count": 850,
    }
    norm = AisaClient.normalize_visual_item(item, channel="tiktok")
    assert norm["id"] == "visual_tt_1729837492"
    assert norm["channel"] == "tiktok"
    assert norm["price"] == 49.90
    assert norm["sales"] == 850


def test_normalize_visual_item_1688():
    item = {
        "offer_id": "987654321",
        "title": "Garrafa Térmica Atacado Fábrica",
        "cny_price": 14.50,
        "image_url": "https://cbu01.alicdn.com/test.jpg",
        "moq": 50,
        "repurchase_rate": "38%",
    }
    norm = AisaClient.normalize_visual_item(item, channel="1688")
    assert norm["id"] == "visual_1688_987654321"
    assert norm["channel"] == "1688"
    assert norm["price"] == 14.50
    assert norm["currency"] == "CNY"
    assert norm["moq"] == 50
    assert norm["price_brl"] == round(14.50 * 0.82, 2)


def test_api_visual_search_scan_empty():
    app = create_app()
    client = TestClient(app)

    token = client.get("/session/token").json()["token"]

    resp = client.post(
        "/visual-search/scan",
        json={"image_url": ""},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is False
    assert "Nenhuma imagem válida" in data["error"]


@patch("echotik_agent.aisa_client.AisaClient.search_amazon_by_image")
@patch("echotik_agent.mercadolivre.MercadoLivreClient.search")
def test_api_visual_search_scan_with_url(mock_meli, mock_amz):
    mock_amz.return_value = AisaResult(
        ok=True,
        status=200,
        data={
            "result": {
                "items": [
                    {
                        "asin": "B012345678",
                        "title": "Fone Bluetooth Sem Fio TWS",
                        "display_price": {"amount": "25.00"},
                        "image_url": "https://amazon.com/test.jpg",
                    }
                ]
            }
        },
    )
    mock_meli.return_value = {
        "ok": True,
        "items": [
            {
                "id": "MLB999888",
                "name": "Fone Bluetooth Sem Fio TWS Pro",
                "price": 69.90,
                "permalink": "https://mercadolivre.com.br/item",
            }
        ],
    }

    app = create_app()
    client = TestClient(app)
    token = client.get("/session/token").json()["token"]

    resp = client.post(
        "/visual-search/scan",
        json={"image_url": "https://example.com/sample_product.jpg", "channel": "todos"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["total_matches"] >= 1
    assert "amazon" in data["channels"]
    assert "mercadolivre" in data["channels"]
    assert len(data["channels"]["amazon"]) == 1
