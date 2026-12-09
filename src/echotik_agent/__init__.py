"""EchoTok Agent sidecar — SQLite + LanceDB RAG + regras de campanha.

Serviço Python externo ao núcleo Hermes (ADR-001): LangGraph/LlamaIndex, se
vierem, ficam só aqui atrás de HTTP. Segredos nunca entram no RAG.
"""

from .config import ConfigurationError, Settings
from .main import create_app
from .rapidapi_amazon import AmazonProduct, RapidAPIAmazonClient, SyncRapidAPIAmazonClient
from .rapidapi_marketplace import (
    MarketplaceProduct,
    RapidAPIMarketplaceClient,
    SyncRapidAPIMarketplaceClient,
    create_marketplace_client,
)
from .rapidapi_apify import (
    APIFY_ACTORS,
    ApifyResult,
    RapidAPIApifyClient,
    SyncRapidAPIApifyClient,
    create_apify_client,
)
from .aisa_client import AisaClient, AisaError, AisaResult

__all__ = [
    "ConfigurationError",
    "Settings",
    "create_app",
    "AmazonProduct",
    "RapidAPIAmazonClient",
    "SyncRapidAPIAmazonClient",
    "MarketplaceProduct",
    "RapidAPIMarketplaceClient",
    "SyncRapidAPIMarketplaceClient",
    "create_marketplace_client",
    "APIFY_ACTORS",
    "ApifyResult",
    "RapidAPIApifyClient",
    "SyncRapidAPIApifyClient",
    "create_apify_client",
    "AisaClient",
    "AisaError",
    "AisaResult",
]
__version__ = "0.1.0"
