#!/usr/bin/env python
"""Script para descobrir os endpoints corretos da API RapidAPI."""

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import httpx
from echotik_agent.config import load_settings


async def test_endpoints():
    """Testa várias variações de endpoint para encontrar o correto."""
    
    if not os.environ.get("RAPIDAPI_KEY"):
        print("[ERRO] RAPIDAPI_KEY não configurado!")
        return
    
    settings = load_settings()
    api_key = settings.rapidapi_key
    host = settings.rapidapi_host
    base_url = settings.rapidapi_base_url
    
    headers = {
        "X-RapidAPI-Key": api_key,
        "X-RapidAPI-Host": host,
    }
    
    # Lista de possíveis endpoints baseada no nome do playground
    possible_endpoints = [
        # Padrão assumido anteriormente
        "/amazon/search",
        "/amazon/product",
        "/amazon/reviews",
        "/amazon/offers",
        "/amazon/best-sellers",
        
        # Baseado no nome do playground: scrapeAmazonProductsPricesAsinPrime
        "/scrapeAmazonProductsPricesAsinPrime",
        "/scrape-amazon-products-prices-asin-prime",
        "/scrape_amazon_products_prices_asin_prime",
        
        # Variações com prefixo api
        "/api/amazon/search",
        "/api/v1/amazon/search",
        "/api/scrapeAmazonProductsPricesAsinPrime",
        "/v1/amazon/search",
        "/v1/scrapeAmazonProductsPricesAsinPrime",
        
        # Variações com marketplace no path
        "/search/amazon",
        "/products/amazon/search",
        "/products/search",
        
        # Variações baseadas no nome "Fast Scrapers Data Hub"
        "/data-hub/amazon/search",
        "/fast-scrapers/amazon/search",
        "/scraper/amazon/search",
        
        # Endpoints genéricos
        "/search",
        "/product",
        "/products",
    ]
    
    params = {
        "query": "iPhone 15",
        "page": 1,
        "country": "US",
        "sort_by": "RELEVANCE",
    }
    
    print("=" * 70)
    print("DESCOBRINDO ENDPOINTS CORRETOS")
    print("=" * 70)
    print(f"Base URL: {base_url}")
    print(f"Host: {host}")
    print()
    
    async with httpx.AsyncClient(headers=headers, timeout=15.0) as client:
        for endpoint in possible_endpoints:
            url = f"{base_url}{endpoint}"
            try:
                response = await client.get(url, params=params)
                status = response.status_code
                
                if status == 200:
                    print(f"[OK] FUNCIONOU: {endpoint}")
                    print(f"   Status: {status}")
                    try:
                        data = response.json()
                        if "data" in data and "products" in data["data"]:
                            print(f"   Produtos encontrados: {len(data['data']['products'])}")
                        print(f"   Response keys: {list(data.keys())}")
                    except:
                        print(f"   Response: {response.text[:200]}")
                    print()
                    
                elif status == 401:
                    print(f"[AUTH] AUTH ERROR: {endpoint} (chave invalida)")
                elif status == 403:
                    print(f"[FORBIDDEN] FORBIDDEN: {endpoint} (sem permissao no plano)")
                elif status == 404:
                    print(f"[404] 404: {endpoint}")
                elif status == 400:
                    print(f"[400] BAD REQUEST: {endpoint} - {response.text[:100]}")
                else:
                    print(f"[?] {status}: {endpoint}")
                    
            except httpx.TimeoutException:
                print(f"[TIMEOUT] {endpoint}")
            except Exception as e:
                print(f"[ERRO] {endpoint} - {e}")
    
    print("\n" + "=" * 70)
    print("TESTE CONCLUÍDO")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(test_endpoints())