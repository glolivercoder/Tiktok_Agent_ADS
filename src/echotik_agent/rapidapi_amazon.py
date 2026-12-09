"""Client for RapidAPI Fast Scrapers Data Hub - Amazon product scraping."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx

from .config import load_settings


@dataclass(frozen=True)
class AmazonProduct:
    """Represents an Amazon product from the API."""
    asin: str
    title: str
    price: float | None
    currency: str
    rating: float | None
    review_count: int | None
    image_url: str | None
    product_url: str
    availability: str | None
    brand: str | None
    category: str | None
    raw_data: dict[str, Any]


class RapidAPIAmazonClient:
    """Client for RapidAPI Fast Scrapers Data Hub Amazon endpoints.

    Based on: https://rapidapi.com/fast-scrapers-fast-scrapers-default/api/fast-scrapers-data-hub
    Endpoint: GET /amazon/search (and other amazon/* endpoints)
    """

    # Configurable endpoint paths - override if API uses different paths
    # Based on RapidAPI playground: /scrapeAmazonProductsPricesAsinPrime (POST with ASINs)
    # Note: This API is primarily for getting prices by ASIN, not for keyword search
    ENDPOINTS = {
        "search": "/amazon/search",           # For keyword search (if available on this host)
        "prices_by_asin": "/scrapeAmazonProductsPricesAsinPrime",  # For getting prices by ASIN (POST) - PRIMARY ENDPOINT
        "product": "/amazon/product",
        "reviews": "/amazon/reviews",
        "offers": "/amazon/offers",
        "best_sellers": "/amazon/best-sellers",
        "categories": "/amazon/categories",
    }

    # Valid sort_by values per API docs
    SORT_OPTIONS = {
        "relevance": "RELEVANCE",
        "price_asc": "LOWEST_PRICE",
        "price_desc": "HIGHEST_PRICE",
        "reviews": "REVIEWS",
        "newest": "NEWEST",
        "best_sellers": "BEST_SELLERS",
    }

    # Valid product_condition values
    CONDITION_OPTIONS = ["ALL", "NEW", "USED", "RENEWED", "COLLECTIBLE"]

    # Valid deals_and_discounts values
    DEALS_OPTIONS = ["NONE", "ALL_DISCOUNTS", "TODAYS_DEALS"]

    # Supported countries per API docs
    SUPPORTED_COUNTRIES = [
        "US", "AU", "BR", "CA", "CN", "FR", "DE", "IN", "IT", "MX",
        "NL", "SG", "ES", "TR", "AE", "GB", "JP", "SA", "PL", "SE",
        "BE", "EG", "ZA", "IE"
    ]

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

    def _normalize_sort_by(self, sort_by: str) -> str:
        """Convert user-friendly sort_by to API values."""
        return self.SORT_OPTIONS.get(sort_by.lower(), sort_by.upper())

    def _validate_country(self, country: str) -> str:
        """Validate and normalize country code."""
        country_upper = country.upper()
        if country_upper not in self.SUPPORTED_COUNTRIES:
            # Don't raise, just warn - API will return 400 if invalid
            pass
        return country_upper

    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()

    async def __aenter__(self) -> "RapidAPIAmazonClient":
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def search_products(
        self,
        query: str,
        page: int = 1,
        country: str = "US",
        sort_by: str = "relevance",
        # Additional API parameters
        delivery_country: str | None = None,
        delivery_zipcode: str | None = None,
        category_id: str | None = None,
        category: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        product_condition: str = "ALL",
        brand: str | None = None,
        seller_id: str | None = None,
        is_prime: bool = False,
        deals_and_discounts: str = "NONE",
        four_stars_and_up: bool = False,
        language: str | None = None,
        additional_filters: str | None = None,
        fields: str | None = None,
    ) -> list[AmazonProduct]:
        """
        Search for Amazon products using RapidAPI Fast Scrapers Data Hub.
        
        Args:
            query: Search query (supports both free-form text queries or a product ASIN)
            page: Results page to return (default: 1)
            country: Sets the Amazon domain, marketplace country, language and currency (default: US)
                     Allowed: US, AU, BR, CA, CN, FR, DE, IN, IT, MX, NL, SG, ES, TR, AE, GB, JP, SA, PL, SE, BE, EG, ZA, IE
            sort_by: Return results in a specific sort order (default: RELEVANCE)
                     Allowed: RELEVANCE, LOWEST_PRICE, HIGHEST_PRICE, REVIEWS, NEWEST, BEST_SELLERS
            delivery_country: Delivery destination country (ISO 3166-1 alpha-2)
            delivery_zipcode: Postal/ZIP code within the country marketplace
            category_id: Find products in a specific category/department (e.g., computers-intl-ship)
            category: Filter by specific numeric Amazon category ID(s), comma-separated
            min_price: Only return products with price greater than this value
            max_price: Only return products with price lower than this value
            product_condition: Return products in specific condition (default: ALL)
                              Allowed: ALL, NEW, USED, RENEWED, COLLECTIBLE
            brand: Find products with specific brand(s), comma-separated
            seller_id: Find products sold by specific seller(s), comma-separated
            is_prime: Only return prime products (default: false)
            deals_and_discounts: Return deals and discounts (default: NONE)
                                Allowed: NONE, ALL_DISCOUNTS, TODAYS_DEALS
            four_stars_and_up: Return products with 4+ star ratings (default: false)
            language: Language of results (e.g., en_US, pt_BR, es_ES)
            additional_filters: Any filters from Amazon's rh parameter
            fields: Comma-separated list of product fields to include
        
        Returns:
            List of AmazonProduct objects
        
        Rate Limits:
            - Check RapidAPI dashboard for your plan limits
            - Typical free tier: ~100-500 requests/month
        """
        # Build params with only non-None values
        params = {
            "query": query,
            "page": page,
            "country": self._validate_country(country),
            "sort_by": self._normalize_sort_by(sort_by),
        }
        
        # Add optional parameters only if provided
        if delivery_country:
            params["delivery_country"] = delivery_country.upper()
        if delivery_zipcode:
            params["delivery_zipcode"] = delivery_zipcode
        if category_id:
            params["category_id"] = category_id
        if category:
            params["category"] = category
        if min_price is not None:
            params["min_price"] = min_price
        if max_price is not None:
            params["max_price"] = max_price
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
        
        # Use the configured endpoint (default: /amazon/search)
        endpoint = self.ENDPOINTS["search"]
        
        try:
            response = await self._client.get(endpoint, params=params)
            if response.status_code == 404:
                # Return empty list - endpoint needs to be configured correctly
                return []
            response.raise_for_status()
            data = response.json()
            
            products = []
            for item in data.get("data", {}).get("products", []):
                products.append(self._parse_product(item))
            
            return products
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return []
            # For other errors, log and return empty
            return []
        except Exception:
            return []

    async def get_product_details(self, asin: str, country: str = "US") -> AmazonProduct | None:
        """
        Get detailed information for a specific product by ASIN.
        
        Args:
            asin: Amazon Standard Identification Number
            country: Country code
        
        Returns:
            AmazonProduct object or None if not found
        """
        params = {"asin": asin, "country": self._validate_country(country)}
        endpoint = self.ENDPOINTS["product"]
        
        try:
            response = await self._client.get(endpoint, params=params)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            data = response.json()
            return self._parse_product(data.get("data", {}).get("product", {}))
        except httpx.HTTPStatusError:
            return None
        except Exception:
            return None

    async def get_product_reviews(
        self,
        asin: str,
        page: int = 1,
        country: str = "US",
    ) -> list[dict[str, Any]]:
        """
        Get product reviews.
        
        Args:
            asin: Amazon Standard Identification Number
            page: Page number
            country: Country code
        
        Returns:
            List of review dictionaries
        """
        params = {"asin": asin, "page": page, "country": self._validate_country(country)}
        endpoint = self.ENDPOINTS["reviews"]
        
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
        asin: str,
        country: str = "US",
    ) -> list[dict[str, Any]]:
        """
        Get product offers (different sellers, prices).
        
        Args:
            asin: Amazon Standard Identification Number
            country: Country code
        
        Returns:
            List of offer dictionaries
        """
        params = {"asin": asin, "country": self._validate_country(country)}
        endpoint = self.ENDPOINTS["offers"]
        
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
        country: str = "US",
    ) -> list[AmazonProduct]:
        """
        Get best sellers in a category.
        
        Args:
            category_id: Amazon category ID (e.g., "electronics", "books", "home-garden")
            country: Country code
        
        Returns:
            List of AmazonProduct objects
        """
        params = {"category_id": category_id, "country": self._validate_country(country)}
        endpoint = self.ENDPOINTS["best_sellers"]
        
        try:
            response = await self._client.get(endpoint, params=params)
            if response.status_code == 404:
                return []
            response.raise_for_status()
            data = response.json()
            
            products = []
            for item in data.get("data", {}).get("products", []):
                products.append(self._parse_product(item))
            
            return products
        except httpx.HTTPStatusError:
            return []
        except Exception:
            return []

    async def get_product_prices_by_asin(
        self,
        asins: list[str],
        country: str = "US",
    ) -> list[dict[str, Any]]:
        """
        Get product prices by ASIN using the scrapeAmazonProductsPricesAsinPrime endpoint.
        
        This is the endpoint shown in RapidAPI playground: POST /scrapeAmazonProductsPricesAsinPrime
        Host: hectorlebrun-fast-scrapers-data-hub.p.rapidapi.com
        
        Args:
            asins: List of Amazon ASINs (e.g., ["B0CHX1W1XY", "B0CHX2W1XY"])
            country: Country code (US, BR, UK, etc.)
        
        Returns:
            List of product price data dictionaries
        
        Note: 
            - This endpoint requires POST with ASINs in the body: {"asins": [...], "country": "US"}
            - Rate limited - check RapidAPI dashboard for limits
            - Free tier may have very low limits (429 errors)
        """
        endpoint = self.ENDPOINTS.get("prices_by_asin", "/scrapeAmazonProductsPricesAsinPrime")
        
        # Body format confirmed from RapidAPI playground
        body = {
            "asins": asins,
            "country": self._validate_country(country),
        }
        
        try:
            response = await self._client.post(endpoint, json=body)
            if response.status_code == 404:
                return []
            if response.status_code == 429:
                # Rate limited - return empty but log
                return []
            response.raise_for_status()
            data = response.json()
            
            # Parse response - structure depends on API
            if isinstance(data, list):
                return data
            elif isinstance(data, dict):
                if "data" in data:
                    return data["data"] if isinstance(data["data"], list) else [data["data"]]
                elif "products" in data:
                    return data["products"] if isinstance(data["products"], list) else [data["products"]]
            
            return [data] if data else []
        except httpx.HTTPStatusError:
            return []
        except Exception:
            return []

    async def search_products_by_asin(
        self,
        asin: str,
        country: str = "US",
    ) -> AmazonProduct | None:
        """
        Search for a single product by ASIN using the prices endpoint.
        
        Args:
            asin: Amazon Standard Identification Number
            country: Country code
        
        Returns:
            AmazonProduct object or None if not found
        """
        prices = await self.get_product_prices_by_asin([asin], country)
        if prices:
            return self._parse_product(prices[0])
        return None

    def _parse_product(self, data: dict[str, Any]) -> AmazonProduct:
        """Parse raw product data into AmazonProduct."""
        price_data = data.get("price", {})
        price = None
        currency = "USD"
        if price_data:
            price = price_data.get("value")
            currency = price_data.get("currency", "USD")
        
        return AmazonProduct(
            asin=data.get("asin", ""),
            title=data.get("title", ""),
            price=price,
            currency=currency,
            rating=data.get("rating"),
            review_count=data.get("review_count"),
            image_url=data.get("image_url") or data.get("thumbnail"),
            product_url=data.get("product_url", f"https://www.amazon.com/dp/{data.get('asin', '')}"),
            availability=data.get("availability"),
            brand=data.get("brand"),
            category=data.get("category"),
            raw_data=data,
        )


async def create_amazon_client() -> RapidAPIAmazonClient:
    """Factory function to create an Amazon client with settings."""
    settings = load_settings()
    return RapidAPIAmazonClient(settings)


# Synchronous wrapper for simple use cases
class SyncRapidAPIAmazonClient:
    """Synchronous wrapper for the async client."""
    
    def __init__(
        self,
        settings: object | None = None,
        endpoints: dict[str, str] | None = None,
    ) -> None:
        self._async_client = RapidAPIAmazonClient(settings, endpoints)
    
    def search_products(
        self,
        query: str,
        page: int = 1,
        country: str = "US",
        sort_by: str = "relevance",
    ) -> list[AmazonProduct]:
        import asyncio
        return asyncio.run(self._async_client.search_products(query, page, country, sort_by))
    
    def get_product_details(self, asin: str, country: str = "US") -> AmazonProduct | None:
        import asyncio
        return asyncio.run(self._async_client.get_product_details(asin, country))
    
    def get_product_reviews(
        self,
        asin: str,
        page: int = 1,
        country: str = "US",
    ) -> list[dict[str, Any]]:
        import asyncio
        return asyncio.run(self._async_client.get_product_reviews(asin, page, country))
    
    def get_product_offers(
        self,
        asin: str,
        country: str = "US",
    ) -> list[dict[str, Any]]:
        import asyncio
        return asyncio.run(self._async_client.get_product_offers(asin, country))
    
    def get_best_sellers(
        self,
        category_id: str,
        country: str = "US",
    ) -> list[AmazonProduct]:
        import asyncio
        return asyncio.run(self._async_client.get_best_sellers(category_id, country))
    
    def close(self) -> None:
        """Close the async client. Safe to call multiple times."""
        import asyncio
        try:
            asyncio.run(self._async_client.close())
        except RuntimeError:
            # Event loop already closed or other issue - ignore
            pass