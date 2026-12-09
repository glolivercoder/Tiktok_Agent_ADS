#!/usr/bin/env python
"""Testa o endpoint de preços por ASIN (POST /scrapeAmazonProductsPricesAsinPrime)."""

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from echotik_agent import RapidAPIAmazonClient
from echotik_agent.config import load_settings


async def test_asin_prices():
    """Testa buscar preços por ASIN."""
    
    if not os.environ.get("RAPIDAPI_KEY"):
        print("[ERRO] RAPIDAPI_KEY não configurado!")
        return
    
    settings = load_settings()
    
    print("=" * 70)
    print("TESTANDO ENDPOINT DE PREÇOS POR ASIN")
    print("=" * 70)
    print(f"Host: {settings.rapidapi_host}")
    print(f"Base URL: {settings.rapidapi_base_url}")
    print()
    
    client = RapidAPIAmazonClient(settings)
    
    # ASINs conhecidos para teste
    test_asins = [
        "B0CHX1W1XY",  # iPhone 15 Pro Max
        "B0CHX2W1XY",  # iPhone 15 Pro
        "B09V3KXJPB",  # Kindle Paperwhite
    ]
    
    try:
        print("[TESTE 1] Buscar preços para múltiplos ASINs (US)")
        prices = await client.get_product_prices_by_asin(test_asins, country="US")
        print(f"   Resultado: {len(prices)} produtos")
        for p in prices:
            print(f"   - ASIN: {p.get('asin', 'N/A')}")
            print(f"     Título: {p.get('title', 'N/A')[:60]}")
            print(f"     Preço: {p.get('price', 'N/A')} {p.get('currency', 'USD')}")
            print(f"     Disponibilidade: {p.get('availability', 'N/A')}")
            print()
        
        print("[TESTE 2] Buscar preços para ASIN único (BR)")
        prices_br = await client.get_product_prices_by_asin(["B0CHX1W1XY"], country="BR")
        print(f"   Resultado: {len(prices_br)} produtos")
        for p in prices_br:
            print(f"   - {p.get('title', 'N/A')[:60]} | R$ {p.get('price', 'N/A')}")
        
        print("[TESTE 3] Buscar produto único por ASIN")
        product = await client.search_products_by_asin("B0CHX1W1XY", country="US")
        if product:
            print(f"   ✅ Produto encontrado:")
            print(f"     Título: {product.title}")
            print(f"     Preço: ${product.price} {product.currency}")
            print(f"     ASIN: {product.asin}")
        else:
            print("   Não encontrado")
        
    except Exception as e:
        print(f"[ERRO] {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.close()
    
    print("\n[OK] Testes concluídos!")


if __name__ == "__main__":
    asyncio.run(test_asin_prices())