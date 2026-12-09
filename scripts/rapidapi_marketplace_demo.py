#!/usr/bin/env python
"""Demo script for RapidAPI Fast Scrapers Data Hub - Multi-marketplace product research.

Usage:
    python scripts/rapidapi_marketplace_demo.py

This demonstrates:
1. Searching products on Amazon, Mercado Livre, Shopee, etc.
2. Comparing prices across marketplaces
3. Getting product details and reviews
4. Finding best sellers by category

IMPORTANT: You need to check the RapidAPI dashboard for the EXACT endpoint paths.
Common patterns to try:
- /search, /product, /reviews, /offers, /best-sellers
- /amazon/search, /amazon/product, /ebay/search, etc.
- /api/v1/search, /v1/search, etc.
"""

import asyncio
import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from echotik_agent.rapidapi_marketplace import (
    RapidAPIMarketplaceClient,
    SyncRapidAPIMarketplaceClient,
    create_marketplace_client,
)
from echotik_agent.config import load_settings


async def demo_async():
    """Async demo showing all features."""
    print("=" * 60)
    print("RapidAPI Fast Scrapers Data Hub - Multi-marketplace Demo")
    print("=" * 60)
    
    settings = load_settings()
    
    # Use marketplace-specific endpoint format: /{marketplace}/search
    # This matches the RapidAPI Fast Scrapers Data Hub pattern
    custom_endpoints = {
        "search": "/{marketplace}/search",
        "product": "/{marketplace}/product",
        "reviews": "/{marketplace}/reviews",
        "offers": "/{marketplace}/offers",
        "best_sellers": "/{marketplace}/best-sellers",
    }
    
    client = RapidAPIMarketplaceClient(settings, endpoints=custom_endpoints)
    
    try:
        # 1. Show supported marketplaces
        print("\n[MARKETPLACES] Marketplaces suportados:")
        for mp, countries in client.SUPPORTED_MARKETPLACES.items():
            print(f"  - {mp}: {', '.join(countries[:5])}{'...' if len(countries) > 5 else ''}")
        
        # 2. Search on Amazon US
        print("\n[SEARCH] Buscando 'iPhone 15' no Amazon US...")
        try:
            products = await client.search_products("iPhone 15", marketplace="amazon", country="US", page=1)
            print(f"   Encontrados: {len(products)} produtos")
            for p in products[:3]:
                print(f"   - {p.title[:60]}... | ${p.price} {p.currency} | ESTRELA {p.rating} ({p.review_count} reviews)")
        except Exception as e:
            print(f"   [AVISO] Falha na busca: {e}")
            print("   DICA: Verifique o dashboard RapidAPI para os endpoints corretos")
            products = []
        
        # 3. Search on Mercado Livre BR
        print("\n[BR] Buscando 'iPhone 15' no Mercado Livre BR...")
        try:
            products_ml = await client.search_products("iPhone 15", marketplace="mercadolivre", country="BR", page=1)
            print(f"   Encontrados: {len(products_ml)} produtos")
            for p in products_ml[:3]:
                print(f"   - {p.title[:60]}... | R$ {p.price} {p.currency} | ESTRELA {p.rating} ({p.review_count} reviews)")
        except Exception as e:
            print(f"   [AVISO] Falha na busca: {e}")
        
        # 4. Search on Shopee BR
        print("\n[SHOPEE] Buscando 'fone bluetooth' no Shopee BR...")
        try:
            products_sp = await client.search_products("fone bluetooth", marketplace="shopee", country="BR", page=1)
            print(f"   Encontrados: {len(products_sp)} produtos")
            for p in products_sp[:3]:
                print(f"   - {p.title[:60]}... | R$ {p.price} {p.currency} | ESTRELA {p.rating}")
        except Exception as e:
            print(f"   [AVISO] Falha na busca: {e}")
        
        # 5. Compare prices across marketplaces
        print("\n[COMPARE] Comparando preços de 'MacBook Pro M3' entre marketplaces...")
        try:
            comparison = await client.compare_prices(
                "MacBook Pro M3",
                marketplaces=["amazon", "mercadolivre", "ebay"],
                country="US"
            )
            for mp, prods in comparison.items():
                if prods:
                    best = min(prods, key=lambda x: x.price or float('inf'))
                    print(f"   {mp}: {len(prods)} produtos | Melhor: ${best.price} - {best.title[:50]}...")
                else:
                    print(f"   {mp}: Sem resultados ou país não suportado")
        except Exception as e:
            print(f"   [AVISO] Falha na comparação: {e}")
        
        # 6. Get product details (using first Amazon product)
        if products:
            print(f"\n[DETAILS] Detalhes do produto: {products[0].product_id}")
            try:
                details = await client.get_product_details(products[0].product_id, marketplace="amazon", country="US")
                if details:
                    print(f"   Título: {details.title}")
                    print(f"   Preço: ${details.price} {details.currency}")
                    print(f"   Marca: {details.brand}")
                    print(f"   Disponibilidade: {details.availability}")
                    print(f"   Vendedor: {details.seller} (ESTRELA {details.seller_rating})")
            except Exception as e:
                print(f"   [AVISO] Falha ao obter detalhes: {e}")
        
        # 7. Get best sellers
        print("\n[BEST] Best sellers em 'electronics' no Amazon US...")
        try:
            best_sellers = await client.get_best_sellers("electronics", marketplace="amazon", country="US")
            print(f"   Encontrados: {len(best_sellers)} produtos")
            for p in best_sellers[:5]:
                print(f"   - {p.title[:60]}... | ${p.price} | ESTRELA {p.rating}")
        except Exception as e:
            print(f"   [AVISO] Falha ao obter best sellers: {e}")
        
        # 8. Search by category
        print("\n[CATEGORY] Buscando por categoria 'smartphones' no Amazon BR...")
        try:
            cat_products = await client.search_by_category("smartphones", marketplace="amazon", country="BR")
            print(f"   Encontrados: {len(cat_products)} produtos")
        except Exception as e:
            print(f"   [AVISO] Falha na busca por categoria: {e}")
        
    except Exception as e:
        print(f"\n[ERRO] Erro geral: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.close()
    
    print("\n[OK] Demo concluído!")
    print("\n" + "=" * 60)
    print("IMPORTANTE: Se todos os endpoints falharam (404), você precisa:")
    print("1. Acessar https://rapidapi.com/fast-scrapers-fast-scrapers-default/api/fast-scrapers-data-hub")
    print("2. Ver a documentação 'Endpoints' para os paths exatos")
    print("3. Atualizar o dicionário 'custom_endpoints' no script")
    print("=" * 60)


def demo_sync():
    """Sync demo for simple use cases."""
    print("\n" + "=" * 60)
    print("Demo Síncrono (wrapper simples)")
    print("=" * 60)
    
    # Use marketplace-specific endpoint format: /{marketplace}/search
    custom_endpoints = {
        "search": "/{marketplace}/search",
        "product": "/{marketplace}/product",
        "reviews": "/{marketplace}/reviews",
        "offers": "/{marketplace}/offers",
        "best_sellers": "/{marketplace}/best-sellers",
    }
    
    client = SyncRapidAPIMarketplaceClient(endpoints=custom_endpoints)
    
    try:
        # Quick search
        try:
            products = client.search_products("kindle paperwhite", marketplace="amazon", country="US")
            print(f"\n[BOOK] Kindle Paperwhite no Amazon US: {len(products)} resultados")
            for p in products[:2]:
                print(f"   - {p.title[:50]}... | ${p.price}")
        except Exception as e:
            print(f"   [AVISO] Falha na busca: {e}")
        
        # Quick compare
        try:
            comparison = client.compare_prices("airpods pro", marketplaces=["amazon", "ebay"], country="US")
            print(f"\n[HEADPHONES] Comparação AirPods Pro:")
            for mp, prods in comparison.items():
                if prods:
                    print(f"   {mp}: {len(prods)} ofertas, menor: ${min(p.price or 9999 for p in prods)}")
                else:
                    print(f"   {mp}: Sem resultados")
        except Exception as e:
            print(f"   [AVISO] Falha na comparação: {e}")
    
    except Exception as e:
        print(f"[ERRO] Erro: {e}")
    finally:
        client.close()


def show_rate_limits():
    """Show typical rate limits info."""
    print("\n" + "=" * 60)
    print("AVISO: LIMITES DE TAXA (Rate Limits) - RapidAPI Free Tier")
    print("=" * 60)
    print("""
    Plano Free típico:
    - 100-500 requisições/mês
    - 10-50 produtos por requisição
    - Rate limit: ~5-10 req/segundo
    
    Planos pagos:
    - Basic: ~10.000 req/mês
    - Pro: ~100.000 req/mês
    - Ultra: ~500.000+ req/mês
    
    Dicas para otimizar:
    1. Use cache local (SQLite/Redis) para resultados frequentes
    2. Agrupe buscas por categoria em vez de termos individuais
    3. Use compare_prices() para buscar múltiplos marketplaces de uma vez
    4. Monitore headers: X-RateLimit-Remaining, X-RateLimit-Reset
    
    Verifique seu dashboard RapidAPI para limites exatos do seu plano.
    """)


if __name__ == "__main__":
    # Check API key
    if not os.environ.get("RAPIDAPI_KEY"):
        print("[ERRO] RAPIDAPI_KEY não configurado!")
        print("   Adicione ao .env: RAPIDAPI_KEY=sua_chave_aqui")
        print("   Obtenha em: https://rapidapi.com/fast-scrapers-fast-scrapers-default/api/fast-scrapers-data-hub")
        sys.exit(1)
    
    show_rate_limits()
    
    # Run async demo
    asyncio.run(demo_async())
    
    # Run sync demo
    demo_sync()