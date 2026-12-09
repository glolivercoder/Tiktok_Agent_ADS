#!/usr/bin/env python
"""Testa o endpoint Apify Actor via RapidAPI."""

import asyncio
import os
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import httpx
from echotik_agent.config import load_settings


async def test_apify_endpoint():
    """Testa o endpoint Apify Actor."""
    
    if not os.environ.get("RAPIDAPI_KEY"):
        print("[ERRO] RAPIDAPI_KEY não configurado!")
        return
    
    # Precisa do token da Apify
    apify_token = os.environ.get("APIFY_API_TOKEN") or os.environ.get("APIFY_TOKEN")
    if not apify_token:
        print("[AVISO] APIFY_TOKEN não configurado - necessário para este endpoint")
        print("   Obtenha em: https://console.apify.com/account/integrations")
        return
    
    settings = load_settings()
    api_key = settings.rapidapi_key
    host = "fast-scrapers-data-hub.p.rapidapi.com"  # Host original do curl
    base_url = f"https://{host}"
    
    headers = {
        "X-RapidAPI-Key": api_key,
        "X-RapidAPI-Host": host,
        "Content-Type": "application/json",
    }
    
    # Endpoint do curl fornecido
    endpoint = f"/v2/acts/rbbscrap~fast-amazon-scraper/run-sync-get-dataset-items?token={apify_token}"
    url = f"{base_url}{endpoint}"
    
    # Body para o Apify Actor - baseado no fast-amazon-scraper
    # Precisa verificar o input schema do actor
    test_bodies = [
        # Formato 1: category URLs
        {
            "categoryUrls": [{"url": "https://www.amazon.com/s?k=iPhone+15"}],
            "maxItems": 10,
        },
        # Formato 2: search terms
        {
            "searchTerms": ["iPhone 15"],
            "maxItems": 10,
        },
        # Formato 3: ASINs
        {
            "asins": ["B0CHX1W1XY", "B09V3KXJPB"],
        },
        # Formato 4: start URLs
        {
            "startUrls": [{"url": "https://www.amazon.com/s?k=laptop"}],
            "maxItems": 10,
        },
    ]
    
    print("=" * 70)
    print("TESTANDO ENDPOINT APIFY ACTOR (run-sync-get-dataset-items)")
    print("=" * 70)
    print(f"URL: {url}")
    print()
    
    async with httpx.AsyncClient(headers=headers, timeout=120.0) as client:
        for i, body in enumerate(test_bodies, 1):
            print(f"[TESTE {i}] Body: {json.dumps(body)}")
            
            try:
                response = await client.post(url, json=body)
                status = response.status_code
                print(f"  Status: {status}")
                
                for header in ["X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset", "Retry-After"]:
                    if header in response.headers:
                        print(f"  {header}: {response.headers[header]}")
                
                if status == 200:
                    print(f"  ✅ SUCESSO!")
                    try:
                        data = response.json()
                        print(f"  Response type: {type(data)}")
                        if isinstance(data, list):
                            print(f"  Items: {len(data)}")
                            for item in data[:3]:
                                print(f"    - {item.get('title', 'N/A')[:60]} | ${item.get('price', 'N/A')}")
                        elif isinstance(data, dict):
                            print(f"  Keys: {list(data.keys())}")
                            if "data" in data:
                                print(f"  Data: {data['data'][:3] if isinstance(data['data'], list) else data['data']}")
                    except:
                        print(f"  Response text: {response.text[:500]}")
                    print()
                    return data
                    
                elif status == 401:
                    print(f"  [401] Unauthorized - Verifique APIFY_TOKEN")
                    break
                    
                elif status == 403:
                    print(f"  [403] Forbidden")
                    
                elif status == 404:
                    print(f"  [404] Not Found")
                    
                elif status == 400:
                    print(f"  [400] Bad Request: {response.text[:300]}")
                    
                elif status == 429:
                    print(f"  [429] Rate Limited")
                    
                else:
                    print(f"  [?] {status}: {response.text[:300]}")
                    
            except httpx.TimeoutException:
                print(f"  [TIMEOUT] - Actor pode demorar para executar")
            except Exception as e:
                print(f"  [ERRO] {e}")
            
            print()
            await asyncio.sleep(2)
    
    print("=" * 70)
    print("TESTE CONCLUÍDO")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(test_apify_endpoint())