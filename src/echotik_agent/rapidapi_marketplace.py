"""Client for RapidAPI Fast Scrapers Data Hub - Multi-marketplace product scraping.

This client supports multiple marketplaces: Amazon, eBay, Walmart, AliExpress, 
Mercado Livre, Shopee, and more. Use for comprehensive product research across platforms.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx

from .config import load_settings


@dataclass(frozen=True)
class MarketplaceProduct:
    """Represents a product from any supported marketplace."""
    marketplace: str  # amazon, ebay, walmart, aliexpress, mercadolivre, shopee, etc.
    product_id: str   # ASIN, item_id, SKU, etc.
    title: str
    price: float | None
    currency: str
    original_price: float | None
    discount_percent: float | None
    rating: float | None
    review_count: int | None
    image_url: str | None
    product_url: str
    availability: str | None
    brand: str | None
    category: str | None
    seller: str | None
    seller_rating: float | None
    shipping_info: str | None
    location: str | None
    raw_data: dict[str, Any]


class RapidAPIMarketplaceClient:
    """Client for RapidAPI Fast Scrapers Data Hub - Multi-marketplace endpoints.

    Based on RapidAPI documentation, endpoints are marketplace-specific:
    - /amazon/search, /amazon/product, /amazon/reviews, /amazon/offers, /amazon/best-sellers
    - /ebay/search, /ebay/product, etc.
    - /mercadolivre/search, /mercadolivre/product, etc.
    """

    SUPPORTED_MARKETPLACES = {
        "amazon": ["US", "BR", "UK", "DE", "FR", "IT", "ES", "CA", "AU", "IN", "JP", "MX", "NL", "TR", "AE", "SA", "SG"],
        "ebay": ["US", "UK", "DE", "FR", "IT", "ES", "CA", "AU", "AT", "BE", "CH", "IE", "NL", "PL"],
        "walmart": ["US", "CA", "MX"],
        "aliexpress": ["global"],
        "mercadolivre": ["BR", "AR", "CL", "CO", "CR", "DO", "EC", "MX", "PA", "PE", "PY", "SV", "UY", "VE"],
        "shopee": ["BR", "SG", "MY", "TH", "VN", "PH", "TW", "ID"],
        "magazineluiza": ["BR"],
        "americanas": ["BR"],
        "casasbahia": ["BR"],
        "extra": ["BR"],
        "pontofrio": ["BR"],
        "submarino": ["BR"],
        "shoptime": ["BR"],
    }

    # Configurable endpoint paths - uses marketplace-specific pattern by default
    # e.g., /amazon/search, /ebay/search, /mercadolivre/search
    ENDPOINTS = {
        "search": "/{marketplace}/search",
        "product": "/{marketplace}/product",
        "reviews": "/{marketplace}/reviews",
        "offers": "/{marketplace}/offers",
        "best_sellers": "/{marketplace}/best-sellers",
    }

    def __init__(
        self,
        settings: object | None = None,
        endpoints: dict[str, str] | None = None,
    ) -> None:
        if settings is None:
            settings = load_settings()
        self.settings = settings
        self.api_key = getattr(settings, "rapidapi_key", "") or os.environ.get("RAPIDAPI_KEY", "")
        self.host = getattr(settings, "rapidapi_host", "") or os.environ.get("RAPIDAPI_HOST", "fast-scrapers-data-hub.p.rapidapi.com")
        self.base_url = getattr(settings, "rapidapi_base_url", "") or os.environ.get("RAPIDAPI_BASE_URL", f"https://{self.host}")
        
        if not self.api_key:
            raise ValueError("RAPIDAPI_KEY não configurado. Defina no .env ou variáveis de ambiente.")
        
        # Allow custom endpoint paths
        if endpoints:
            self.ENDPOINTS = {**self.ENDPOINTS, **endpoints}
        
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "X-RapidAPI-Key": self.api_key,
                "X-RapidAPI-Host": self.host,
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )

    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()

    async def __aenter__(self) -> "RapidAPIMarketplaceClient":
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    def get_supported_countries(self, marketplace: str) -> list[str]:
        """Get supported countries for a marketplace."""
        return self.SUPPORTED_MARKETPLACES.get(marketplace.lower(), [])

    def is_marketplace_supported(self, marketplace: str) -> bool:
        """Check if a marketplace is supported."""
        return marketplace.lower() in self.SUPPORTED_MARKETPLACES

    async def search_products(
        self,
        query: str,
        marketplace: str = "amazon",
        page: int = 1,
        country: str = "US",
        sort_by: str = "relevance",
        min_price: float | None = None,
        max_price: float | None = None,
        # Additional parameters (Amazon-specific, may work on other marketplaces)
        delivery_country: str | None = None,
        delivery_zipcode: str | None = None,
        category_id: str | None = None,
        category: str | None = None,
        product_condition: str | None = None,
        brand: str | None = None,
        seller_id: str | None = None,
        is_prime: bool | None = None,
        deals_and_discounts: str | None = None,
        four_stars_and_up: bool | None = None,
        language: str | None = None,
        additional_filters: str | None = None,
        fields: str | None = None,
    ) -> list[MarketplaceProduct]:
        """
        Search for products across any supported marketplace.
        
        Args:
            query: Search query (keywords, product ID, etc.)
            marketplace: Target marketplace (amazon, ebay, walmart, aliexpress, mercadolivre, shopee, etc.)
            page: Page number (default: 1)
            country: Country code (varies by marketplace)
            sort_by: Sort order (relevance, price_asc, price_desc, rating, newest, best_selling)
            min_price: Minimum price filter
            max_price: Maximum price filter
            delivery_country: Delivery destination country (ISO 3166-1 alpha-2)
            delivery_zipcode: Postal/ZIP code within the country marketplace
            category_id: Category/department ID (e.g., computers-intl-ship)
            category: Numeric category ID(s), comma-separated
            product_condition: Product condition (ALL, NEW, USED, RENEWED, COLLECTIBLE)
            brand: Brand name(s), comma-separated
            seller_id: Seller/merchant ID(s), comma-separated
            is_prime: Only return prime products
            deals_and_discounts: Deals filter (NONE, ALL_DISCOUNTS, TODAYS_DEALS)
            four_stars_and_up: Only 4+ star ratings
            language: Language code (e.g., en_US, pt_BR, es_ES)
            additional_filters: Additional filters from Amazon's rh parameter
            fields: Comma-separated list of fields to include
        
        Returns:
            List of MarketplaceProduct objects (empty if endpoint not found)
        
        Rate Limits (typical free tier):
            - ~100-500 requests/month depending on plan
            - 10-50 products per request
            - Check RapidAPI dashboard for your specific limits
        """
        marketplace = marketplace.lower()
        if not self.is_marketplace_supported(marketplace):
            raise ValueError(f"Marketplace '{marketplace}' não suportado. Suportados: {list(self.SUPPORTED_MARKETPLACES.keys())}")
        
        # Build params with only non-None values
        params = {
            "query": query,
            "page": page,
            "country": country.upper(),
            "sort_by": sort_by.upper(),
        }
        
        # Add optional parameters only if provided
        if min_price is not None:
            params["min_price"] = min_price
        if max_price is not None:
            params["max_price"] = max_price
        if delivery_country:
            params["delivery_country"] = delivery_country.upper()
        if delivery_zipcode:
            params["delivery_zipcode"] = delivery_zipcode
        if category_id:
            params["category_id"] = category_id
        if category:
            params["category"] = category
        if product_condition:
            params["product_condition"] = product_condition.upper()
        if brand:
            params["brand"] = brand
        if seller_id:
            params["seller_id"] = seller_id
        if is_prime:
            params["is_prime"] = "true"
        if deals_and_discounts:
            params["deals_and_discounts"] = deals_and_discounts.upper()
        if four_stars_and_up:
            params["four_stars_and_up"] = "true"
        if language:
            params["language"] = language
        if additional_filters:
            params["additional_filters"] = additional_filters
        if fields:
            params["fields"] = fields
        
        # Use marketplace-specific endpoint (e.g., /amazon/search)
        endpoint = self.ENDPOINTS["search"].format(marketplace=marketplace)
        
        try:
            response = await self._client.get(endpoint, params=params)
            if response.status_code == 404:
                return []
            response.raise_for_status()
            data = response.json()
            
            products = []
            for item in data.get("data", {}).get("products", []):
                products.append(self._parse_product(item, marketplace))
            
            return products
        except httpx.HTTPStatusError:
            return []
        except Exception:
            return []

    async def get_product_details(
        self,
        product_id: str,
        marketplace: str = "amazon",
        country: str = "US",
    ) -> MarketplaceProduct | None:
        """
        Get detailed information for a specific product.
        
        Args:
            product_id: Product identifier (ASIN for Amazon, item_id for eBay, etc.)
            marketplace: Target marketplace
            country: Country code
        
        Returns:
            MarketplaceProduct object or None if not found
        """
        marketplace = marketplace.lower()
        if not self.is_marketplace_supported(marketplace):
            raise ValueError(f"Marketplace '{marketplace}' não suportado.")
        
        params = {"product_id": product_id, "country": country.upper()}
        endpoint = self.ENDPOINTS["product"].format(marketplace=marketplace)
        
        try:
            response = await self._client.get(endpoint, params=params)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            data = response.json()
            return self._parse_product(data.get("data", {}).get("product", {}), marketplace)
        except httpx.HTTPStatusError:
            return None
        except Exception:
            return None

    async def get_product_reviews(
        self,
        product_id: str,
        marketplace: str = "amazon",
        page: int = 1,
        country: str = "US",
    ) -> list[dict[str, Any]]:
        """Get product reviews from any marketplace."""
        marketplace = marketplace.lower()
        params = {"product_id": product_id, "page": page, "country": country.upper()}
        endpoint = self.ENDPOINTS["reviews"].format(marketplace=marketplace)
        
        try:
            response = await self._client.get(endpoint, params=params)
            if response.status_code == 404:
                return []
            response.raise_for_status()
            data = response.json()
            return data.get("data", {}).get("reviews", [])
        except httpx.HTTPStatusError:
            return []
        except Exception:
            return []

    async def get_product_offers(
        self,
        product_id: str,
        marketplace: str = "amazon",
        country: str = "US",
    ) -> list[dict[str, Any]]:
        """Get product offers (different sellers, prices) from any marketplace."""
        marketplace = marketplace.lower()
        params = {"product_id": product_id, "country": country.upper()}
        endpoint = self.ENDPOINTS["offers"].format(marketplace=marketplace)
        
        try:
            response = await self._client.get(endpoint, params=params)
            if response.status_code == 404:
                return []
            response.raise_for_status()
            data = response.json()
            return data.get("data", {}).get("offers", [])
        except httpx.HTTPStatusError:
            return []
        except Exception:
            return []

    async def get_best_sellers(
        self,
        category_id: str,
        marketplace: str = "amazon",
        country: str = "US",
    ) -> list[MarketplaceProduct]:
        """Get best sellers in a category from any marketplace."""
        marketplace = marketplace.lower()
        params = {"category_id": category_id, "country": country.upper()}
        endpoint = self.ENDPOINTS["best_sellers"].format(marketplace=marketplace)
        
        try:
            response = await self._client.get(endpoint, params=params)
            if response.status_code == 404:
                return []
            response.raise_for_status()
            data = response.json()
            
            products = []
            for item in data.get("data", {}).get("products", []):
                products.append(self._parse_product(item, marketplace))
            
            return products
        except httpx.HTTPStatusError:
            return []
        except Exception:
            return []

    async def compare_prices(
        self,
        query: str,
        marketplaces: list[str] | None = None,
        country: str = "US",
    ) -> dict[str, list[MarketplaceProduct]]:
        """
        Compare prices across multiple marketplaces for the same query.
        
        Args:
            query: Search query
            marketplaces: List of marketplaces to search (default: all supported)
            country: Country code (must be supported by all marketplaces)
        
        Returns:
            Dict mapping marketplace -> list of products
        """
        if marketplaces is None:
            marketplaces = list(self.SUPPORTED_MARKETPLACES.keys())
        
        results = {}
        for mp in marketplaces:
            if not self.is_marketplace_supported(mp):
                continue
            if country.upper() not in [c.upper() for c in self.get_supported_countries(mp)]:
                continue
            
            try:
                products = await self.search_products(query, marketplace=mp, country=country, page=1)
                results[mp] = products
            except Exception:
                results[mp] = []
        
        return results

    async def search_by_category(
        self,
        category: str,
        marketplace: str = "amazon",
        country: str = "US",
        page: int = 1,
        sort_by: str = "best_selling",
    ) -> list[MarketplaceProduct]:
        """Search products by category."""
        return await self.search_products(
            query=f"category:{category}",
            marketplace=marketplace,
            country=country,
            page=page,
            sort_by=sort_by,
        )

    def _parse_product(self, data: dict[str, Any], marketplace: str) -> MarketplaceProduct:
        """Parse raw product data into MarketplaceProduct."""
        price_data = data.get("price", {})
        price = None
        currency = "USD"
        original_price = None
        discount_percent = None
        
        if price_data:
            price = price_data.get("value") or price_data.get("current_price")
            currency = price_data.get("currency", "USD")
            original_price = price_data.get("original_price") or price_data.get("list_price")
            if original_price and price and original_price > price:
                discount_percent = round(((original_price - price) / original_price) * 100, 2)
        
        seller_data = data.get("seller", {})
        seller = seller_data.get("name") if isinstance(seller_data, dict) else data.get("seller")
        seller_rating = seller_data.get("rating") if isinstance(seller_data, dict) else data.get("seller_rating")
        
        return MarketplaceProduct(
            marketplace=marketplace,
            product_id=data.get("product_id") or data.get("asin") or data.get("item_id") or data.get("sku", ""),
            title=data.get("title", ""),
            price=price,
            currency=currency,
            original_price=original_price,
            discount_percent=discount_percent,
            rating=data.get("rating"),
            review_count=data.get("review_count") or data.get("reviews_count"),
            image_url=data.get("image_url") or data.get("thumbnail") or data.get("image"),
            product_url=data.get("product_url") or data.get("url") or "",
            availability=data.get("availability") or data.get("stock_status"),
            brand=data.get("brand"),
            category=data.get("category"),
            seller=seller,
            seller_rating=seller_rating,
            shipping_info=data.get("shipping") or data.get("shipping_info"),
            location=data.get("location") or data.get("seller_location"),
            raw_data=data,
        )


async def create_marketplace_client() -> RapidAPIMarketplaceClient:
    """Factory function to create a marketplace client with settings."""
    settings = load_settings()
    return RapidAPIMarketplaceClient(settings)


# Synchronous wrapper for simple use cases
class SyncRapidAPIMarketplaceClient:
    """Synchronous wrapper for the async client."""
    
    def __init__(
        self,
        settings: object | None = None,
        endpoints: dict[str, str] | None = None,
    ) -> None:
        self._async_client = RapidAPIMarketplaceClient(settings, endpoints)
    
    def search_products(
        self,
        query: str,
        marketplace: str = "amazon",
        page: int = 1,
        country: str = "US",
        sort_by: str = "relevance",
        min_price: float | None = None,
        max_price: float | None = None,
    ) -> list[MarketplaceProduct]:
        import asyncio
        return asyncio.run(self._async_client.search_products(query, marketplace, page, country, sort_by, min_price, max_price))
    
    def get_product_details(
        self,
        product_id: str,
        marketplace: str = "amazon",
        country: str = "US",
    ) -> MarketplaceProduct | None:
        import asyncio
        return asyncio.run(self._async_client.get_product_details(product_id, marketplace, country))
    
    def get_product_reviews(
        self,
        product_id: str,
        marketplace: str = "amazon",
        page: int = 1,
        country: str = "US",
    ) -> list[dict[str, Any]]:
        import asyncio
        return asyncio.run(self._async_client.get_product_reviews(product_id, marketplace, page, country))
    
    def get_product_offers(
        self,
        product_id: str,
        marketplace: str = "amazon",
        country: str = "US",
    ) -> list[dict[str, Any]]:
        import asyncio
        return asyncio.run(self._async_client.get_product_offers(product_id, marketplace, country))
    
    def get_best_sellers(
        self,
        category_id: str,
        marketplace: str = "amazon",
        country: str = "US",
    ) -> list[MarketplaceProduct]:
        import asyncio
        return asyncio.run(self._async_client.get_best_sellers(category_id, marketplace, country))
    
    def compare_prices(
        self,
        query: str,
        marketplaces: list[str] | None = None,
        country: str = "US",
    ) -> dict[str, list[MarketplaceProduct]]:
        import asyncio
        return asyncio.run(self._async_client.compare_prices(query, marketplaces, country))
    
    def search_by_category(
        self,
        category: str,
        marketplace: str = "amazon",
        country: str = "US",
        page: int = 1,
        sort_by: str = "best_selling",
    ) -> list[MarketplaceProduct]:
        import asyncio
        return asyncio.run(self._async_client.search_by_category(category, marketplace, country, page, sort_by))
    
    def get_supported_countries(self, marketplace: str) -> list[str]:
        return self._async_client.get_supported_countries(marketplace)
    
    def is_marketplace_supported(self, marketplace: str) -> bool:
        return self._async_client.is_marketplace_supported(marketplace)
    
    def close(self) -> None:
        """Close the async client. Safe to call multiple times."""
        import asyncio
        try:
            asyncio.run(self._async_client.close())
        except RuntimeError:
            # Event loop already closed or other issue - ignore
            pass