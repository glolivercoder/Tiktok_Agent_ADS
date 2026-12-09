#!/usr/bin/env python
"""Testa diferentes hosts possíveis para a API."""

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import httpx
from echotik_agent.config import load_settings


async def test_hosts():
    """Testa diferentes hosts possíveis."""
    
    if not os.environ.get("RAPIDAPI_KEY"):
        print("[ERRO] RAPIDAPI_KEY não configurado!")
        return
    
    settings = load_settings()
    api_key = settings.rapidapi_key
    
    # Possíveis hosts baseados no provedor HectorLebrun
    possible_hosts = [
        "fast-scrapers-data-hub.p.rapidapi.com",  # Atual
        "hectorlebrun-fast-scrapers-data-hub.p.rapidapi.com",
        "hectorlebrun-fast-scrapers.p.rapidapi.com",
        "fast-scrapers-data-hub-hectorlebrun.p.rapidapi.com",
        "scraper-data-hub.p.rapidapi.com",
        "amazon-scraper-data-hub.p.rapidapi.com",
        "fast-scrapers.p.rapidapi.com",
        "data-hub-fast-scrapers.p.rapidapi.com",
    ]
    
    # Endpoints para testar
    test_endpoints = [
        "/amazon/search",
        "/search",
        "/scrapeAmazonProductsPricesAsinPrime",
    ]
    
    params = {
        "query": "iPhone 15",
        "page": 1,
        "country": "US",
        "sort_by": "RELEVANCE",
    }
    
    print("=" * 70)
    print("TESTANDO HOSTS ALTERNATIVOS")
    print("=" * 70)
    print(f"API Key: {api_key[:20]}...")
    print()
    
    for host in possible_hosts:
        base_url = f"https://{host}"
        headers = {
            "X-RapidAPI-Key": api_key,
            "X-RapidAPI-Host": host,
        }
        
        print(f"\n[HOST] Testando: {host}")
        
        async with httpx.AsyncClient(headers=headers, timeout=10.0) as client:
            for endpoint in test_endpoints:
                url = f"{base_url}{endpoint}"
                try:
                    response = await client.get(url, params=params)
                    status = response.status_code
                    
                    if status == 200:
                        print(f"  ✅ FUNCIONOU: {endpoint}")
                        print(f"     Status: {status}")
                        try:
                            data = response.json()
                            if "data" in data and "products" in data["data"]:
                                print(f"     Produtos: {len(data['data']['products'])}")
                            print(f"     Keys: {list(data.keys())}")
                        except:
                            print(f"     Response: {response.text[:200]}")
                        print()
                        return host, endpoint  # Retorna o primeiro que funcionar
                        
                    elif status == 401:
                        print(f"  [AUTH] {endpoint} - Chave invalida para este host")
                    elif status == 403:
                        print(f"  [403] {endpoint} - Sem permissao")
                    elif status == 404:
                        print(f"  [404] {endpoint}")
                    elif status == 400:
                        print(f"  [400] {endpoint} - {response.text[:80]}")
                    else:
                        print(f"  [?] {status}: {endpoint}")
                        
                except httpx.ConnectError:
                    print(f"  [DNS] {endpoint} - Host nao resolve")
                except httpx.TimeoutException:
                    print(f"  [TIMEOUT] {endpoint}")
                except Exception as e:
                    print(f"  [ERRO] {endpoint} - {e}")
    
    print("\n" + "=" * 70)
    print("NENHUM HOST FUNCIONOU")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(test_hosts())