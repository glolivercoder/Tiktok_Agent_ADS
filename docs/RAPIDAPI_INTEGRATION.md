# Integração RapidAPI Fast Scrapers Data Hub

Este projeto integra a **Fast Scrapers Data Hub** da RapidAPI para pesquisa de produtos Amazon.

## 🚀 Duas Abordagens Descobertas

### Abordagem 1: API Direta (Provedor: HectorLebrun) ✅ FUNCIONA
- **Host**: `hectorlebrun-fast-scrapers-data-hub.p.rapidapi.com`
- **Endpoint principal**: `POST /scrapeAmazonProductsPricesAsinPrime`
- **Função**: Buscar preços por ASIN (não busca por palavra-chave)
- **Body**: `{"asins": ["B0CHX1W1XY"], "country": "US"}`

### Abordagem 2: Apify Actor via RapidAPI (Host Original) ⚠️ REQUER APIFY_TOKEN
- **Host**: `fast-scrapers-data-hub.p.rapidapi.com`
- **Endpoint**: `POST /v2/acts/{actor-id}/run-sync-get-dataset-items?token={APIFY_TOKEN}`
- **Função**: Executa Apify Actor síncrono para scraping completo
- **Actor testado**: `rbbscrap~fast-amazon-scraper` (retornou 404 - pode não existir)

---

## 📦 Instalação

### 1. Configurar variáveis de ambiente (`.env`)

```bash
# RapidAPI Fast Scrapers Data Hub
# Abordagem 1 (API Direta - HectorLebrun):
RAPIDAPI_KEY=ea30df725emsh20a1568aa0912f5p11cfffjsn8ba501121153
RAPIDAPI_HOST=hectorlebrun-fast-scrapers-data-hub.p.rapidapi.com
RAPIDAPI_BASE_URL=https://hectorlebrun-fast-scrapers-data-hub.p.rapidapi.com

# Abordagem 2 (Apify Actor - Host Original):
# RAPIDAPI_HOST=fast-scrapers-data-hub.p.rapidapi.com
# RAPIDAPI_BASE_URL=https://fast-scrapers-data-hub.p.rapidapi.com
# APIFY_API_TOKEN=apify_api_xxxxxxxxxxxxx  # Necessário para Abordagem 2
```

> ⚠️ **Importante**: Dois hosts diferentes para duas APIs diferentes:
> - `hectorlebrun-fast-scrapers-data-hub.p.rapidapi.com` → API direta de preços por ASIN
> - `fast-scrapers-data-hub.p.rapidapi.com` → Apify Actor integration (requer APIFY_TOKEN)

### 2. Instalar dependências

```bash
pip install -e .
```

## 💻 Uso

### Configuração de Endpoints

A API usa endpoints específicos por marketplace no formato `/{marketplace}/{operation}`:
- `/amazon/search`, `/amazon/product`, `/amazon/reviews`, `/amazon/offers`, `/amazon/best-sellers`
- `/ebay/search`, `/ebay/product`, etc.
- `/mercadolivre/search`, `/mercadolivre/product`, etc.

```python
# Configuração recomendada de endpoints
custom_endpoints = {
    "search": "/{marketplace}/search",
    "product": "/{marketplace}/product",
    "reviews": "/{marketplace}/reviews",
    "offers": "/{marketplace}/offers",
    "best_sellers": "/{marketplace}/best-sellers",
}
```

### Cliente Assíncrono (Recomendado)

```python
import asyncio
from echotik_agent import RapidAPIMarketplaceClient, load_settings

async def main():
    settings = load_settings()
    
    # Configure endpoints for marketplace-specific paths
    custom_endpoints = {
        "search": "/{marketplace}/search",
        "product": "/{marketplace}/product",
        "reviews": "/{marketplace}/reviews",
        "offers": "/{marketplace}/offers",
        "best_sellers": "/{marketplace}/best-sellers",
    }
    
    client = RapidAPIMarketplaceClient(settings, endpoints=custom_endpoints)
    
    try:
        # Busca simples no Amazon US
        products = await client.search_products(
            query="iPhone 15",
            marketplace="amazon",
            country="US",
            page=1,
            sort_by="RELEVANCE",  # RELEVANCE, LOWEST_PRICE, HIGHEST_PRICE, REVIEWS, NEWEST, BEST_SELLERS
            min_price=500,
            max_price=2000,
            product_condition="NEW",
            is_prime=True,
        )
        
        # Busca com filtros avançados (parâmetros da API)
        products = await client.search_products(
            query="laptop",
            marketplace="amazon",
            country="BR",
            category_id="computers-intl-ship",
            brand="Apple,Dell,Lenovo",
            deals_and_discounts="TODAYS_DEALS",
            four_stars_and_up=True,
            language="pt_BR",
        )
        
        # Comparar preços entre marketplaces
        comparison = await client.compare_prices(
            "MacBook Pro M3",
            marketplaces=["amazon", "mercadolivre", "ebay"],
            country="US"
        )
        
        # Best sellers
        best_sellers = await client.get_best_sellers(
            "electronics",
            marketplace="amazon",
            country="US"
        )
        
        # Detalhes do produto
        details = await client.get_product_details(
            "B0CHX1W1XY",  # ASIN
            marketplace="amazon",
            country="US"
        )
        
        # Reviews do produto
        reviews = await client.get_product_reviews(
            "B0CHX1W1XY",
            marketplace="amazon",
            page=1,
            country="US"
        )
        
        # Ofertas (vendedores/preços diferentes)
        offers = await client.get_product_offers(
            "B0CHX1W1XY",
            marketplace="amazon",
            country="US"
        )
        
    finally:
        await client.close()

asyncio.run(main())
```

### Cliente Síncrono (Simples)

```python
from echotik_agent import SyncRapidAPIMarketplaceClient

# Configure endpoints for marketplace-specific paths
custom_endpoints = {
    "search": "/{marketplace}/search",
    "product": "/{marketplace}/product",
    "reviews": "/{marketplace}/reviews",
    "offers": "/{marketplace}/offers",
    "best_sellers": "/{marketplace}/best-sellers",
}

client = SyncRapidAPIMarketplaceClient(endpoints=custom_endpoints)

# Busca rápida
products = client.search_products("kindle", marketplace="amazon", country="US")

# Busca com filtros
products = client.search_products(
    query="laptop",
    marketplace="amazon",
    country="BR",
    sort_by="LOWEST_PRICE",
    min_price=1000,
    max_price=5000,
    product_condition="NEW",
    brand="Apple,Dell",
)

# Comparação rápida
comparison = client.compare_prices("airpods pro", marketplaces=["amazon", "ebay"], country="US")

client.close()
```

### Cliente Amazon Específico

```python
from echotik_agent import RapidAPIAmazonClient, load_settings

async def main():
    settings = load_settings()
    
    # Amazon client uses /amazon/* endpoints by default
    client = RapidAPIAmazonClient(settings)
    
    # Busca com todos os parâmetros da API
    products = await client.search_products(
        query="laptop",
        country="US",
        page=1,
        sort_by="RELEVANCE",           # RELEVANCE, LOWEST_PRICE, HIGHEST_PRICE, REVIEWS, NEWEST, BEST_SELLERS
        delivery_country="US",
        delivery_zipcode="90210",
        category_id="computers-intl-ship",
        category="565108,13896615011",
        min_price=500,
        max_price=3000,
        product_condition="NEW",       # ALL, NEW, USED, RENEWED, COLLECTIBLE
        brand="Apple,Dell,Lenovo,HP",
        seller_id="A02211013Q5HP3OMSZC7W",
        is_prime=True,
        deals_and_discounts="TODAYS_DEALS",  # NONE, ALL_DISCOUNTS, TODAYS_DEALS
        four_stars_and_up=True,
        language="en_US",
        additional_filters="p_n_feature_browse-bin%3A2656022011",
        fields="product_price,product_url,is_best_seller,sales_volume",
    )
    
    details = await client.get_product_details("B0CHX1W1XY", country="US")
    reviews = await client.get_product_reviews("B0CHX1W1XY", page=1, country="US")
    offers = await client.get_product_offers("B0CHX1W1XY", country="US")
    best_sellers = await client.get_best_sellers("electronics", country="US")
    
    # ✅ NOVO: Buscar preços por ASIN (endpoint principal desta API)
    prices = await client.get_product_prices_by_asin(
        asins=["B0CHX1W1XY", "B09V3KXJPB", "B0CHX2W1XY"],
        country="US"
    )
    for p in prices:
        print(f"{p.get('title', 'N/A')[:50]} - ${p.get('price', 'N/A')}")
    
    # Buscar produto único por ASIN
    product = await client.search_products_by_asin("B0CHX1W1XY", country="US")
    if product:
        print(f"Produto: {product.title} - ${product.price}")
    
    await client.close()
```

### Cliente Apify Actor (Abordagem 2 - Scraping Completo)

```python
from echotik_agent import RapidAPIApifyClient, load_settings

async def main():
    settings = load_settings()
    
    # Requer APIFY_API_TOKEN no .env
    # Host: fast-scrapers-data-hub.p.rapidapi.com (host original)
    client = RapidAPIApifyClient(settings)
    
    try:
        # Busca por termos de pesquisa (scraping completo)
        products = await client.scrape_by_search_terms(
            search_terms=["iPhone 15", "laptop gaming"],
            max_items=20,
        )
        for p in products:
            print(f"{p.title[:60]} - ${p.price} {p.currency} - ⭐ {p.rating}")
        
        # Busca por URLs de categoria
        products = await client.scrape_by_category_urls(
            category_urls=["https://www.amazon.com/s?k=smartphone"],
            max_items=30,
        )
        
        # Busca por ASINs específicos
        products = await client.scrape_by_asins(
            asins=["B0CHX1W1XY", "B09V3KXJPB"],
        )
        
        # Busca por URLs iniciais customizadas
        products = await client.scrape_by_start_urls(
            start_urls=["https://www.amazon.com/s?k=headphones"],
            max_items=15,
        )
        
    except ValueError as e:
        print(f"Erro de configuração: {e}")
        print("Verifique: APIFY_API_TOKEN no .env e Actor ID correto")
    except RuntimeError as e:
        print(f"Erro de execução: {e}")
    finally:
        await client.close()

asyncio.run(main())
```

> ⚠️ **IMPORTANTE - ATENÇÃO**: Todos os Actor IDs padrão (`rbbscrap~fast-*`) retornaram **404 Not Found** nos testes!
> 
> **Você PRECISA atualizar os IDs no código ou passar o ID correto:**
> 
> 1. Acesse [Apify Console](https://console.apify.com/actors) ou [RapidAPI Dashboard](https://rapidapi.com/HectorLebrun/api/fast-scrapers-data-hub)
> 2. Encontre os Actor IDs reais disponíveis para sua conta/plano
> 3. Atualize o dicionário `APIFY_ACTORS` em `src/echotik_agent/rapidapi_apify.py` OU passe o ID direto:
> 
> ```python
> # Opção 1: Atualizar no código (rapidapi_apify.py)
> APIFY_ACTORS = {
>     "amazon": "seu-usuario~seu-amazon-scraper",  # ID REAL AQUI
>     "ebay": "seu-usuario~seu-ebay-scraper",
>     # ...
> }
> 
> # Opção 2: Passar ID direto (recomendado para testes)
> client = RapidAPIApifyClient(settings, actor_id="seu-usuario~seu-amazon-scraper")
> result = await client.run_actor("amazon", {"searchTerms": ["iPhone 15"]})
> ```
> 
> **Atores disponíveis no Fast Scrapers Data Hub (precisam ter IDs reais):**
> - `amazon` - Amazon product scraping
> - `ebay` - eBay product scraping
> - `google_maps` - Google Maps places
> - `youtube` - YouTube videos/channels
> - `instagram` - Instagram profiles/posts
> - `facebook_ads` - Facebook Ads Library
> - `google_trends` - Google Trends data
> - `google_search` - Google Search results
> - `contact_info` - Contact info extraction

### Cliente Genérico (Recomendado - Suporta Todos os Atores)

```python
from echotik_agent import RapidAPIApifyClient, load_settings

async def main():
    settings = load_settings()
    
    # IMPORTANTE: Configure os Actor IDs reais antes de usar!
    # Veja a seção acima sobre como obter IDs reais
    client = RapidAPIApifyClient(settings)
    
    try:
        # --- Amazon (precisa de Actor ID real) ---
        # products = await client.scrape_amazon_by_search(["iPhone 15"], max_items=10)
        
        # --- eBay (precisa de Actor ID real) ---
        # products = await client.scrape_ebay_by_search(["laptop"], max_items=10)
        
        # --- Google Maps (precisa de Actor ID real) ---
        # places = await client.scrape_google_maps(["restaurantes São Paulo"], max_items=20)
        
        # --- YouTube (precisa de Actor ID real) ---
        # videos = await client.scrape_youtube_videos(["python tutorial"], max_items=10)
        
        # --- Instagram (precisa de Actor ID real) ---
        # profiles = await client.scrape_instagram_profiles(["instagram", "nike"], max_items=5)
        
        # --- Google Trends (precisa de Actor ID real) ---
        # trends = await client.scrape_google_trends(["iPhone", "Samsung"], geo="BR", time_range="now 7-d")
        
        # --- Google Search (precisa de Actor ID real) ---
        # results = await client.scrape_google_search(["melhor laptop 2024"], max_results=10)
        
        # --- Facebook Ads (precisa de Actor ID real) ---
        # ads = await client.scrape_facebook_ads(["nike shoes"], max_items=20)
        
        # --- Contact Info (precisa de Actor ID real) ---
        # contacts = await client.scrape_contact_info(["https://empresa.com/contato"])
        
        # --- USO GENÉRICO (qualquer actor com ID real) ---
        # actor_id_real = "seu-usuario~seu-actor-personalizado"
        # result = await client.run_actor("amazon", {"searchTerms": ["teste"]})  # usa ID do dicionário
        # result = await client.run_actor(actor_id_real, {"customInput": "valor"})  # ID direto
        
        print("Configure os Actor IDs reais antes de executar!")
        print("Veja: https://console.apify.com/actors")
        
    except ValueError as e:
        print(f"Erro de configuração: {e}")
    except RuntimeError as e:
        print(f"Erro de execução: {e}")
    finally:
        await client.close()

asyncio.run(main())
```

### MarketplaceProduct
```python
MarketplaceProduct(
    marketplace="amazon",
    product_id="B0CHX1W1XY",
    title="Apple iPhone 15 Pro Max 256GB Natural Titanium",
    price=1199.0,
    currency="USD",
    original_price=1299.0,
    discount_percent=7.7,
    rating=4.7,
    review_count=12450,
    image_url="https://...",
    product_url="https://www.amazon.com/dp/B0CHX1W1XY",
    availability="In Stock",
    brand="Apple",
    category="Cell Phones",
    seller="Amazon.com",
    seller_rating=4.8,
    shipping_info="FREE Shipping",
    location="US",
    raw_data={...}
)
```

### ApifyProduct
```python
ApifyProduct(
    asin="B0CHX1W1XY",
    title="Apple iPhone 15 Pro Max 256GB Natural Titanium",
    price=1199.0,
    currency="USD",
    original_price=1299.0,
    discount_percent=7.7,
    rating=4.7,
    review_count=12450,
    image_url="https://...",
    product_url="https://www.amazon.com/dp/B0CHX1W1XY",
    availability="In Stock",
    brand="Apple",
    category="Cell Phones",
    seller="Amazon.com",
    seller_rating=4.8,
    raw_data={...}
)
```

## ⚠️ Rate Limits

| Plano | Requisições/Mês | Produtos/Req | Req/Seg |
|-------|-----------------|--------------|---------|
| Free  | 100-500         | 10-20        | 5       |
| Basic | ~10.000         | 20-50        | 10      |
| Pro   | ~100.000        | 50+          | 20      |
| Ultra | 500.000+        | 100+         | 50      |

**Headers de resposta para monitorar:**
- `X-RateLimit-Limit` - Limite total
- `X-RateLimit-Remaining` - Restante no período
- `X-RateLimit-Reset` - Timestamp de reset (Unix)

### Dicas de Otimização
1. **Cache local** - Armazene resultados em SQLite/Redis
2. **Batch requests** - Use `compare_prices()` para múltiplos marketplaces
3. **Filtros server-side** - Use `min_price`, `max_price`, `sort_by`
4. **Paginação** - Busque apenas páginas necessárias

## 📋 Parâmetros da API (Baseado na Documentação Oficial)

### Parâmetros Obrigatórios
| Parâmetro | Tipo | Descrição |
|-----------|------|-----------|
| `query` | String | Termo de busca (texto livre ou ASIN do produto) |

### Parâmetros Opcionais - Amazon Search
| Parâmetro | Tipo | Padrão | Descrição |
|-----------|------|--------|-----------|
| `page` | Number | 1 | Página de resultados a retornar |
| `country` | String | US | Define domínio Amazon, país, idioma e moeda. Valores: US, AU, BR, CA, CN, FR, DE, IN, IT, MX, NL, SG, ES, TR, AE, GB, JP, SA, PL, SE, BE, EG, ZA, IE |
| `delivery_country` | String | - | País de entrega (ISO 3166-1 alpha-2). Combinações suportadas: DE→NL/DK/IL, US→IL, FR/IT/ES→NL |
| `delivery_zipcode` | String | - | CEP/ZIP para cálculo de frete e disponibilidade. Não pode combinar com `delivery_country` |
| `sort_by` | Enum | RELEVANCE | Ordem dos resultados: RELEVANCE, LOWEST_PRICE, HIGHEST_PRICE, REVIEWS, NEWEST, BEST_SELLERS |
| `category_id` | String | aps | ID da categoria/departamento (ex: computers-intl-ship). Use endpoint de categorias para listar |
| `category` | String | - | ID numérico da categoria Amazon (ex: 2858778013). Múltiplos separados por vírgula |
| `min_price` | Number | - | Preço mínimo (na moeda do país selecionado) |
| `max_price` | Number | - | Preço máximo (na moeda do país selecionado) |
| `product_condition` | Enum | ALL | Condição: ALL, NEW, USED, RENEWED, COLLECTIBLE |
| `brand` | String | - | Marca(s) específica(s), separadas por vírgula |
| `seller_id` | String | - | ID do vendedor/merchant, múltiplos separados por vírgula |
| `is_prime` | Boolean | false | Apenas produtos Prime |
| `deals_and_discounts` | Enum | NONE | Ofertas: NONE, ALL_DISCOUNTS, TODAYS_DEALS |
| `four_stars_and_up` | Boolean | false | Apenas produtos com 4+ estrelas |
| `language` | String | - | Idioma dos resultados (ex: en_US, pt_BR, es_ES) |
| `additional_filters` | String | - | Filtros extras do parâmetro `rh` da URL do Amazon |
| `fields` | String | - | Lista de campos a incluir (projeção), separados por vírgula. Ex: product_price,product_url,is_best_seller,sales_volume |

### Códigos de País Suportados
US, AU, BR, CA, CN, FR, DE, IN, IT, MX, NL, SG, ES, TR, AE, GB, JP, SA, PL, SE, BE, EG, ZA, IE

### Idiomas por País
- US: en_US, es_US
- BR: pt_BR
- CA: en_CA, fr_CA
- FR: fr_FR, en_GB
- DE: de_DE, en_GB, cs_CZ, nl_NL, pl_PL, tr_TR, da_DK
- IN: en_IN, hi_IN, ta_IN, te_IN, kn_IN, ml_IN, bn_IN, mr_IN
- MX: es_MX
- ES: es_ES, pt_PT, en_GB
- JP: ja_JP, en_US, zh_CN

## 🔧 Configuração MCP (Opcional)

Para usar via MCP (Model Context Protocol):

```json
{
  "mcpServers": {
    "rapidapi-fast-scrapers": {
      "command": "npx",
      "args": [
        "mcp-remote",
        "https://mcp.rapidapi.com",
        "--header",
        "x-api-host: fast-scrapers-data-hub.p.rapidapi.com",
        "--header",
        "x-api-key: ${RAPIDAPI_KEY}"
      ]
    }
  }
}
```

Arquivo salvo em: `mcp_config_rapidapi.json`

## 📁 Estrutura de Arquivos

```
src/echotik_agent/
├── rapidapi_amazon.py      # Cliente específico Amazon
├── rapidapi_marketplace.py # Cliente multi-marketplace
├── config.py               # Configuração (inclui RapidAPI settings)
└── __init__.py             # Exports públicos

scripts/
└── rapidapi_marketplace_demo.py  # Demo completo

docs/
└── RAPIDAPI_INTEGRATION.md       # Esta documentação

mcp_config_rapidapi.json          # Config MCP
```

## 🧪 Executar Demo

```bash
cd F:\Projetos2026\Tiktok_Agent_ADS
python scripts/rapidapi_marketplace_demo.py
```

## 🔗 Links Úteis

- [RapidAPI Fast Scrapers Data Hub](https://rapidapi.com/fast-scrapers-fast-scrapers-default/api/fast-scrapers-data-hub)
- [Documentação da API](https://rapidapi.com/fast-scrapers-fast-scrapers-default/api/fast-scrapers-data-hub/endpoints)
- [Dashboard RapidAPI](https://rapidapi.com/developer/dashboard)

## 📝 Notas

- A chave API incluída (`ea30df725emsh20a1568aa0912f5p11cfffjsn8ba501121153`) é de exemplo
- Para produção, obtenha sua própria chave em rapidapi.com
- Respeite os rate limits para evitar bloqueios
- Use HTTPS sempre (já configurado no cliente)