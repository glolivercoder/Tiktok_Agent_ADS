#!/usr/bin/env python
"""Testa o formato que funcionou (com rate limit handling)."""

import asyncio
import os
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import httpx
from echotik_agent.config import load_settings


async def test_working_format():
    """Testa o formato que retornou 429."""
    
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
    
    # Formato que funcionou (retornou 429 = endpoint existe)
    body = {"asins": ["B0CHX1W1XY", "B09V3KXJPB"], "country": "US"}
    
    print("=" * 70)
    print("TESTANDO FORMATO CONFIRMADO (aguardando rate limit reset)")
    print("=" * 70)
    print(f"Body: {json.dumps(body)}")
    print()
    
    async with httpx.AsyncClient(headers=headers, timeout=60.0) as client:
        for attempt in range(5):
            print(f"[TENTATIVA {attempt + 1}/5]")
            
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
                        print(f"  Response keys: {list(data.keys()) if isinstance(data, dict) else 'list'}")
                        print(f"  Response: {json.dumps(data, indent=2)[:1000]}")
                    except:
                        print(f"  Response text: {response.text[:1000]}")
                    print()
                    return data
                    
                elif status == 429:
                    retry_after = int(response.headers.get("Retry-After", "60"))
                    print(f"  [RATE LIMIT] Aguardando {retry_after}s...")
                    await asyncio.sleep(retry_after + 2)
                    continue
                    
                elif status == 400:
                    print(f"  [400] Bad Request: {response.text[:500]}")
                    break
                    
                elif status == 404:
                    print(f"  [404] Not Found")
                    break
                    
                else:
                    print(f"  [?] {status}: {response.text[:500]}")
                    break
                    
            except httpx.TimeoutException:
                print(f"  [TIMEOUT]")
            except Exception as e:
                print(f"  [ERRO] {e}")
                break
            
            await asyncio.sleep(2)
    
    print("=" * 70)
    print("NÃO CONSEGUIU RESPOSTA 200 APÓS TENTATIVAS")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(test_working_format())