#!/usr/bin/env python
"""Quick test for the Amazon client with proper endpoint configuration."""

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from echotik_agent import RapidAPIAmazonClient
from echotik_agent.config import load_settings


async def test_amazon_client():
    """Test the Amazon client with proper endpoint config."""
    
    # Check API key
    if not os.environ.get("RAPIDAPI_KEY"):
        print("[ERRO] RAPIDAPI_KEY não configurado!")
        return
    
    settings = load_settings()
    
    # The Amazon client defaults to /amazon/* endpoints
    client = RapidAPIAmazonClient(settings)
    
    print("=" * 60)
    print("Testando RapidAPIAmazonClient")
    print("=" * 60)
    print(f"Base URL: {client.base_url}")
    print(f"Endpoints: {client.ENDPOINTS}")
    print()
    
    try:
        # Test search with basic parameters
        print("[TESTE 1] Busca simples: 'iPhone 15' no Amazon US")
        products = await client.search_products(
            query="iPhone 15",
            country="US",
            page=1,
            sort_by="RELEVANCE"
        )
        print(f"   Resultado: {len(products)} produtos")
        for p in products[:3]:
            print(f"   - {p.title[:60]}... | ${p.price} {p.currency} | ⭐ {p.rating}")
        
        # Test search with advanced parameters
        print("\n[TESTE 2] Busca com filtros: 'laptop' no Amazon BR")
        products = await client.search_products(
            query="laptop",
            country="BR",
            page=1,
            sort_by="LOWEST_PRICE",
            min_price=2000,
            max_price=8000,
            product_condition="NEW",
            brand="Apple,Dell,Lenovo",
            language="pt_BR"
        )
        print(f"   Resultado: {len(products)} produtos")
        for p in products[:3]:
            print(f"   - {p.title[:60]}... | R$ {p.price} {p.currency}")
        
        # Test product details (if we have products)
        if products:
            print(f"\n[TESTE 3] Detalhes do produto: {products[0].asin}")
            details = await client.get_product_details(products[0].asin, country="BR")
            if details:
                print(f"   Título: {details.title}")
                print(f"   Preço: {details.price} {details.currency}")
                print(f"   Marca: {details.brand}")
                print(f"   Disponibilidade: {details.availability}")
        
        # Test best sellers
        print("\n[TESTE 4] Best sellers: 'electronics' no Amazon US")
        best_sellers = await client.get_best_sellers("electronics", country="US")
        print(f"   Resultado: {len(best_sellers)} produtos")
        for p in best_sellers[:5]:
            print(f"   - {p.title[:60]}... | ${p.price} | ⭐ {p.rating}")
        
    except Exception as e:
        print(f"[ERRO] {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.close()
    
    print("\n[OK] Testes concluídos!")


if __name__ == "__main__":
    asyncio.run(test_amazon_client())