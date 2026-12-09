"""Client for RapidAPI Fast Scrapers Data Hub - Apify Actor Integration.

This client uses the Apify Actor integration via RapidAPI:
POST /v2/acts/{actor_id}/run-sync-get-dataset-items?token={APIFY_TOKEN}

Host: fast-scrapers-data-hub.p.rapidapi.com
Requires: APIFY_API_TOKEN in environment

Available Actors (rbbscrap~ prefix):
- fast-amazon-scraper        → Amazon product scraping
- fast-ebay-scraper          → eBay product scraping  
- fast-google-maps-scraper   → Google Maps places scraping
- fast-youtube-scraper       → YouTube video/channel scraping
- fast-instagram-scraper     → Instagram profile/post scraping
- fast-google-trends-scraper → Google Trends data
- fast-google-search-scraper → Google Search results
- fast-facebook-ads-scraper  → Facebook Ads Library
- fast-contact-info-scraper  → Contact info extraction
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx

from .config import load_settings


# ============================================================
# Known Actors Configuration (Template - UPDATE WITH REAL IDs)
# ============================================================

# ATENCAO: Estes IDs sao baseados nos exemplos do RapidAPI mas retornaram 404 nos testes.
# Voce DEVE atualizar com os IDs REAIS do seu Apify Console ou RapidAPI Dashboard.
# Formato: "seu-usuario~nome-do-actor" ou apenas "nome-do-actor" se for publico.

APIFY_ACTORS = {
    # E-commerce
    "amazon": "rbbscrap~fast-amazon-scraper",        # ATUALIZAR: ID real do Amazon scraper
    "ebay": "rbbscrap~fast-ebay-scraper",            # ATUALIZAR: ID real do eBay scraper
    
    # Maps & Local
    "google_maps": "rbbscrap~fast-google-maps-scraper",  # ATUALIZAR: ID real
    
    # Social Media
    "youtube": "rbbscrap~fast-youtube-scraper",      # ATUALIZAR: ID real
    "instagram": "rbbscrap~fast-instagram-scraper",  # ATUALIZAR: ID real
    "facebook_ads": "rbbscrap~fast-facebook-ads-scraper", # ATUALIZAR: ID real
    
    # Search & Trends
    "google_trends": "rbbscrap~fast-google-trends-scraper", # ATUALIZAR: ID real
    "google_search": "rbbscrap~fast-google-search-scraper", # ATUALIZAR: ID real
    
    # Data Extraction
    "contact_info": "rbbscrap~fast-contact-info-scraper",  # ATUALIZAR: ID real
}


@dataclass(frozen=True)
class ApifyResult:
    """Generic result from any Apify Actor."""
    actor: str
    data: list[dict[str, Any]]
    raw_response: dict[str, Any] | list[Any]


class RapidAPIApifyClient:
    """Generic client for RapidAPI Fast Scrapers Data Hub - Apify Actor integration.

    Uses endpoint: POST /v2/acts/{actor_id}/run-sync-get-dataset-items?token={APIFY_TOKEN}
    
    Host: fast-scrapers-data-hub.p.rapidapi.com
    Requires: APIFY_API_TOKEN environment variable
    
    Supports all actors from the rbbscrap~fast-* collection.
    """

    def __init__(
        self,
        settings: object | None = None,
        apify_token: str | None = None,
    ) -> None:
        if settings is None:
            settings = load_settings()
        self.settings = settings
        
        # Use original host for Apify integration
        self.api_key = getattr(settings, "rapidapi_key", "") or os.environ.get("RAPIDAPI_KEY", "")
        self.host = "fast-scrapers-data-hub.p.rapidapi.com"
        self.base_url = f"https://{self.host}"
        
        if not self.api_key:
            raise ValueError("RAPIDAPI_KEY não configurado. Defina no .env ou variáveis de ambiente.")
        
        # Apify token (required for this integration)
        self.apify_token = apify_token or os.environ.get("APIFY_API_TOKEN") or os.environ.get("APIFY_TOKEN", "")
        if not self.apify_token:
            raise ValueError("APIFY_API_TOKEN não configurado. Necessário para integração Apify Actor.")
        
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "X-RapidAPI-Key": self.api_key,
                "X-RapidAPI-Host": self.host,
                "Content-Type": "application/json",
            },
            timeout=180.0,  # Apify actors can take time to run
        )

    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()

    async def __aenter__(self) -> "RapidAPIApifyClient":
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    def _build_endpoint(self, actor_id: str) -> str:
        """Build the endpoint URL with actor ID and token."""
        return f"/v2/acts/{actor_id}/run-sync-get-dataset-items?token={self.apify_token}"

    def get_actor_id(self, actor_key: str) -> str:
        """Get full actor ID from short key (e.g., 'amazon' -> 'rbbscrap~fast-amazon-scraper')."""
        return APIFY_ACTORS.get(actor_key.lower(), actor_key)

    async def run_actor(
        self,
        actor_key: str,
        input_data: dict[str, Any],
    ) -> ApifyResult:
        """
        Run any Apify Actor by key or full ID.
        
        Args:
            actor_key: Short key (e.g., 'amazon', 'ebay') or full actor ID (e.g., 'rbbscrap~fast-amazon-scraper')
            input_data: Input parameters for the actor (varies by actor)
        
        Returns:
            ApifyResult with parsed data
        """
        actor_id = self.get_actor_id(actor_key)
        endpoint = self._build_endpoint(actor_id)
        
        try:
            response = await self._client.post(endpoint, json=input_data)
            
            if response.status_code == 401:
                raise ValueError("APIFY_TOKEN inválido ou expirado")
            if response.status_code == 403:
                raise ValueError(f"Sem permissão para executar Actor '{actor_id}'")
            if response.status_code == 404:
                raise ValueError(f"Actor '{actor_id}' não encontrado. Verifique o ID no Apify Console.")
            if response.status_code == 429:
                raise RuntimeError("Rate limit excedido. Aguarde antes de tentar novamente.")
            if response.status_code == 500:
                raise RuntimeError(f"Erro interno do Actor: {response.text[:200]}")
            
            response.raise_for_status()
            data = response.json()
            
            # Parse response - Apify returns dataset items directly
            if isinstance(data, list):
                items = data
            elif isinstance(data, dict):
                items = data.get("data", data.get("items", data.get("results", [])))
            else:
                items = []
            
            return ApifyResult(
                actor=actor_id,
                data=items if isinstance(items, list) else [items],
                raw_response=data,
            )
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise ValueError(f"Actor '{actor_id}' não encontrado")
            raise
        except Exception:
            raise

    # ============================================================
    # Convenience Methods for Known Actors
    # ============================================================

    # --- Amazon Scraper ---
    async def scrape_amazon_by_search(
        self,
        search_terms: list[str],
        max_items: int = 50,
        **options: Any,
    ) -> ApifyResult:
        """Scrape Amazon by search terms."""
        return await self.run_actor("amazon", {
            "searchTerms": search_terms,
            "maxItems": max_items,
            **options,
        })

    async def scrape_amazon_by_category_urls(
        self,
        category_urls: list[str],
        max_items: int = 50,
        **options: Any,
    ) -> ApifyResult:
        """Scrape Amazon by category URLs."""
        return await self.run_actor("amazon", {
            "categoryUrls": [{"url": url} for url in category_urls],
            "maxItems": max_items,
            **options,
        })

    async def scrape_amazon_by_asins(
        self,
        asins: list[str],
        **options: Any,
    ) -> ApifyResult:
        """Scrape Amazon by ASINs."""
        return await self.run_actor("amazon", {
            "asins": asins,
            **options,
        })

    async def scrape_amazon_by_start_urls(
        self,
        start_urls: list[str],
        max_items: int = 50,
        **options: Any,
    ) -> ApifyResult:
        """Scrape Amazon by start URLs."""
        return await self.run_actor("amazon", {
            "startUrls": [{"url": url} for url in start_urls],
            "maxItems": max_items,
            **options,
        })

    # --- eBay Scraper ---
    async def scrape_ebay_by_search(
        self,
        search_terms: list[str],
        max_items: int = 50,
        **options: Any,
    ) -> ApifyResult:
        """Scrape eBay by search terms."""
        return await self.run_actor("ebay", {
            "searchTerms": search_terms,
            "maxItems": max_items,
            **options,
        })

    async def scrape_ebay_by_category(
        self,
        category_ids: list[str],
        max_items: int = 50,
        **options: Any,
    ) -> ApifyResult:
        """Scrape eBay by category IDs."""
        return await self.run_actor("ebay", {
            "categoryIds": category_ids,
            "maxItems": max_items,
            **options,
        })

    # --- Google Maps Scraper ---
    async def scrape_google_maps(
        self,
        queries: list[str],
        max_items: int = 50,
        **options: Any,
    ) -> ApifyResult:
        """Scrape Google Maps by search queries."""
        return await self.run_actor("google_maps", {
            "queries": queries,
            "maxItems": max_items,
            **options,
        })

    async def scrape_google_maps_by_coordinates(
        self,
        coordinates: list[dict[str, float]],  # [{"lat": ..., "lng": ...}]
        max_items: int = 50,
        **options: Any,
    ) -> ApifyResult:
        """Scrape Google Maps by coordinates."""
        return await self.run_actor("google_maps", {
            "coordinates": coordinates,
            "maxItems": max_items,
            **options,
        })

    # --- YouTube Scraper ---
    async def scrape_youtube_videos(
        self,
        search_terms: list[str],
        max_items: int = 50,
        **options: Any,
    ) -> ApifyResult:
        """Scrape YouTube videos by search."""
        return await self.run_actor("youtube", {
            "searchTerms": search_terms,
            "maxItems": max_items,
            **options,
        })

    async def scrape_youtube_channels(
        self,
        channel_urls: list[str],
        max_items: int = 50,
        **options: Any,
    ) -> ApifyResult:
        """Scrape YouTube channels."""
        return await self.run_actor("youtube", {
            "channelUrls": channel_urls,
            "maxItems": max_items,
            **options,
        })

    # --- Instagram Scraper ---
    async def scrape_instagram_profiles(
        self,
        usernames: list[str],
        max_items: int = 50,
        **options: Any,
    ) -> ApifyResult:
        """Scrape Instagram profiles."""
        return await self.run_actor("instagram", {
            "usernames": usernames,
            "maxItems": max_items,
            **options,
        })

    async def scrape_instagram_hashtags(
        self,
        hashtags: list[str],
        max_items: int = 50,
        **options: Any,
    ) -> ApifyResult:
        """Scrape Instagram by hashtags."""
        return await self.run_actor("instagram", {
            "hashtags": hashtags,
            "maxItems": max_items,
            **options,
        })

    # --- Google Trends Scraper ---
    async def scrape_google_trends(
        self,
        keywords: list[str],
        geo: str = "US",
        time_range: str = "now 7-d",
        **options: Any,
    ) -> ApifyResult:
        """Scrape Google Trends data."""
        return await self.run_actor("google_trends", {
            "keywords": keywords,
            "geo": geo,
            "timeRange": time_range,
            **options,
        })

    # --- Google Search Scraper ---
    async def scrape_google_search(
        self,
        queries: list[str],
        max_results: int = 10,
        **options: Any,
    ) -> ApifyResult:
        """Scrape Google Search results."""
        return await self.run_actor("google_search", {
            "queries": queries,
            "maxResults": max_results,
            **options,
        })

    # --- Facebook Ads Scraper ---
    async def scrape_facebook_ads(
        self,
        search_terms: list[str],
        max_items: int = 50,
        **options: Any,
    ) -> ApifyResult:
        """Scrape Facebook Ads Library."""
        return await self.run_actor("facebook_ads", {
            "searchTerms": search_terms,
            "maxItems": max_items,
            **options,
        })

    async def scrape_facebook_ads_by_page(
        self,
        page_ids: list[str],
        max_items: int = 50,
        **options: Any,
    ) -> ApifyResult:
        """Scrape Facebook Ads by page IDs."""
        return await self.run_actor("facebook_ads", {
            "pageIds": page_ids,
            "maxItems": max_items,
            **options,
        })

    # --- Contact Info Scraper ---
    async def scrape_contact_info(
        self,
        urls: list[str],
        **options: Any,
    ) -> ApifyResult:
        """Extract contact info from URLs."""
        return await self.run_actor("contact_info", {
            "urls": urls,
            **options,
        })


# ============================================================
# Synchronous Wrapper
# ============================================================

class SyncRapidAPIApifyClient:
    """Synchronous wrapper for the async Apify client."""
    
    def __init__(
        self,
        settings: object | None = None,
        apify_token: str | None = None,
    ) -> None:
        self._async_client = RapidAPIApifyClient(settings, apify_token)
    
    def run_actor(
        self,
        actor_key: str,
        input_data: dict[str, Any],
    ) -> ApifyResult:
        import asyncio
        return asyncio.run(self._async_client.run_actor(actor_key, input_data))
    
    # Delegate all convenience methods
    def __getattr__(self, name: str) -> Any:
        async_method = getattr(self._async_client, name)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            import asyncio
            return asyncio.run(async_method(*args, **kwargs))
        return sync_wrapper
    
    def close(self) -> None:
        import asyncio
        try:
            asyncio.run(self._async_client.close())
        except RuntimeError:
            pass


async def create_apify_client(apify_token: str | None = None) -> RapidAPIApifyClient:
    """Factory function to create an Apify client with settings."""
    settings = load_settings()
    return RapidAPIApifyClient(settings, apify_token)