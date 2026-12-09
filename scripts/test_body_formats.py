#!/usr/bin/env python
"""Testa diferentes formatos de body para o endpoint POST."""

import asyncio
import os
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import httpx
from echotik_agent.config import load_settings


async def test_body_formats():
    """Testa diferentes formatos de body."""
    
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
        "Content-Type": "application/json",
    }
    
    endpoint = "/scrapeAmazonProductsPricesAsinPrime"
    url = f"{base_url}{endpoint}"
    
    # Diferentes formatos de body para testar
    test_bodies = [
        # Formato 1: array simples de ASINs
        {"asins": ["B0CHX1W1XY"]},
        
        # Formato 2: com country
        {"asins": ["B0CHX1W1XY"], "country": "US"},
        
        # Formato 3: marketplace ao invés de country
        {"asins": ["B0CHX1W1XY"], "marketplace": "US"},
        
        # Formato 4: asin singular
        {"asin": "B0CHX1W1XY"},
        
        # Formato 5: asin singular com country
        {"asin": "B0CHX1W1XY", "country": "US"},
        
        # Formato 6: lista no campo products
        {"products": ["B0CHX1W1XY"]},
        
        # Formato 7: items
        {"items": ["B0CHX1W1XY"]},
        
        # Formato 8: query param style no body
        {"query": "B0CHX1W1XY"},
        
        # Formato 9: múltiplos ASINs
        {"asins": ["B0CHX1W1XY", "B09V3KXJPB"]},
    ]
    
    print("=" * 70)
    print("TESTANDO FORMATOS DE BODY PARA POST /scrapeAmazonProductsPricesAsinPrime")
    print("=" * 70)
    print(f"URL: {url}")
    print()
    
    async with httpx.AsyncClient(headers=headers, timeout=30.0) as client:
        for i, body in enumerate(test_bodies, 1):
            print(f"[TESTE {i}] Body: {json.dumps(body)}")
            
            try:
                response = await client.post(url, json=body)
                status = response.status_code
                print(f"  Status: {status}")
                
                # Headers de rate limit
                for header in ["X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset", "Retry-After"]:
                    if header in response.headers:
                        print(f"  {header}: {response.headers[header]}")
                
                if status == 200:
                    print(f"  ✅ SUCESSO!")
                    try:
                        data = response.json()
                        print(f"  Response: {json.dumps(data, indent=2)[:500]}")
                    except:
                        print(f"  Response text: {response.text[:500]}")
                    print()
                    return body  # Retorna o formato que funcionou
                    
                elif status == 429:
                    print(f"  [RATE LIMIT] - Endpoint existe, mas rate limited")
                    retry_after = response.headers.get("Retry-After", "60")
                    print(f"  Aguardando {retry_after}s...")
                    await asyncio.sleep(int(retry_after) + 2)
                    
                elif status == 400:
                    print(f"  [400] Bad Request: {response.text[:200]}")
                    
                elif status == 404:
                    print(f"  [404] Not Found")
                    
                else:
                    print(f"  [?] {status}: {response.text[:200]}")
                    
            except httpx.TimeoutException:
                print(f"  [TIMEOUT]")
            except Exception as e:
                print(f"  [ERRO] {e}")
            
            print()
            await asyncio.sleep(1)  # Pausa entre testes
    
    print("=" * 70)
    print("NENHUM FORMATO FUNCIONOU (todos 404 ou 429)")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(test_body_formats())