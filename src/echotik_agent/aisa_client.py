"""Cliente assíncrono para AIsa (aisa.one) — Hub Unificado de Dados.

Integração de:
1. TikTok Shop (TikHub) — Hot products, busca por palavra-chave e catálogo de lojistas
2. Leads & Criadores (WaveInflu & Apollo) — E-mails de influencers e decisores B2B
3. Tendências & Ads (TikTok Ads & Foreplay) — Hashtags em alta e anúncios
4. CNPJá — Validação cadastral de lojistas no Brasil
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class AisaError(Exception):
    """Erro retornado ou gerado na comunicação com AIsa."""


@dataclass
class AisaResult:
    ok: bool
    data: Any = None
    error: str = ""
    status: int = 0
    raw: dict[str, Any] = field(default_factory=dict)


class AisaClient:
    """Cliente HTTP assíncrono para as APIs unificadas da AIsa."""

    def __init__(
        self,
        api_key: str = "",
        base_url: str = "https://api.aisa.one/apis/v1",
        timeout_s: float = 30.0,
    ) -> None:
        self.api_key = api_key.strip()
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "EchoTokHub-AisaClient/1.0",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> AisaResult:
        if not self.is_configured:
            return AisaResult(
                ok=False,
                error="AISA_API_KEY não configurada no ambiente",
                status=401,
            )

        url = f"{self.base_url}/{path.lstrip('/')}"
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}

        try:
            async with httpx.AsyncClient(timeout=self.timeout_s) as client:
                resp = await client.request(
                    method=method,
                    url=url,
                    headers=self._headers(),
                    params=clean_params or None,
                    json=json_body,
                )

                try:
                    payload = resp.json()
                except Exception:
                    payload = {"text": resp.text}

                if resp.is_success:
                    return AisaResult(ok=True, data=payload, status=resp.status_code, raw=payload)

                err_msg = ""
                if isinstance(payload, dict):
                    err_msg = payload.get("message") or payload.get("error") or str(payload)
                else:
                    err_msg = str(payload)

                return AisaResult(
                    ok=False,
                    error=f"HTTP {resp.status_code}: {err_msg}",
                    status=resp.status_code,
                    raw=payload if isinstance(payload, dict) else {},
                )

        except httpx.TimeoutException:
            logger.warning("Timeout na chamada AIsa: %s", path)
            return AisaResult(ok=False, error="timeout", status=504)
        except httpx.RequestError as exc:
            logger.warning("Erro de rede na chamada AIsa: %s", exc)
            return AisaResult(ok=False, error=f"rede: {exc}", status=502)

    # ---------------------------------------------------------
    # Status & Saldo
    # ---------------------------------------------------------
    async def get_status(self) -> AisaResult:
        """Verifica conectividade e autorização da chave."""
        return await self._request("GET", "/v1/models")

    # ---------------------------------------------------------
    # TikTok Shop (via TikHub no AIsa)
    # ---------------------------------------------------------
    async def search_tiktok_shop(
        self,
        keyword: str,
        page: int = 1,
        page_size: int = 20,
    ) -> AisaResult:
        """Busca produtos reais no TikTok Shop."""
        return await self._request(
            "GET",
            "/tikhub/tiktok/shop/web/fetch_search_products_list_v2",
            params={"keyword": keyword, "page": page, "page_size": page_size},
        )

    async def get_hot_selling_products(
        self,
        category_id: str = "",
        page: int = 1,
        page_size: int = 20,
    ) -> AisaResult:
        """Obtém produtos mais vendidos (hot-selling) no TikTok Shop."""
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if category_id:
            params["category_id"] = category_id
        return await self._request(
            "GET",
            "/tikhub/tiktok/shop/web/fetch_hot_selling_products_list",
            params=params,
        )

    async def get_product_detail(self, product_id: str) -> AisaResult:
        """Detalhes completos de um produto do TikTok Shop."""
        return await self._request(
            "GET",
            "/tikhub/tiktok/shop/web/fetch_product_detail_v3",
            params={"product_id": product_id},
        )

    # ---------------------------------------------------------
    # Tendências & Ads
    # ---------------------------------------------------------
    async def get_trending_hashtags(self, country_code: str = "BR") -> AisaResult:
        """Hashtags em alta no TikTok Ads Creative Center."""
        return await self._request(
            "GET",
            "/tikhub/tiktok/ads/get_trends_hashtag_list",
            params={"country_code": country_code},
        )

    # ---------------------------------------------------------
    # Prospecção de Leads & Criadores
    # ---------------------------------------------------------
    async def find_creator_email(self, username: str) -> AisaResult:
        """Busca e-mail verificado de criador TikTok/Instagram via WaveInflu."""
        return await self._request(
            "GET",
            "/waveinflu/email-lookup",
            params={"username": username},
        )

    async def search_creators_ai(self, query: str, platform: str = "tiktok") -> AisaResult:
        """Busca criadores por IA e nicho via WaveInflu."""
        return await self._request(
            "GET",
            "/waveinflu/ai-search",
            params={"q": query, "platform": platform},
        )

    async def search_leads_apollo(
        self,
        person_titles: list[str] | None = None,
        keywords: str = "",
        limit: int = 25,
    ) -> AisaResult:
        """Prospecção B2B de decisores e sellers via Apollo."""
        body: dict[str, Any] = {"per_page": limit}
        if person_titles:
            body["person_titles"] = person_titles
        if keywords:
            body["q_keywords"] = keywords
        return await self._request(
            "POST",
            "/apollo/contacts/search",
            json_body=body,
        )

    async def lookup_cnpj(self, cnpj: str) -> AisaResult:
        """Consulta dados cadastrais de empresa no Brasil via CNPJá."""
        clean_cnpj = "".join(c for c in cnpj if c.isdigit())
        return await self._request("GET", f"/cnpja/office/{clean_cnpj}")

    # ---------------------------------------------------------
    # Amazon Products (via DataForSEO / Commerce no AIsa)
    # ---------------------------------------------------------
    async def search_amazon_products(
        self,
        keyword: str,
        location_code: int = 2076,
        language_code: str = "pt",
        depth: int = 20,
    ) -> AisaResult:
        """Busca produtos na Amazon (Brasil por padrão) via AIsa."""
        body = [
            {
                "keyword": keyword,
                "location_code": location_code,
                "language_code": language_code,
                "depth": depth,
            }
        ]
        return await self._request(
            "POST",
            "/dataforseo/merchant/amazon/products/live/advanced",
            json_body=body,
        )

    # ---------------------------------------------------------
    # Ads Intelligence (Meta, TikTok Ads, Foreplay)
    # ---------------------------------------------------------
    async def get_ad_intelligence(self, brand_domain: str = "", query: str = "") -> AisaResult:
        """Busca inteligência de anúncios e criativos de concorrentes via Foreplay."""
        if brand_domain:
            return await self._request("GET", "/foreplay/brand/analytics", params={"domain": brand_domain})
        return await self._request("GET", "/foreplay/discovery/ads", params={"q": query} if query else None)

    # ---------------------------------------------------------
    # Visual Search / Busca por Imagem (Amazon, TikTok Shop, 1688)
    # ---------------------------------------------------------
    async def search_amazon_by_image(
        self,
        image_url: str,
        country: str = "US",
        limit: int = 10,
    ) -> AisaResult:
        """Busca produtos na Amazon correspondentes visualmente a uma foto."""
        url = "https://api.aisa.one/v1/tasks/commerce.amazon.search_by_image"
        payload = {
            "input": {
                "image_url": image_url,
                "country": country,
                "limit": limit,
            }
        }
        return await self._call_task(url, payload)

    async def search_tiktok_shop_by_image(
        self,
        image_url: str,
        country: str = "BR",
        limit: int = 10,
    ) -> AisaResult:
        """Busca produtos no TikTok Shop correspondentes visualmente a uma foto."""
        url = "https://api.aisa.one/v1/tasks/commerce.tiktok-shop.search_by_image"
        payload = {
            "input": {
                "image_url": image_url,
                "country": country,
                "limit": limit,
            }
        }
        return await self._call_task(url, payload)

    async def search_1688_by_image(
        self,
        image_url: str,
        country: str = "CN",
        limit: int = 10,
    ) -> AisaResult:
        """Busca produtos de fábrica no 1688 (China) correspondentes visualmente a uma foto."""
        url = "https://api.aisa.one/v1/tasks/commerce.alibaba-1688.search_by_image"
        payload = {
            "input": {
                "image_url": image_url,
                "country": country,
                "limit": limit,
                "sort_by": "price",
                "sort_order": "asc",
            }
        }
        return await self._call_task(url, payload)

    async def _call_task(self, url: str, payload: dict[str, Any]) -> AisaResult:
        if not self.is_configured:
            return AisaResult(ok=False, error="AISA_API_KEY não configurada", status=401)
        try:
            async with httpx.AsyncClient(timeout=self.timeout_s) as client:
                resp = await client.post(url, headers=self._headers(), json=payload)
                try:
                    data = resp.json()
                except Exception:
                    data = {"text": resp.text}

                if resp.is_success:
                    return AisaResult(ok=True, data=data, status=resp.status_code, raw=data if isinstance(data, dict) else {})
                err_msg = ""
                if isinstance(data, dict):
                    err = data.get("error")
                    if isinstance(err, dict):
                        err_msg = err.get("message") or err.get("code") or str(err)
                    else:
                        err_msg = str(data.get("message") or data)
                return AisaResult(ok=False, error=f"HTTP {resp.status_code}: {err_msg}", status=resp.status_code, raw=data if isinstance(data, dict) else {})
        except httpx.TimeoutException:
            return AisaResult(ok=False, error="timeout", status=504)
        except httpx.RequestError as exc:
            return AisaResult(ok=False, error=f"rede: {exc}", status=502)

    # ---------------------------------------------------------
    # Normalização para o Catálogo do EchoTok Hub
    # ---------------------------------------------------------
    @staticmethod
    def normalize_tiktok_shop_product(item: dict[str, Any]) -> dict[str, Any]:
        """Converte item da AIsa/TikHub para formato padrão do SQLite."""
        pid = str(
            item.get("product_id")
            or item.get("id")
            or item.get("item_id")
            or ""
        )
        title = item.get("title") or item.get("name") or "Produto TikTok Shop"
        price = float(
            item.get("price")
            or item.get("sale_price")
            or item.get("min_price")
            or 0.0
        )
        sales = int(item.get("sold_count") or item.get("sales") or 0)
        img = item.get("cover") or item.get("image") or item.get("main_image") or ""
        shop_name = item.get("shop_name") or item.get("seller_name") or ""
        url = item.get("product_url") or item.get("share_url") or ""

        return {
            "id": f"aisa_tt_{pid}" if pid else "",
            "title": title,
            "category": item.get("category_name", "Geral"),
            "price": price,
            "commission_rate": float(item.get("commission_rate", 0.0)),
            "sales_30d": sales,
            "gmv_30d": round(sales * price, 2) if price and sales else 0.0,
            "image_url": img,
            "product_url": url,
            "shop_name": shop_name,
            "channel": "tiktok",
            "source": "aisa_tikhub",
        }

    @staticmethod
    def normalize_amazon_product(item: dict[str, Any]) -> dict[str, Any]:
        """Converte item da Amazon (DataForSEO/AIsa) para formato padrão do SQLite."""
        asin = str(item.get("asin") or item.get("id") or item.get("data_asin") or "")
        title = item.get("title") or item.get("description") or "Produto Amazon"
        price_val = 0.0
        price_info = item.get("price")
        if isinstance(price_info, (int, float)):
            price_val = float(price_info)
        elif isinstance(price_info, dict):
            price_val = float(price_info.get("value") or price_info.get("current") or 0.0)
        elif isinstance(price_info, str):
            clean = "".join(c for c in price_info if c.isdigit() or c in ",.")
            try:
                price_val = float(clean.replace(",", "."))
            except Exception:
                price_val = 0.0

        rating = float(item.get("rating", {}).get("value") if isinstance(item.get("rating"), dict) else item.get("rating") or 0.0)
        reviews = int(item.get("reviews_count") or item.get("rating", {}).get("votes_count", 0) if isinstance(item.get("rating"), dict) else 0)
        img = item.get("image_url") or item.get("image") or ""
        url = item.get("url") or f"https://www.amazon.com.br/dp/{asin}" if asin else ""

        return {
            "id": f"amz_{asin}" if asin else "",
            "title": title,
            "category": item.get("category", "Amazon"),
            "price": price_val,
            "commission_rate": 0.08,  # comissão padrão de afiliados Amazon (~8%)
            "sales_30d": reviews,  # estimativa baseada em reviews
            "gmv_30d": round(reviews * price_val, 2) if price_val and reviews else 0.0,
            "image_url": img,
            "product_url": url,
            "shop_name": "Amazon",
            "channel": "amazon",
            "source": "aisa_amazon",
        }

    async def download_clean_media(self, url: str, platform: str = "tiktok") -> AisaResult:
        """Download de mídia limpa (sem marca d'água) via API AIsa social.download_media."""
        return await self._request(
            method="POST",
            path="social/download-media",
            json_body={"platform": platform, "url": url},
        )

    async def find_affiliate_content(
        self,
        product_id: str,
        country: str = "BR",
        page: int = 1,
        page_size: int = 10,
    ) -> AisaResult:
        """Busca vídeos e criativos de afiliados do TikTok Shop via AIsa."""
        return await self._request(
            method="GET",
            path="commerce/tiktok-shop/affiliate-content",
            params={
                "product_id": product_id,
                "country": country,
                "page": page,
                "page_size": page_size,
            },
        )

    @staticmethod
    def normalize_visual_item(item: dict[str, Any], channel: str) -> dict[str, Any]:
        """Normaliza um item retornado pelas buscas visuais para formato comum do Hub."""
        if channel == "amazon":
            asin = str(item.get("asin") or "")
            title = str(item.get("title") or "Produto Amazon")
            disp = item.get("display_price") or {}
            price = 0.0
            if isinstance(disp, dict) and disp.get("amount"):
                try:
                    price = float(disp["amount"])
                except Exception:
                    price = 0.0
            img = str(item.get("image_url") or "")
            url = str(item.get("url") or (f"https://www.amazon.com/dp/{asin}" if asin else ""))
            return {
                "id": f"visual_amz_{asin}",
                "title": title,
                "price": price,
                "currency": "USD" if item.get("country") == "US" else "BRL",
                "price_brl": round(price * 5.85, 2) if item.get("country") == "US" else price,
                "image_url": img,
                "product_url": url,
                "channel": "amazon",
                "channel_label": "Amazon",
                "rating": item.get("rating_score"),
                "reviews": item.get("rating_count"),
                "brand": item.get("brand") or "",
            }
        elif channel == "tiktok":
            pid = str(item.get("product_id") or "")
            title = str(item.get("title") or "Produto TikTok Shop")
            p_obj = item.get("min_price") or item.get("max_price") or {}
            price = 0.0
            currency = "BRL"
            if isinstance(p_obj, dict):
                try:
                    price = float(p_obj.get("amount") or 0.0)
                    currency = p_obj.get("currency") or "BRL"
                except Exception:
                    price = 0.0
            img = str(item.get("cover_image_url") or "")
            sales = item.get("sales_count") or 0
            return {
                "id": f"visual_tt_{pid}",
                "title": title,
                "price": price,
                "currency": currency,
                "price_brl": price,
                "image_url": img,
                "product_url": f"https://shop.tiktok.com/view/product/{pid}",
                "channel": "tiktok",
                "channel_label": "TikTok Shop",
                "sales": sales,
            }
        elif channel == "1688":
            oid = str(item.get("product_id") or item.get("offer_id") or item.get("id") or "")
            title = str(item.get("title") or "Produto 1688 Fábrica")
            raw_price = item.get("wholesale_price") or item.get("cny_price") or item.get("price") or 0.0
            if isinstance(raw_price, dict):
                raw_price = raw_price.get("amount") or 0.0
            price_cny = float(raw_price or 0.0)
            img = str(item.get("cover_image_url") or item.get("image_url") or "")
            url = str(item.get("url") or f"https://detail.1688.com/offer/{oid}.html")
            moq = int(item.get("minimum_order_quantity") or item.get("moq") or item.get("min_order_quantity") or 2)
            return {
                "id": f"visual_1688_{oid}",
                "title": title,
                "price": price_cny,
                "currency": "CNY",
                "price_brl": round(price_cny * 0.82, 2),
                "image_url": img,
                "product_url": url,
                "channel": "1688",
                "channel_label": "1688 (China Atacado)",
                "moq": moq,
                "sales_count": item.get("sales_count"),
                "trade_score": item.get("trade_score"),
                "seller_identities": item.get("seller_identities"),
                "repurchase_rate": item.get("repurchase_rate"),
            }
        return item
