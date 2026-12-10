# EchoTok Hub Assistant (Chrome Extension MV3)

## Como instalar (1 clique, modo desenvolvedor)

1. Abra `chrome://extensions` (Chrome/Brave/Edge).
2. Ative **Modo do desenvolvedor**.
3. Clique em **Carregar sem compactação** e selecione a pasta `chrome-extension/`.
4. Clique no ícone da extensão → **Opções** e configure a URL do sidecar (`http://127.0.0.1:5077`) e o `ECHOTIK_AGENT_TOKEN` do `.env`.

## Funcionalidades

- **Mercado Livre / Amazon**: injeta botão "EchoTok · Simular margem" no preço do produto. Ao clicar, abre um drawer lateral escuro com cálculo de custo nacional vs importação (via `/sourcing/analyze-margin`).
- **TikTok Web**: injeta botão flutuante "Baixar sem marca d'água" que extrai o MP4 limpo via `/creatives/clean-url` e dispara o download via `/creatives/download`.

## Pré-requisitos

- Sidecar rodando em `127.0.0.1:5077` com `ECHOTIK_AGENT_TOKEN` configurado.
- O host da extensão já inclui `127.0.0.1:5077`.
