"""Motor de cálculo de margem e viabilidade de Sourcing (Nacional vs Importação).

Calcula os custos desembarcados (Landed Cost), tributação de importação (II + ICMS),
taxas de marketplace e entrega veredito automatizado para o lojista:
"Compensa importar ou comprar de fornecedor nacional?"
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# Cotação base de referência (CNY e USD para BRL)
TAXA_CNY_BRL = 0.82
TAXA_USD_BRL = 5.85

# Taxas padrão das plataformas no Brasil
PLATFORM_FEES = {
    "tiktok": 0.05,       # TikTok Shop BR taxa padrão ~5%
    "mercadolivre": 0.16, # Mercado Livre clássico/premium médio ~16%
    "amazon": 0.15,       # Amazon comissão média ~15%
    "shopee": 0.14,       # Shopee padrão ~14%
}


@dataclass
class SourcingAnalysis:
    selling_price: float
    channel: str
    platform_fee_pct: float
    platform_fee_val: float

    # Fornecedor Nacional
    national_unit_cost: float
    national_shipping: float
    national_tax_simples: float
    national_total_cost: float
    national_net_profit: float
    national_net_margin_pct: float
    national_roi_pct: float

    # Importação Direta (China / 1688 / Fábrica)
    import_fob_cny: float
    import_fob_brl: float
    import_intl_shipping: float
    import_tax_federal: float
    import_tax_icms: float
    import_customs_fee: float
    import_landed_cost: float
    import_net_profit: float
    import_net_margin_pct: float
    import_roi_pct: float
    moq: int
    min_capital_required: float

    # Veredito & Análise
    verdict: str  # "IMPORT", "NATIONAL", "EQUIVALENT"
    verdict_badge: str
    profit_diff_unit: float
    margin_diff_pct: float
    break_even_units: int
    recommendation_text: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "selling_price": round(self.selling_price, 2),
            "channel": self.channel,
            "platform_fee": {
                "rate_pct": round(self.platform_fee_pct * 100, 1),
                "value": round(self.platform_fee_val, 2),
            },
            "national": {
                "unit_cost": round(self.national_unit_cost, 2),
                "shipping": round(self.national_shipping, 2),
                "tax_simples": round(self.national_tax_simples, 2),
                "total_cost": round(self.national_total_cost, 2),
                "net_profit": round(self.national_net_profit, 2),
                "margin_pct": round(self.national_net_margin_pct, 1),
                "roi_pct": round(self.national_roi_pct, 1),
                "lead_time_days": "2 a 5 dias",
            },
            "import": {
                "fob_cny": round(self.import_fob_cny, 2),
                "fob_brl": round(self.import_fob_brl, 2),
                "intl_shipping": round(self.import_intl_shipping, 2),
                "tax_federal_ii": round(self.import_tax_federal, 2),
                "tax_icms": round(self.import_tax_icms, 2),
                "customs_fees": round(self.import_customs_fee, 2),
                "landed_cost": round(self.import_landed_cost, 2),
                "net_profit": round(self.import_net_profit, 2),
                "margin_pct": round(self.import_net_margin_pct, 1),
                "roi_pct": round(self.import_roi_pct, 1),
                "moq": self.moq,
                "min_capital_required": round(self.min_capital_required, 2),
                "lead_time_days": "18 a 30 dias",
            },
            "verdict": {
                "choice": self.verdict,
                "badge": self.verdict_badge,
                "profit_diff_unit": round(self.profit_diff_unit, 2),
                "margin_diff_pct": round(self.margin_diff_pct, 1),
                "break_even_units": self.break_even_units,
                "recommendation": self.recommendation_text,
            },
        }


def calculate_sourcing(
    selling_price: float,
    channel: str = "tiktok",
    national_cost: float | None = None,
    import_cost_cny: float | None = None,
    moq: int = 50,
    weight_kg: float = 0.25,
    simples_tax_rate: float = 0.06,  # 6% Simples Nacional médio
) -> SourcingAnalysis:
    """Calcula a margem comparativa entre Fornecedor Nacional e Importação Direta."""
    price = max(1.0, float(selling_price))
    fee_rate = PLATFORM_FEES.get(channel.lower(), 0.12)
    platform_fee_val = price * fee_rate

    # Estimativas padrão se não informadas:
    # Custo nacional médio de atacado costuma ser ~45% do preço final de venda
    nat_cost = float(national_cost) if national_cost is not None and national_cost > 0 else round(price * 0.45, 2)
    nat_shipping = 12.00  # frete médio de entrega / despacho local
    nat_tax = round(price * simples_tax_rate, 2)
    nat_total = nat_cost + nat_shipping + nat_tax + platform_fee_val
    nat_profit = round(price - nat_total, 2)
    nat_margin = round((nat_profit / price) * 100, 1)
    nat_roi = round((nat_profit / nat_cost) * 100, 1) if nat_cost > 0 else 0.0

    # Estimativa de custo de fábrica na China (1688 / Yiwu)
    # Geralmente ~20% a 25% do preço de venda no Brasil em CNY
    if import_cost_cny is not None and import_cost_cny > 0:
        fob_cny = float(import_cost_cny)
    else:
        # Estima custo em CNY (~22% do preço de venda convertido para CNY)
        fob_cny = round((price * 0.22) / TAXA_CNY_BRL, 2)

    fob_brl = round(fob_cny * TAXA_CNY_BRL, 2)

    # Frete internacional proporcional por peso (~US$ 12/kg aéreo ou rateio consolidado)
    intl_shipping = round(max(5.0, weight_kg * 12.0 * (TAXA_USD_BRL / 2)), 2)

    # Base de cálculo aduaneira (FOB + Frete Internacional)
    customs_base = fob_brl + intl_shipping

    # Tributação de Importação Empresarial / Remessa Conforme simplificada:
    # II (Imposto de Importação) ~60% (ou alíquota efetiva média sobre excedente)
    tax_ii = round(customs_base * 0.60, 2)

    # ICMS ~17% por dentro: ICMS = (Base + II) / (1 - 0.17) * 0.17
    tax_icms = round(((customs_base + tax_ii) / (1 - 0.17)) * 0.17, 2)

    # Taxa postal / desembaraço aduaneiro unitário (rateado no lote MOQ)
    safe_moq = max(1, int(moq))
    customs_unit_fee = round(250.0 / safe_moq, 2) if safe_moq > 0 else 15.0

    # Custo Desembarcado total no Brasil (Landed Cost)
    landed_cost = round(fob_brl + intl_shipping + tax_ii + tax_icms + customs_unit_fee, 2)

    # Custos totais na venda do produto importado
    import_total = landed_cost + nat_shipping + nat_tax + platform_fee_val
    import_profit = round(price - import_total, 2)
    import_margin = round((import_profit / price) * 100, 1)
    import_roi = round((import_profit / landed_cost) * 100, 1) if landed_cost > 0 else 0.0
    min_capital = round(landed_cost * safe_moq, 2)

    # Diferença de Lucro e Veredito
    profit_diff = round(import_profit - nat_profit, 2)
    margin_diff = round(import_margin - nat_margin, 1)

    # Ponto de equilíbrio (quantas unidades vendidas para pagar o custo inicial do lote)
    break_even = int(min_capital / max(1.0, import_profit)) if import_profit > 0 else safe_moq

    if profit_diff > 12.0 and import_margin > nat_margin + 10.0 and import_profit > 0:
        verdict = "IMPORT"
        verdict_badge = "🚀 COMPENSA IMPORTAR"
        rec = (
            f"Importar gera R$ {profit_diff:.2f} a mais de lucro líquido por unidade "
            f"(Margem de {import_margin}% vs {nat_margin}% no nacional). "
            f"Com lote mínimo de {safe_moq} peças (investimento de R$ {min_capital:,.2f}), "
            f"o ponto de equilíbrio é de {break_even} vendas."
        )
    elif import_profit <= 0 or nat_profit > import_profit:
        verdict = "NATIONAL"
        verdict_badge = "📦 PREFIRA FORNECEDOR NACIONAL"
        rec = (
            f"Não compensa importar: o custo desembarcado com impostos (II+ICMS = R$ {tax_ii + tax_icms:.2f}) "
            f"e frete internacional corrói a vantagem. O fornecedor nacional entrega margem similar ou superior "
            f"({nat_margin}% vs {import_margin}%) com giro imediato e sem risco cambial."
        )
    else:
        verdict = "HYBRID"
        verdict_badge = "⚖️ VIABILIDADE EQUIVALENTE"
        rec = (
            f"Margens similares (Nacional: {nat_margin}% | Importado: {import_margin}%). "
            f"Recomendação: Inicie validando a oferta com fornecedor nacional (sem amarrar capital); "
            f"quando a demanda superar 100 un/mês, importe para capturar os R$ {profit_diff:.2f}/un adicionais."
        )

    return SourcingAnalysis(
        selling_price=price,
        channel=channel,
        platform_fee_pct=fee_rate,
        platform_fee_val=platform_fee_val,
        national_unit_cost=nat_cost,
        national_shipping=nat_shipping,
        national_tax_simples=nat_tax,
        national_total_cost=nat_total,
        national_net_profit=nat_profit,
        national_net_margin_pct=nat_margin,
        national_roi_pct=nat_roi,
        import_fob_cny=fob_cny,
        import_fob_brl=fob_brl,
        import_intl_shipping=intl_shipping,
        import_tax_federal=tax_ii,
        import_tax_icms=tax_icms,
        import_customs_fee=customs_unit_fee,
        import_landed_cost=landed_cost,
        import_net_profit=import_profit,
        import_net_margin_pct=import_margin,
        import_roi_pct=import_roi,
        moq=safe_moq,
        min_capital_required=min_capital,
        verdict=verdict,
        verdict_badge=verdict_badge,
        profit_diff_unit=profit_diff,
        margin_diff_pct=margin_diff,
        break_even_units=break_even,
        recommendation_text=rec,
    )
