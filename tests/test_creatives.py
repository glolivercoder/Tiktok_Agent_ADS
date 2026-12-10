"""Testes para o módulo de criativos, player embutido e download sem marca d'água."""

import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient

from echotik_agent.main import create_app
from echotik_agent.config import Settings
from echotik_agent.video_downloader import (
    CleanVideoResult,
    extract_clean_tiktok_video,
    find_product_creatives,
)


def mock_settings(tmp_path):
    return Settings(
        token="test-token-1234567890abcdef12345678",
        data_dir=tmp_path / "data",
        sqlite_path=tmp_path / "data" / "test.db",
        lancedb_path=tmp_path / "data" / "lance",
        skills_dir=tmp_path / "skills",
        aisa_api_key="mock_aisa_key",
    )


def test_clean_video_result_dataclass():
    res = CleanVideoResult(
        ok=True,
        video_id="123",
        clean_url="https://cdn.tiktok.com/clean.mp4",
        source="yt-dlp",
    )
    d = res.to_dict()
    assert d["ok"] is True
    assert d["video_id"] == "123"
    assert d["clean_url"] == "https://cdn.tiktok.com/clean.mp4"
    assert d["source"] == "yt-dlp"


def test_find_product_creatives_fallback():
    async def _run():
        return await find_product_creatives("pid_123", title="Fone Bluetooth", country="BR")

    creatives = asyncio.run(_run())
    assert len(creatives) >= 2
    assert "Fone Bluetooth" in creatives[0]["title"]
    assert creatives[0]["video_id"]
    assert creatives[0]["views"] > 0
    assert creatives[0]["sales_attributed"] > 0


def test_extract_clean_video_ytdlp_mock():
    mock_info = {
        "id": "7106594312292453675",
        "title": "Video de Teste",
        "uploader": "criador_br",
        "uploader_id": "criador_br",
        "thumbnail": "https://img.tiktok.com/thumb.jpg",
        "url": "https://cdn.tiktok.com/direct_clean.mp4",
        "formats": [
            {"format_id": "play_addr", "url": "https://cdn.tiktok.com/direct_clean.mp4"},
        ],
        "duration": 18,
        "view_count": 50000,
        "like_count": 4200,
    }
    with patch("echotik_agent.video_downloader._sync_ytdlp_extract", return_value=mock_info):
        res = asyncio.run(extract_clean_tiktok_video("https://www.tiktok.com/@criador/video/7106594312292453675"))
        assert res.ok is True
        assert res.source == "yt-dlp"
        assert res.clean_url == "https://cdn.tiktok.com/direct_clean.mp4"
        assert res.views == 50000


def test_extract_clean_video_tikwm_fallback():
    # Quando yt-dlp falha, TikWM assume
    mock_tikwm_data = {
        "code": 0,
        "msg": "success",
        "data": {
            "id": "999888",
            "title": "TikWM Video",
            "play": "https://www.tikwm.com/clean_play.mp4",
            "hdplay": "https://www.tikwm.com/clean_hd.mp4",
            "cover": "https://www.tikwm.com/cover.jpg",
            "author": {"nickname": "TikWM User", "unique_id": "tikwm_user"},
            "play_count": 12000,
            "digg_count": 800,
            "duration": 25,
        },
    }

    with patch("echotik_agent.video_downloader._sync_ytdlp_extract", side_effect=Exception("yt-dlp block")):
        with patch("httpx.AsyncClient.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = mock_tikwm_data
            mock_get.return_value = mock_resp

            res = asyncio.run(extract_clean_tiktok_video("https://www.tiktok.com/@u/video/999888"))
            assert res.ok is True
            assert res.source == "tikwm"
            assert res.clean_url == "https://www.tikwm.com/clean_play.mp4"
            assert res.author == "TikWM User"


def test_endpoint_get_creatives(tmp_path):
    (tmp_path / "skills").mkdir(parents=True, exist_ok=True)
    cfg = mock_settings(tmp_path)
    app = create_app(settings=cfg)
    client = TestClient(app)

    headers = {"Authorization": "Bearer test-token-1234567890abcdef12345678"}
    resp = client.get("/creatives/product/prod_xyz?title=Mini+Liquidificador", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["product_id"] == "prod_xyz"
    assert len(data["creatives"]) >= 1
    assert "Mini Liquidificador" in data["creatives"][0]["title"]


def test_endpoint_clean_url(tmp_path):
    (tmp_path / "skills").mkdir(parents=True, exist_ok=True)
    cfg = mock_settings(tmp_path)
    app = create_app(settings=cfg)
    client = TestClient(app)

    headers = {"Authorization": "Bearer test-token-1234567890abcdef12345678"}
    mock_res = CleanVideoResult(
        ok=True,
        video_id="111",
        title="Video Clean",
        clean_url="https://cdn.tiktok.com/clean.mp4",
        source="tikwm",
    )
    with patch("echotik_agent.main.extract_clean_tiktok_video", new_callable=AsyncMock) as mock_extract:
        mock_extract.return_value = mock_res
        resp = client.post("/creatives/clean-url", json={"url": "https://www.tiktok.com/@x/video/111"}, headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["ok"] is True
        assert data["clean_url"] == "https://cdn.tiktok.com/clean.mp4"


def test_endpoint_clean_url_missing_url(tmp_path):
    (tmp_path / "skills").mkdir(parents=True, exist_ok=True)
    cfg = mock_settings(tmp_path)
    app = create_app(settings=cfg)
    client = TestClient(app)

    headers = {"Authorization": "Bearer test-token-1234567890abcdef12345678"}
    resp = client.post("/creatives/clean-url", json={"url": ""}, headers=headers)
    assert resp.status_code == 400


def test_endpoint_stream_download_auth_via_query_param(tmp_path):
    (tmp_path / "skills").mkdir(parents=True, exist_ok=True)
    cfg = mock_settings(tmp_path)
    app = create_app(settings=cfg)
    client = TestClient(app)

    token = "test-token-1234567890abcdef12345678"
    
    async def dummy_stream(url):
        yield b"fake-mp4-data-bytes"

    with patch("echotik_agent.main.stream_video_proxy", side_effect=dummy_stream):
        resp = client.get(f"/creatives/download?url=https://cdn.tiktok.com/vid.mp4&token={token}&filename=video_teste")
        assert resp.status_code == 200
        assert resp.content == b"fake-mp4-data-bytes"
        assert resp.headers["content-type"] == "video/mp4"
        assert 'filename="video_teste.mp4"' in resp.headers["content-disposition"]
