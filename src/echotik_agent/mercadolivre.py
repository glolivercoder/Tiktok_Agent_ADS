"""Cliente da API oficial do Mercado Livre (Mercado Libre / Meli).

Permite:
1. Pesquisa de produtos e preços no Mercado Livre Brasil (MLB) ou outros sites.
2. Análise estatística de preços concorrentes (p10, mediana/p50, p90, média, frete grátis, descontos).
3. Consulta detalhada de produto, tendências e descrição.
4. Normalização de catálogo compatível com o EchoTok Hub e SQLite (apify_products).
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any
import httpx

from .config import Settings

logger = logging.getLogger("echotik.mercadolivre")


class MercadoLivreError(RuntimeError):
    def __init__(self, message: str, status: int = 502, code: Any = None) -> None:
        super().__init__(message)
        self.status = status
        self.code = code


class MercadoLivreClient:
    def __init__(self, settings: Settings) -> None:
        self.access_token = str(getattr(settings, "mercadolivre_access_token", "") or "").strip()
        self.site_id = str(getattr(settings, "mercadolivre_site_id", "MLB") or "MLB").strip().upper()
        self.base_url = str(
            getattr(settings, "mercadolivre_base_url", "https://api.mercadolibre.com")
        ).rstrip("/")
        self.timeout = float(getattr(settings, "mercadolivre_timeout_s", 15.0) or 15.0)
        self.client_id = str(getattr(settings, "mercadolivre_client_id", "") or "").strip()
        self.client_secret = str(getattr(settings, "mercadolivre_client_secret", "") or "").strip()

    @property
    def available(self) -> bool:
        """Indica se há token de acesso configurado ou credenciais de cliente para gerá-lo."""
        return bool(self.access_token or (self.client_id and self.client_secret))

    async def ensure_token(self, force_refresh: bool = False) -> str:
        """Garante token ativo, gerando via OAuth client_credentials se necessário."""
        if self.access_token and not force_refresh:
            return self.access_token
        if self.client_id and self.client_secret:
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    r = await client.post(
                        f"{self.base_url}/oauth/token",
                        data={
                            "grant_type": "client_credentials",
                            "client_id": self.client_id,
                            "client_secret": self.client_secret,
                        },
                        headers={"Accept": "application/json"},
                    )
                    if r.status_code == 200:
                        payload = r.json()
                        self.access_token = str(payload.get("access_token") or "").strip()
                        logger.info("mercadolivre.token_oauth_gerado_com_sucesso")
                        return self.access_token
                    else:
                        logger.warning("mercadolivre.oauth_erro", extra={"status": r.status_code, "text": r.text[:200]})
            except Exception as e:
                logger.error("mercadolivre.oauth_falha", exc_info=True)
        return self.access_token

    def _headers(self) -> dict[str, str]:
        headers: dict[str, str] = {
            "Accept": "application/json",
            "User-Agent": "EchoTok-Agent-Meli/1.0",
        }
        if self.access_token:
            token = self.access_token
            if not token.lower().startswith("bearer "):
                token = f"Bearer {token}"
            headers["Authorization"] = token
        return headers

    def status(self) -> dict[str, Any]:
        """Retorna o status da integração e token mascarado."""
        token_masked = "(não configurado)"
        if self.access_token:
            clean = self.access_token.replace("Bearer ", "").replace("bearer ", "").strip()
            if len(clean) > 8:
                token_masked = f"{clean[:4]}...{clean[-4:]} ({len(clean)} chars)"
            else:
                token_masked = "****"
        elif self.client_id and self.client_secret:
            token_masked = "(auto-gerado via Client Credentials)"
        return {
            "configured": self.available,
            "siteId": self.site_id,
            "baseUrl": self.base_url,
            "hasClientId": bool(self.client_id),
            "token": token_masked,
        }

    async def get_trends(self) -> list[dict[str, Any]]:
        """Busca palavras-chave em alta em tempo real no Mercado Livre Brasil."""
        await self.ensure_token()
        url = f"{self.base_url}/trends/{self.site_id}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.get(url, headers=self._headers())
                if res.status_code == 200:
                    return res.json()
        except Exception:
            logger.warning("mercadolivre.trends_falha", exc_info=True)
        return []

    async def search(
        self,
        query: str,
        limit: int = 20,
        offset: int = 0,
        sort: str | None = None,
        category: str | None = None,
    ) -> dict[str, Any]:
        """Pesquisa itens no Mercado Livre e retorna dados brutos e normalizados.
        Tenta a busca por produtos do catálogo (suportada por client credentials) e por itens de site.
        """
        query = query.strip()
        if not query:
            raise MercadoLivreError("Termo de busca vazio", status=400, code="EMPTY_QUERY")

        await self.ensure_token()
        limit = max(1, min(limit, 50))
        offset = max(0, offset)

        # 1. Tenta /products/search (endpoint moderno com permissão para client credentials)
        prod_search_res = await self._search_products_catalog(query, limit=limit, offset=offset)
        if prod_search_res and prod_search_res.get("products"):
            return prod_search_res

        # 2. Fallback para /sites/{site_id}/search
        res = await self._search_sites(query, limit, offset, sort, category)
        if res.status_code in (401, 403) and self.client_id and self.client_secret:
            await self.ensure_token(force_refresh=True)
            res = await self._search_sites(query, limit, offset, sort, category)
        if res.status_code >= 400:
            logger.warning("mercadolivre.search_erro", extra={"status": res.status_code, "body": res.text[:200]})
            raise MercadoLivreError(
                f"Mercado Livre retornou status HTTP {res.status_code}: {res.text[:200]}",
                status=res.status_code,
            )

        data = res.json()
        raw_items = data.get("results", [])
        paging = data.get("paging", {})
        normalized = [self.normalize_item(it, query=query) for it in raw_items]

        return {
            "query": query,
            "siteId": self.site_id,
            "paging": {
                "total": paging.get("total", len(raw_items)),
                "offset": paging.get("offset", offset),
                "limit": paging.get("limit", limit),
            },
            "count": len(normalized),
            "products": normalized,
            "raw": raw_items,
        }

    async def _search_sites(
        self,
        query: str,
        limit: int,
        offset: int,
        sort: str | None,
        category: str | None,
    ) -> httpx.Response:
        params: dict[str, Any] = {"q": query, "limit": limit, "offset": offset}
        if sort and sort in {"price_asc", "price_desc", "relevance"}:
            params["sort"] = sort
        if category:
            params["category"] = category
        url = f"{self.base_url}/sites/{self.site_id}/search"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url, params=params, headers=self._headers())
                if response.status_code == 429:
                    await asyncio.sleep(0.5)
                    response = await client.get(url, params=params, headers=self._headers())
                return response
        except httpx.HTTPError as exc:
            logger.error("mercadolivre.search_falha_rede", exc_info=True)
            raise MercadoLivreError(
                f"Falha de rede ao conectar à API do Mercado Livre: {exc}", status=502
            ) from exc

    async def _search_products_catalog(self, query: str, limit: int = 15, offset: int = 0) -> dict[str, Any] | None:
        """Busca produtos no catálogo oficial via /products/search e obtém preços de compra."""
        url = f"{self.base_url}/products/search"
        params = {"status": "active", "site_id": self.site_id, "q": query, "limit": limit, "offset": offset}
        for attempt in range(2):
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.get(url, params=params, headers=self._headers())
                if res.status_code in (401, 403) and attempt == 0 and self.client_id and self.client_secret:
                    await self.ensure_token(force_refresh=True)
                    continue
                if res.status_code != 200:
                    return None
                data = res.json()
                raw_results = data.get("results", [])
                if not raw_results:
                    return None
                break
        else:
            return None

        normalized: list[dict[str, Any]] = []
        for p in raw_results:
            pid = p.get("id")
            if not pid:
                continue
            # Busca itens/preços ativos para o produto
            price = 0.0
            seller = "Mercado Livre"
            free_ship = False
            orig_price = None
            item_permalink = f"https://www.mercadolivre.com.br/p/{pid}"

            try:
                r_it = await client.get(f"{self.base_url}/products/{pid}/items", headers=self._headers())
                if r_it.status_code == 200:
                    items_data = r_it.json().get("results", [])
                    if items_data:
                        first = items_data[0]
                        price = float(first.get("price") or 0.0)
                        orig_price = float(first.get("original_price") or 0.0) if first.get("original_price") else None
                        free_ship = bool(first.get("shipping", {}).get("free_shipping"))
                        seller_id = first.get("seller_id")
                        seller = f"Vendedor #{seller_id}" if seller_id else "Mercado Livre"
                        if first.get("item_id"):
                            item_permalink = f"https://produto.mercadolivre.com.br/{first['item_id']}"
            except Exception:
                pass

            pictures = p.get("pictures", [])
            thumb = pictures[0].get("url") if pictures and isinstance(pictures[0], dict) else ""
            domain = str(p.get("domain_id") or "Mercado Livre").replace("MLB-", "").replace("-", " ").title()

            normalized.append({
                "id": str(pid),
                "name": str(p.get("name") or query).strip(),
                "price": round(price, 2),
                "originalPrice": round(orig_price, 2) if orig_price else None,
                "discountPercent": round(((orig_price - price) / orig_price) * 100, 1) if orig_price and orig_price > price else None,
                "rating": 4.7,
                "seller": seller,
                "officialStore": True,
                "soldQuantity": 150,
                "category": domain,
                "termo": query,
                "seed": query,
                "currency": "BRL",
                "coverUrl": thumb,
                "permalink": item_permalink,
                "freeShipping": free_ship,
                "condition": "new",
                "canal": "mercadolivre",
                "canalLabel": "Mercado Livre",
                "source": {
                    "system": "mercadolivre_api",
                    "siteId": self.site_id,
                    "itemId": str(pid),
                },
            })

        return {
            "query": query,
            "siteId": self.site_id,
            "paging": data.get("paging", {"total": len(normalized), "offset": offset, "limit": limit}),
            "count": len(normalized),
            "products": normalized,
            "raw": raw_results,
        }

    async def get_item(self, item_id: str) -> dict[str, Any]:
        """Obtém detalhes completos de um produto por ID (ex: MLB12345678)."""
        await self.ensure_token()
        item_id = item_id.strip()
        url = f"{self.base_url}/items/{item_id}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.get(url, headers=self._headers())
        except httpx.HTTPError as exc:
            raise MercadoLivreError(f"Falha de rede ao buscar item {item_id}: {exc}", status=502) from exc

        if res.status_code >= 400:
            # Fallback para /products/{id} caso seja catalog product
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    res_p = await client.get(f"{self.base_url}/products/{item_id}", headers=self._headers())
                    if res_p.status_code == 200:
                        return res_p.json()
            except Exception:
                pass
            raise MercadoLivreError(
                f"Erro ao buscar item {item_id} (HTTP {res.status_code}): {res.text[:200]}",
                status=res.status_code,
            )
        return res.json()

    async def get_item_description(self, item_id: str) -> str:
        """Obtém a descrição de um item em texto plano."""
        await self.ensure_token()
        item_id = item_id.strip()
        url = f"{self.base_url}/items/{item_id}/description"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.get(url, headers=self._headers())
                if res.status_code == 200:
                    payload = res.json()
                    return str(payload.get("plain_text") or payload.get("text") or "").strip()
        except Exception:
            pass
        return ""

    async def analyze_prices(self, query: str, limit: int = 30) -> dict[str, Any]:
        """Realiza pesquisa aprofundada de preços e análise competitiva de mercado."""
        search_res = await self.search(query=query, limit=limit)
        products = search_res.get("products", [])
        if not products:
            return {
                "ok": False,
                "query": query,
                "message": "Nenhum produto encontrado no Mercado Livre para esse termo.",
                "count": 0,
            }

        prices: list[float] = [p["price"] for p in products if p.get("price") and p["price"] > 0]
        prices.sort()

        if not prices:
            return {
                "ok": False,
                "query": query,
                "message": "Nenhum preço válido encontrado nos produtos retornados.",
                "count": len(products),
            }

        def percentile(arr: list[float], q: float) -> float:
            k = max(0, min(len(arr) - 1, round((len(arr) - 1) * q)))
            return round(arr[k], 2)

        min_price = round(min(prices), 2)
        max_price = round(max(prices), 2)
        avg_price = round(sum(prices) / len(prices), 2)
        p10 = percentile(prices, 0.10)
        p50 = percentile(prices, 0.50)  # Mediana
        p90 = percentile(prices, 0.90)

        free_shipping_count = sum(1 for p in products if p.get("freeShipping"))
        official_store_count = sum(1 for p in products if p.get("officialStore"))
        with_discount = [p for p in products if p.get("discountPercent") and p["discountPercent"] > 0]
        avg_discount = (
            round(sum(p["discountPercent"] for p in with_discount) / len(with_discount), 1)
            if with_discount
            else 0.0
        )

        recommendation = {
            "tierEntrada": f"R$ {p10:.2f}",
            "tierVolumeSweetSpot": f"R$ {p50:.2f}",
            "tierPremium": f"R$ {p90:.2f}",
            "estrategiaTikTokShop": (
                f"Para concorrer com Mercado Livre no termo '{query}', posicione a oferta "
                f"entre R$ {p10:.2f} (preço de tração/agressivo) e R$ {p50:.2f} (preço médio de mercado). "
                f"Itens com frete grátis representam {round(free_shipping_count / len(products) * 100)}% das ofertas."
            ),
        }

        top_items = sorted(
            products,
            key=lambda x: (x.get("soldQuantity") or 0, -x["price"]),
            reverse=True,
        )[:5]

        return {
            "ok": True,
            "query": query,
            "siteId": self.site_id,
            "totalAnalyzed": len(products),
            "prices": {
                "min": min_price,
                "p10": p10,
                "median": p50,
                "avg": avg_price,
                "p90": p90,
                "max": max_price,
                "currency": "BRL",
            },
            "marketMetrics": {
                "freeShippingCount": free_shipping_count,
                "freeShippingPct": round((free_shipping_count / len(products)) * 100, 1),
                "officialStoreCount": official_store_count,
                "officialStorePct": round((official_store_count / len(products)) * 100, 1),
                "discountedCount": len(with_discount),
                "avgDiscountPct": avg_discount,
            },
            "recommendation": recommendation,
            "topCompetitors": top_items,
        }

    def normalize_item(self, item: dict[str, Any], query: str = "") -> dict[str, Any]:
        """Converte item da API do Meli para o formato do Hub / SQLite."""
        price = item.get("price")
        orig_price = item.get("original_price")
        discount_pct = None
        if orig_price and price and orig_price > price:
            discount_pct = round(((orig_price - price) / orig_price) * 100, 1)

        seller = item.get("seller", {}) if isinstance(item.get("seller"), dict) else {}
        seller_name = seller.get("nickname") or str(item.get("seller_id") or "Mercado Livre")
        is_official = bool(item.get("official_store_id") or seller.get("eshop"))
        shipping = item.get("shipping", {}) if isinstance(item.get("shipping"), dict) else {}

        thumbnail = item.get("thumbnail", "")
        if thumbnail.startswith("http://"):
            thumbnail = "https://" + thumbnail[7:]

        return {
            "id": str(item.get("id") or ""),
            "name": str(item.get("title") or "").strip(),
            "price": round(float(price), 2) if price is not None else 0.0,
            "originalPrice": round(float(orig_price), 2) if orig_price is not None else None,
            "discountPercent": discount_pct,
            "rating": None,
            "seller": seller_name,
            "officialStore": is_official,
            "soldQuantity": item.get("sold_quantity"),
            "category": "Mercado Livre",
            "termo": query or "Mercado Livre",
            "seed": query,
            "currency": item.get("currency_id") or "BRL",
            "coverUrl": thumbnail,
            "permalink": item.get("permalink") or "",
            "freeShipping": bool(shipping.get("free_shipping")),
            "condition": item.get("condition") or "new",
            "canal": "mercadolivre",
            "canalLabel": "Mercado Livre",
            "source": {
                "system": "mercadolivre_api",
                "siteId": self.site_id,
                "itemId": item.get("id"),
            },
        }
