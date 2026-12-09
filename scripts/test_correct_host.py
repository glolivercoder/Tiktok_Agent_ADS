#!/usr/bin/env python
"""Testa o host correto com rate limit handling."""

import asyncio
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import httpx
from echotik_agent.config import load_settings


async def test_with_correct_host():
    """Testa o host que retornou 429."""
    
    if not os.environ.get("RAPIDAPI_KEY"):
        print("[ERRO] RAPIDAPI_KEY não configurado!")
        return
    
    settings = load_settings()
    api_key = settings.rapidapi_key
    
    # Host que funcionou (retornou 429 em vez de 404)
    host = "hectorlebrun-fast-scrapers-data-hub.p.rapidapi.com"
    base_url = f"https://{host}"
    
    headers = {
        "X-RapidAPI-Key": api_key,
        "X-RapidAPI-Host": host,
    }
    
    # Endpoints para testar
    test_endpoints = [
        ("GET", "/search"),
        ("GET", "/scrapeAmazonProductsPricesAsinPrime"),
        ("POST", "/scrapeAmazonProductsPricesAsinPrime"),
    ]
    
    params = {
        "query": "iPhone 15",
        "page": 1,
        "country": "US",
        "sort_by": "RELEVANCE",
    }
    
    # Para POST, o body pode ser diferente
    post_body = {
        "asins": ["B0CHX1W1XY", "B0CHX2W1XY"],  # Exemplo ASINs
        "country": "US",
    }
    
    print("=" * 70)
    print(f"TESTANDO HOST CORRETO: {host}")
    print("=" * 70)
    
    async with httpx.AsyncClient(headers=headers, timeout=30.0) as client:
        for method, endpoint in test_endpoints:
            url = f"{base_url}{endpoint}"
            print(f"\n[{method}] {endpoint}")
            print(f"URL: {url}")
            
            for attempt in range(3):
                try:
                    if method == "GET":
                        response = await client.get(url, params=params)
                    else:
                        response = await client.post(url, json=post_body)
                    
                    status = response.status_code
                    print(f"  Status: {status}")
                    
                    # Mostra headers de rate limit
                    for header in ["X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset", "Retry-After"]:
                        if header in response.headers:
                            print(f"  {header}: {response.headers[header]}")
                    
                    if status == 200:
                        print(f"  ✅ SUCESSO!")
                        try:
                            data = response.json()
                            print(f"  Response keys: {list(data.keys())}")
                            if "data" in data:
                                print(f"  Data keys: {list(data['data'].keys()) if isinstance(data['data'], dict) else 'not dict'}")
                            print(f"  Response preview: {str(data)[:500]}")
                        except:
                            print(f"  Response text: {response.text[:500]}")
                        break
                        
                    elif status == 429:
                        retry_after = response.headers.get("Retry-After", "60")
                        print(f"  [RATE LIMIT] Tentativa {attempt+1}/3 - Aguardando {retry_after}s...")
                        await asyncio.sleep(int(retry_after) + 1)
                        continue
                        
                    elif status == 400:
                        print(f"  [400] Bad Request: {response.text[:200]}")
                        break
                        
                    elif status == 401:
                        print(f"  [401] Unauthorized - Chave invalida")
                        break
                        
                    elif status == 403:
                        print(f"  [403] Forbidden - Sem permissao no plano")
                        break
                        
                    elif status == 404:
                        print(f"  [404] Not Found")
                        break
                        
                    else:
                        print(f"  [?] Status {status}: {response.text[:200]}")
                        break
                        
                except httpx.TimeoutException:
                    print(f"  [TIMEOUT] Tentativa {attempt+1}/3")
                except Exception as e:
                    print(f"  [ERRO] {e}")
                    break
            
            # Pequena pausa entre endpoints
            await asyncio.sleep(2)
    
    print("\n" + "=" * 70)
    print("TESTE CONCLUÍDO")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(test_with_correct_host())