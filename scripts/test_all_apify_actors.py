#!/usr/bin/env python
"""Testa todos os Apify Actors disponíveis."""

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from echotik_agent import RapidAPIApifyClient
from echotik_agent.config import load_settings as load_settings_fn
from echotik_agent.rapidapi_apify import APIFY_ACTORS


async def test_actor(client: RapidAPIApifyClient, actor_key: str, input_data: dict, name: str):
    """Testa um actor específico."""
    print(f"\n{'='*60}")
    print(f"TESTANDO: {name} ({actor_key})")
    print(f"{'='*60}")
    print(f"Input: {input_data}")
    
    try:
        result = await client.run_actor(actor_key, input_data)
        print(f"[OK] SUCESSO! Itens retornados: {len(result.data)}")
        
        # Mostra primeiros itens
        for i, item in enumerate(result.data[:3]):
            print(f"  Item {i+1}: {str(item)[:200]}")
        if len(result.data) > 3:
            print(f"  ... e mais {len(result.data) - 3} itens")
        
        return result
        
    except ValueError as e:
        print(f"[AVISO] CONFIG ERROR: {e}")
    except RuntimeError as e:
        print(f"[AVISO] RUNTIME ERROR: {e}")
    except Exception as e:
        print(f"[ERRO] {e}")
    
    return None


async def main():
    """Testa todos os actors disponíveis."""
    
    if not os.environ.get("APIFY_API_TOKEN"):
        print("[ERRO] APIFY_API_TOKEN não configurado no .env!")
        print("   Necessário para testar os actors Apify")
        return
    
    if not os.environ.get("RAPIDAPI_KEY"):
        print("[ERRO] RAPIDAPI_KEY não configurado!")
        return
    
    settings = load_settings_fn()
    client = RapidAPIApifyClient(settings)
    
    print("=" * 70)
    print("TESTE DE TODOS OS APIFY ACTORS DISPONÍVEIS")
    print("=" * 70)
    print(f"Host: {client.host}")
    print(f"Actors conhecidos: {list(APIFY_ACTORS.keys())}")
    
    # Testes para cada actor (com inputs mínimos)
    tests = [
        # Amazon
        ("amazon", {"searchTerms": ["iPhone 15"], "maxItems": 3}, "Amazon - Busca por termo"),
        #("amazon", {"asins": ["B0CHX1W1XY"]}, "Amazon - Por ASIN"),
        
        # eBay
        ("ebay", {"searchTerms": ["laptop"], "maxItems": 3}, "eBay - Busca por termo"),
        
        # Google Maps
        ("google_maps", {"queries": ["restaurantes São Paulo"], "maxItems": 3}, "Google Maps - Busca"),
        
        # YouTube
        ("youtube", {"searchTerms": ["python tutorial"], "maxItems": 3}, "YouTube - Busca vídeos"),
        
        # Instagram
        #("instagram", {"usernames": ["instagram"], "maxItems": 3}, "Instagram - Perfil"),
        
        # Google Trends
        ("google_trends", {"keywords": ["iPhone", "Samsung"], "geo": "BR", "timeRange": "now 7-d"}, "Google Trends"),
        
        # Google Search
        ("google_search", {"queries": ["melhor laptop 2024"], "maxResults": 3}, "Google Search"),
        
        # Facebook Ads
        ("facebook_ads", {"searchTerms": ["nike shoes"], "maxItems": 3}, "Facebook Ads"),
        
        # Contact Info
        #("contact_info", {"urls": ["https://example.com"]}, "Contact Info"),
    ]
    
    results = {}
    
    for actor_key, input_data, name in tests:
        result = await test_actor(client, actor_key, input_data, name)
        if result:
            results[actor_key] = result
        
        # Pausa entre testes para não hit rate limit
        await asyncio.sleep(2)
    
    await client.close()
    
    # Resumo
    print("\n" + "=" * 70)
    print("RESUMO DOS TESTES")
    print("=" * 70)
    for actor_key, result in results.items():
        print(f"[OK] {actor_key}: {len(result.data)} itens")
    
    failed = set(APIFY_ACTORS.keys()) - set(results.keys())
    for actor in failed:
        print(f"[FALHA] {actor}: Falhou ou nao testado")


if __name__ == "__main__":
    asyncio.run(main())