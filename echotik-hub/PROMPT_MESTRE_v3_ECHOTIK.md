# Prompt Mestre v3 · EchoTok Hub

**Data:** 26/10/2026 · **Idioma:** pt-BR · **Status:** documento-empresa para reconstrução/evolução do produto

Este documento substitui o prompt original do usuário. Ele (1) analisa o texto original, (2) registra os fatos verificados sobre a EchoTok com fontes e datas, (3) entrega o prompt mestre melhorado pronto para uso, (4) lista 15 ideias de viabilidade e (5) dá os prompts para Google Stitch / AI Studio v3. O app que materializa este documento é o `index.html` desta pasta (EchoTok Hub, estilo data-terminal).

---

## 1. Análise do prompt original

### 1.1 Pontos fortes (mantidos)

- **Meta concreta e pessoal:** passar de 3.000 seguidores num perfil musical a receber as primeiras comissões de afiliado no TikTok Shop Brasil. Isso ancora todo o produto em uma pessoa real, com prazo e número.
- **TikTok primeiro:** foco em uma plataforma evita dispersão. EchoTok cobre TikTok Shop bem; os 7 canais de Ads (dropdown) ficam como gestão, não como descoberta.
- **Orgânico antes de Ads:** a ordem certa para quem não tem verba. Ads entra quando o orgânico já provou o gancho.
- **Pedidos específicos que viraram features:** top 10 produtos com temperatura, sazonalidade, nichos/subnichos, reclamações e confiança, Plano 3K, agente especialista, aba Ads.

### 1.2 Pontos fracos (corrigidos nesta versão)

| Problema do original | Correção na v3 |
|---|---|
| Mistura EchoTok e Kalodata sem avaliar custo | EchoTok é a fonte (plano Pro da web custa US$ 19,10/mês no anual; Kalodata parte de centenas de dólares/ano). A decisão está registrada na aba Dados |
| Pede scraping de dados de produto sem dizer se é permitido | Aba Dados usa apenas API oficial (Data API da EchoTok) e importação CSV dos próprios dados; nenhum scraping |
| "Bypass de aprovação" como objetivo | Substituído por trilha de aprovação honesta no Plano 3K (conta corporativa, Seller Center, 5 vídeos com a nova bio antes de pedir aprovação). Prompt do agente nunca instrui contorno de regra |
| Sem origem dos números (tudo parece real) | Estado declarado em toda tela: "fonte: feed simulado" até a chave/API entrar; botão "Voltar aos dados simulados"; teste de chave honesto que avisa que não fez chamada real |
| Sem arquitetura técnica | Orquestração multi-agente definida (LangGraph + LlamaIndex com HITL) e 4 subagentes por função, na seção 5 |
| Sem MVP nem custos | Roadmap de 4 semanas e tabela de custos na seção 6 |

### 1.3 Riscos assumidos e mitigados

1. **Dados simulados**: honestos por design. KPIs totais são calculados das linhas (GMV R$ 5.739.795; 98.550 unidades; ROAS 2,47×), então a substituição pelos dados reais propaga sozinha.
2. **"Bypass"**: removido. Aprovação depende de requisitos objetivos do TikTok Shop; o produto ajuda a cumprir, não a contornar.
3. **Custo da API**: calculadora na aba Dados (chamadas/dia × preço por mil) e piso anual de ¥0,001/chamada como referência de negociação.
4. **Dependência de terceiro**: CSV de importação como plano B se a API mudar; contrato de dados documentado no modelo de CSV da aba Dados.

---

## 2. Fatos verificados sobre a EchoTok (26/10/2026)

Fontes: site oficial `echotik.live`, documentação `opendocs.echotik.live/en` e páginas de planos, consultadas em 26/10/2026. Revalidar antes de contratar; preços deste segmento mudam com frequência.

| Fato | Valor verificado | Onde aparece no app |
|---|---|---|
| Interface web (descoberta) | Plano Free US$ 0 · Basic US$ 9,90/mês · Pro US$ 19,10/mês (recomendado) · Enterprise US$ 29,10/mês, faturamento anual | Tabela "Planos EchoTok" na aba Dados |
| Data API (automação) | Chave free do MVP limita a **50 requisições por dia** (racionamento local na aba Configurações) | Card EchoTok + contador local |
| Custo por chamada (docs da API) | A partir de US$ 0,001 por chamada no plano anual (≈ R$ 5,40 por mil; a calculadora da aba Dados usa R$ 5 por mil como default) | Hint da calculadora de custo |
| Contato comercial | API: `huangshan@echosell.com` · Interface web: `massif@echotik.live` | Hint da calculadora |
| Documentação | https://opendocs.echotik.live/en (link direto na aba Dados) | Botão "Documentação oficial" |
| Cobertura | Rankings e métricas do TikTok Shop (BR e outros mercados), produtos, nichos, sazonalidade | Modelagem das views do app |
| Kalodata (descartado) | Preço anual alto para o momento do projeto | Nota de decisão na aba Dados |

### 2.1 Limites das APIs gratuitas dos agentes (verificados 26/10/2026)

Fontes: docs oficiais de cada provedor (`openrouter.ai/docs/api-reference/limits`, `ai.google.dev/gemini-api/docs/rate-limits`, `serpapi.com/pricing`, `platform.claude.com/docs/en/about-claude/pricing`, `developers.openai.com/api/docs/pricing`, `api-docs.deepseek.com`). A aba Configurações do app traz esses limites numa tabela com contador local por provedor e trava o botão de teste antes de estourar a cota.

| Provedor | Limite verificado | Proteção no app |
|---|---|---|
| OpenRouter (:free) | 20 req/min e 50 req/dia sem créditos; 1.000 req/dia a partir de 10 créditos comprados. `GET /api/v1/key` devolve o contador real da chave | Contador local 50/dia; teste lê o contador real |
| Google Gemini (free tier) | Free por modelo (3.8/3.6 Flash, Flash-Lites, TTS, transcrição); RPM/TPM/RPD por modelo, publicados no AI Studio — números não fixados nos docs | Limite local editável (default 250/dia) |
| SerpAPI (Free) | 250 buscas/mês com throughput de 50/hora; `account.json` devolve o saldo real do mês | Contador local 250/mês; teste lê o saldo real |
| EchoTok (chave free) | 50 requisições/dia (conta do MVP) | Contador local trava em 50/dia |
| Claude / OpenAI / DeepSeek | Sem camada grátis (pay-as-you-go) | Card marca "pago por uso"; foco na calculadora de gastos |
| OmniRouter | Agregador compatível com OpenAI; domínio `api.omnirouter.ai` não respondeu na consulta de 26/10/2026 | Endpoint base editável no card |

**Modelos e preços por 1M de tokens (US$, consultados nas tabelas oficiais em 26/10/2026):** Gemini 3.8/3.6 Flash 0,75/3,75 (até 31/12/2026), 3.5 Flash-Lite 0,30/2,50, 3.1 Pro 2,00/12,00, 4 Argon 2,00/10,00 (intro até 30/11/2026); Claude Haiku 5.5 0,10/0,50, Sonnet 5.5 2,00/10,00, Opus 5.5 4,00/20,00, Fable 5.1 10,00/50,00; OpenAI GPT-6.1 Sol 2,00/10,00, GPT-6 Luna 0,10/0,50, GPT-5.4 Mini 0,75/4,50, GPT-5.1 1,25/10,00, GPT-5.3 Codex 1,75/14,00. DeepSeek (deepseek-flash, deepseek-v4-pro): preço não verificado hoje — os campos da calculadora são editáveis. Revalidar antes de fechar conta.

**Aba Configurações (nova):** guarda as chaves dos 6 LLMs + SerpAPI + EchoTok (só no navegador, `localStorage`), dropdowns de modelo por tipo (chat, código, imagem, TTS, embeddings) com filtro grátis/pagos, teste de conexão real de leitura por provedor (OpenRouter e SerpAPI devolvem contadores reais), trava anti-estouro nos limites free e calculadora de gasto por dia/30 dias com câmbio editável. Favicon da aba vira engrenagem quando a rota é `#/config`.

**Leitura de custo para este projeto:** usar a interface web no plano Pro para o dia a dia manual (busca, rankings, exportação) e a Data API apenas quando o agente precisar automatizar; com 300 chamadas/dia a R$ 5 o mil, o custo fica em R$ 45/mês.

---

## 3. Prompt mestre v3 (pronto para uso)

Copie o bloco abaixo em qualquer agente de código (OpenCode, Claude Code, Cursor). Ele descreve o produto completo; o `index.html` desta pasta já é a implementação de referência da fase 1.

```text
CONTEXTO
Você é meu parceiro de engenharia e produto. Vamos construir o "EchoTok Hub": um hub de
afiliados do TikTok Shop Brasil para um único usuário, eu, criador musical com 3.000
seguidores que quer as primeiras comissões de afiliado. A fonte de dados de mercado é a
EchoTok (echotik.live): interface web no plano Pro para o dia a dia e Data API para
automação do agente (docs em opendocs.echotik.live/en; trial com 100 chamadas grátis;
contato comercial massif@echotik.live; piso anual de ¥0,001/chamada).

OBJETIVO DO USUÁRIO
1. Sair do perfil musical e aprovar uma conta de afiliado no TikTok Shop Brasil.
2. Escolher 2 a 3 produtos com demanda alta e concorrência viável (nichos/subnichos).
3. Publicar orgânico diário com roteiros baseados em ganchos que funcionam no nicho.
4. Só depois, rodar Ads com guardrails (ROAS-alvo 2,0× e pausa automática após 3 dias
   abaixo do alvo) e verba pequena.

REQUISITOS DE PRODUTO (fase 1, app local em HTML único)
9 telas com navegação hash-route e rail de ícones no desktop (phonebar + sheet no celular):
1. VISÃO GERAL: KPIs calculados das linhas (GMV, unidades, comissão média, verba em ads,
   ROAS), termômetro de temperatura de vendas (elemento-assinatura, escala 0 a 100°C com
   cor por faixa), top 10 produtos por temperatura, sazonalidade do líder com projeção,
   velocidade diária de 14 dias, fila de campanhas e subnichos em aquecimento.
2. PRODUTOS: tabela filtrável por categoria e ordenável por temperatura/GMV/unidades.
3. DETALHE DO PRODUTO: 3 abas, Desempenho (GMV, unidades, comissão, sazonalidade 14 pontos,
   velocidade), Qualidade e confiança (anel de satisfação, reclamações por tema, confiança
   em kv) e Ângulos de venda (ganchos e roteiro de 15s por produto).
4. NICHOS: score de oportunidade, série de crescimento, subnichos e tabela de score.
5. CAMPANHAS: KPIs da semana, painel "Proteções acionadas" (campanhas pagas com gasto que
   estão abaixo do alvo; campanha pausada sai da lista), tabela completa com pausar/
   retomar/diagnóstico, diagnóstico que preenche o chat do agente.
6. ADS: dropdown de 7 plataformas (TikTok Ads, Meta Ads, Google Ads, Kwai Ads, Shopee Ads,
   Mercado Ads, Amazon Ads) com objetivo, formato recomendado, campos de entrada, gatilhos
   de escala, regras de compliance e playbook.
7. PLANO 3K: checklist de 8 passos da aprovação (persistido no navegador), pareto 80/20,
   modelo de bio, configurações do TikTok que aumentam engajamento, trilha de 30 dias.
8. AGENTE: chat por regras sobre os dados da sessão (roteiros, comissão/margem, aprovação,
   sazonalidade, diagnóstico de campanha, nichos, temperatura), perguntas rápidas, contexto
   do produto selecionado; modo demonstração declarado até haver LLM/API real.
9. DADOS: seleção de fonte (simulado ou Data API), chave da API persistida localmente com
   teste honesto, tabela de planos EchoTok, calculadora de custo da API
   (chamadas/dia × preço por mil), importação de CSV com modelo para download e reset.

REGRAS DE HONESTIDADE
- Cada tela declara a fonte ("feed simulado" até a API entrar).
- Totais sempre calculados das linhas (nunca hardcoded).
- Ações que precisariam de backend avisam o que fizeram de verdade.

REGRAS DE DESIGN (estilo data-terminal)
- Dark da marca TikTok: fundo #0A0E14, texto #E7ECF3, ciano #25F4EE e vermelho #FE2C55
  apenas como acento (live, negativo, ação primária).
- Figuras e números em JetBrains Mono; texto em Public Sans; bordas 1px, sombras apenas
  em overlays (dialog, toast).
- Um único h1 visível por rota: o título da view ativa é promovido a h1, os demais são h2.
- Tabelas com dados-label no celular; gráficos em canvas com fallback textual.
- Acessibilidade: contraste AA, foco visível, aria-labels em controles de ícone.

STACK E ARQUITETURA (fase 2, quando sair do HTML único)
- Front: o mesmo HTML único pode evoluir para Vite + React sem reescrever os dados.
- Orquestração multi-agente: LangGraph com estado tipado e interrupt_before para
  aprovação humana (HITL) antes de qualquer ação com custo real (pausar campanha,
  mudar verba, publicar). LlamaIndex para RAG sobre os dados da EchoTok e docs do
  TikTok Shop. 4 subagentes: Descoberta (produtos/nichos), Criativo (roteiros/ganchos),
  Mídia (campanhas/ADS com guardrails) e Compliance (regras do TikTok Shop).
- Persistência: JSON local na fase 1; SQLite/Postgres na fase 2.

ENTREGA
- Fase 1: app em HTML único funcionando offline, dados simulados honestos, teste
  funcional automatizado (rotas, tabs, pausa/retomar, diálogo, checklist, chat,
  calculadora, chave, reset CSV, console limpo) e lint/inspeção visual zerados.
- Fase 2: conectar a Data API no subagente de Descoberta e o LLM real no Agente.
```

---

## 4. Diferenças aplicadas em relação ao prompt original (resumo)

1. **Uma fonte só** (EchoTok), com decisão de custo registrada e calculadora.
2. **Honestidade de dados** como requisito de produto, não como nota de rodapé.
3. **Aprovação em vez de bypass**: o Plano 3K é uma trilha com requisitos objetivos.
4. **Guardrail de Ads executável**: regra dos 3 dias abaixo do alvo implementada (pausa pelo app e lista "Proteções acionadas").
5. **Arquitetura nomeada**: LangGraph + LlamaIndex + 4 subagentes com HITL.
6. **CSV como plano B**: se a API não for contratada ainda, o CSV importa o dia a dia exportado da interface web.
7. **Acessibilidade e responsividade** como critérios de aceite (inspect por rota).

---

## 5. Arquitetura multi-agente recomendada (fase 2)

```text
                    +-------------------+
  EchoTok Data API  |  Orquestrador     |  Human-in-the-loop
  (Descoberta) ---->+  (LangGraph)      +<---- interrupt_before:
  TikTok Seller     |  estado tipado    |      pausar campanha,
  Center CSV ------>+                   |      mudar verba, publicar
                    +---+-----+-----+---+
                        |     |     |     |
              +---------+     |     |     +---------+
              v               v     v               v
        Descoberta       Criativo   Mídia        Compliance
        (produtos,       (roteiros, (campanhas,  (regras TikTok
        nichos, score)   ganchos)   guardrails)  Shop, anúncios)
              |               |         |             |
              +------> LlamaIndex (RAG: dados da sessão + docs) <-----+
```

- **Descoberta**: puxa rankings, calcula score de oportunidade (crescimento × demanda × concorrência × confiança), propõe 2 a 3 produtos por semana.
- **Criativo**: gera roteiro de 15s por produto com ganchos testados no nicho; nunca inventa dado (usa apenas o contexto injetado).
- **Mídia**: cria/ajusta campanhas, aplica a regra dos 3 dias, propõe pausas e ref presentations de verba; execução sempre com aprovação humana.
- **Compliance**: revisa criativo e copy contra as regras de anúncio do TikTok Shop antes de publicar.

## 6. Viabilidade: custos, roadmap e monetização

### 6.1 Custos mensais estimados (BR, 26/10/2026)

| Item | Fase 1 (validação) | Fase 2 (automatizado) |
|---|---|---|
| EchoTok web Pro | US$ 19,10 (≈ R$ 110) | US$ 19,10 |
| EchoTok Data API | 0 (simulado/CSV) | ~R$ 45 (300 chamadas/dia × R$ 5/mil) |
| LLM do agente | 0 (regras) | R$ 30 a R$ 90 (mini models, 1 usuário) |
| Ads (verba de teste) | R$ 0 (orgânico) | R$ 300 a R$ 600 |
| **Total** | **≈ R$ 110** | **≈ R$ 500 a R$ 850** |

### 6.2 Roadmap MVP (4 semanas)

| Semana | Entrega | Critério de saída |
|---|---|---|
| 1 | Plano 3K rodando no app: conta corporativa, Seller Center, bio nova, 5 vídeos | Conta de afiliado enviada para aprovação |
| 2 | EchoTok web Pro: escolher 2 produtos por score; 1 orgânico/dia com roteiro do agente | 14 vídeos publicados; primeiro produto com CTR estável |
| 3 | Importar CSV semanal; guardrails de Ads no app; verba de teste R$ 20/dia | Primeira venda rastreada ou decisões de pausa documentadas |
| 4 | Data API trial (100 chamadas grátis): automatizar coleta; LLM real no agente | Coleta automática semanal rodando; custo/mês confirmado |

### 6.3 Monetização (opcional, depois de validar para si)

1. **Conteúdo documentando o processo** (cresce o perfil que o projeto exige de qualquer forma).
2. **Template/plano vendável**: o Plano 3K virando produto digital para outros afiliados iniciantes.
3. **SaaS white-label** do hub (R$ 49/mês por afiliado) se a Data API escalonar com preço negociado.
4. **Serviço de gestão de Ads** para afiliados sem tempo, usando os mesmos guardrails.

## 7. 15 ideias de viabilidade e melhoria

1. **Score de oportunidade transparente**: mostrar a fórmula (crescimento × demanda × concorrência × confiança) e permitir pesá-la; evita "caixa-preta".
2. **Alerta de saturação do nicho**: aviso quando o subnicho cresce mais em criadores do que em demanda (disputa acirrada).
3. **Calendário de sazonalidade BR**: Black Friday, Natal, Dia das Mães/Consciência Negra pré-carregados com janela de preparação (o app já projeta 30 dias).
4. **Biblioteca de ganchos por temperatura**: ganchos validados só aparecem para produtos acima de 70°C; abaixo disso, sugere aguardar.
5. **Guardrail de ACOS para orgânico**: meta de comissão por 1.000 views; se cai 3 dias, o agente troca o gancho em vez da verba.
6. **Regra de margem antes de Ads**: só libera verba se margem ≥ 30% e comissão média > 3× o CPA estimado (o agente já fala isso).
7. **HITL obrigatório para verba**: no LangGraph, `interrupt_before` nos nós de mudança de verba; nada roda sem clique humano.
8. **Cache de API com TTL de 24h**: rankings mudam devagar; cache corta 80% das chamadas e o custo fica perto do piso.
9. **CSV como contrato**: manter o modelo de CSV estável; qualquer fonte (EchoTok, manual, outra API) entra pelo mesmo formato.
10. **Log de decisões do agente**: cada pausa/reforço proposto fica registrado com os números da semana; auditoria barata e provas para o usuário.
11. **Modo "dupla-check" de compliance**: 4ª regra sempre no playbook (regras de anúncio mudam; revisar no docs oficial antes de publicar).
12. **Teste honesto de chave**: o botão nunca simula sucesso; avisa que não fez chamada real até a API estar contratada (já implementado).
13. **Exportação de prova**: um botão que gera o resumo da semana (GMV, ROAS, decisões) em texto para colar no diário do projeto.
14. **Kits por subnicho**: agrupar produto + 3 ganchos + 1 roteiro + horários sugeridos como "kit" de 1 dia de postagem.
15. **Circuito semanal de 30 min**: segunda-feira = importar CSV, escolher 2 produtos, agendar 7 roteiros; o resto é execução.

## 8. Prompts para Google Stitch / AI Studio v3 (design)

### 8.1 Stitch (geração de telas)

```text
Dark "data-terminal" dashboard for a single-user TikTok Shop affiliate hub (Brazil).
Background #0A0E14, surface #11161F, text #E7ECF3, accents ONLY #25F4EE (cyan, live/positive)
and #FE2C55 (red, negative/primary action). Numbers and charts in JetBrains Mono,
UI text in Public Sans. 1px borders #1E2633, no shadows except dialog/toast overlays.
Signature element: a sales-temperature meter (0 to 100 degrees Celsius, color steps gray to
yellow to red, 6px track). 9 screens, hash-routed, 56px icon rail on desktop, bottom phone
bar + sheet on mobile: Overview (KPIs, top-10 by temperature, seasonality line with dashed
forecast, 14-day velocity bars, campaign queue), Products table, Product detail (3 tabs:
Performance / Quality and trust / Selling angles), Niches (opportunity score), Campaigns
(week KPIs, guardrail panel, full table), Ads (dropdown of 7 ad platforms with playbook),
Plan 3K (8-step approval checklist with progress bar, pareto list, 30-day track), Agent chat
(rules-based, quick prompts), Data (API key, plan table, API cost calculator, CSV import).
Portuguese (Brazil) labels. Honest data badges: "fonte: feed simulado" visible on every
screen until real API is connected.
```

### 8.2 AI Studio v3 (protótipo interativo)

```text
Build a 9-screen dark dashboard prototype (React) called "EchoTok Hub" in Brazilian
Portuguese for a TikTok Shop affiliate. Use the design tokens: bg #0A0E14, surface #11161F,
border #1E2633, text #E7ECF3, cyan #25F4EE, red #FE2C55, fonts JetBrains Mono (numbers)
and Public Sans (text). Hash routing with a left icon rail (desktop) and bottom bar plus
"Mais" sheet (mobile). All totals must be computed from row data (no hardcoded totals).
Every screen shows the data source badge "fonte: feed simulado". Include: sales-temperature
meter (0-100°C with color steps), 14-point line charts with dashed projection, ring gauge
for satisfaction, guardrail panel listing paid campaigns below ROAS target (2.0x) that
hides a campaign once it is paused, agent chat that answers only from session data with
quick prompts, API cost calculator (calls per day x price per thousand), and an honest
API key test that never fakes success. Simulated dataset: 10 products across 5 categories,
7 campaigns, 8 niches with 5 subniches each. Accessibility: AA contrast, visible focus,
aria-labels on icon buttons, tables with data-label stacking under 640px.
```

---

## 9. O que trocar pelos dados reais (checklist)

- [ ] Exportar o dia a dia da EchoTok web (plano Pro) e preencher o modelo de CSV na aba Dados.
- [ ] Contratar (ou não) a Data API; se sim, registrar o preço por mil negociado na calculadora.
- [ ] Substituir os 10 produtos simulados pelos reais candidatos ao nicho (fase 1 do Plano 3K).
- [ ] Confirmar preços dos planos na página oficial no dia da assinatura.
- [ ] Rodar o trial de 100 chamadas grátis antes de decidir pelo contrato anual.
- [ ] Ler as regras de anúncio do TikTok Shop na semana em que ativar Ads.
