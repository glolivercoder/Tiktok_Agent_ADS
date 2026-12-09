"""Testes do motor de Sourcing & Análise de Margem (Nacional vs Importação)."""

from fastapi.testclient import TestClient
from echotik_agent.main import create_app
from echotik_agent.sourcing import calculate_sourcing, SourcingAnalysis


def test_calculate_sourcing_import_choice():
    # Produto com preço 120, custo CNY 15 (FOB ~12 BRL), nacional 60, MOQ 100
    res = calculate_sourcing(
        selling_price=120.0,
        channel="tiktok",
        national_cost=60.0,
        import_cost_cny=15.0,
        moq=100,
    )
    assert isinstance(res, SourcingAnalysis)
    assert res.channel == "tiktok"
    assert res.platform_fee_pct == 0.05
    assert res.verdict == "IMPORT"
    assert "🚀 COMPENSA IMPORTAR" in res.verdict_badge
    assert res.profit_diff_unit > 0
    assert res.import_landed_cost > 0
    assert res.national_net_margin_pct > 0


def test_calculate_sourcing_national_choice():
    # Custo de fábrica alto em CNY (80 CNY = ~65 BRL), custo nacional baixo (40 BRL)
    res = calculate_sourcing(
        selling_price=90.0,
        channel="mercadolivre",
        national_cost=35.0,
        import_cost_cny=60.0,
        moq=30,
    )
    assert res.verdict == "NATIONAL"
    assert "PREFIRA FORNECEDOR NACIONAL" in res.verdict_badge
    assert res.platform_fee_pct == 0.16


def test_calculate_sourcing_amazon_channel():
    res = calculate_sourcing(
        selling_price=150.0,
        channel="amazon",
        national_cost=50.0,
        import_cost_cny=20.0,
        moq=50,
    )
    assert res.channel == "amazon"
    assert res.platform_fee_pct == 0.15
    assert res.platform_fee_val == 22.50


def test_api_sourcing_margin_endpoint():
    app = create_app()
    client = TestClient(app)

    # Obter token de sessão válido
    token_resp = client.get("/session/token")
    assert token_resp.status_code == 200
    token = token_resp.json()["token"]

    resp = client.post(
        "/sourcing/analyze-margin",
        json={
            "selling_price": 99.90,
            "channel": "mercadolivre",
            "national_cost": 45.0,
            "import_cost_cny": 18.0,
            "moq": 50,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert "verdict" in data
    assert "choice" in data["verdict"]
    assert "national" in data
    assert "import" in data
