"""SQLite store: campanhas, decisões, sessões. Sem segredos aqui."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import (
    CampaignIn,
    CampaignOut,
    DecisionIn,
    DecisionOut,
    SessionSyncRequest,
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _calc(c: CampaignIn | dict[str, Any]) -> CampaignOut:
    data = c if isinstance(c, dict) else c.model_dump()
    gasto = float(data.get("gasto7") or 0)
    receita = float(data.get("receita7") or 0)
    roas = round(receita / gasto, 2) if gasto > 0 else None
    acos = round(gasto / receita, 4) if receita > 0 else None
    return CampaignOut(**{**data, "roas": roas, "acos": acos})


class Store:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init(self) -> None:
        with self._conn() as c:
            c.executescript(
                """
                CREATE TABLE IF NOT EXISTS campaigns (
                    id TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    campaign_id TEXT,
                    action TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    metrics TEXT NOT NULL,
                    outcome_roas_3d REAL,
                    outcome_roas_7d REAL,
                    approved INTEGER,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS api_usage (
                    provider TEXT NOT NULL,
                    day TEXT NOT NULL,
                    calls INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (provider, day)
                );
                CREATE TABLE IF NOT EXISTS apify_products (
                    permalink TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    termo TEXT,
                    macro TEXT,
                    seed TEXT,
                    actor TEXT,
                    run_id TEXT,
                    dataset_id TEXT,
                    price REAL,
                    original_price REAL,
                    discount_pct REAL,
                    rating REAL,
                    seller TEXT,
                    official_store INTEGER,
                    sold_quantity INTEGER,
                    scraped_at TEXT,
                    collected_at TEXT NOT NULL
                );
                """
            )

    def upsert_campaigns(self, campaigns: list[CampaignIn]) -> list[CampaignOut]:
        out: list[CampaignOut] = []
        with self._conn() as c:
            for camp in campaigns:
                co = _calc(camp)
                c.execute(
                    "INSERT INTO campaigns(id,data,updated_at) VALUES(?,?,?) "
                    "ON CONFLICT(id) DO UPDATE SET data=excluded.data, updated_at=excluded.updated_at",
                    (camp.id, json.dumps(co.model_dump(), ensure_ascii=False), _now()),
                )
                out.append(co)
        return out

    def list_campaigns(self) -> list[CampaignOut]:
        with self._conn() as c:
            rows = c.execute("SELECT data FROM campaigns ORDER BY id").fetchall()
        return [CampaignOut(**json.loads(r["data"])) for r in rows]

    def upsert_apify_products(self, products: list[dict[str, Any]]) -> int:
        """Persiste o catálogo normalizado do piloto Apify (R8: dado bruto
        continua fora do RAG; aqui vai só o catálogo normalizado com proveniência)."""
        n = 0
        now = _now()
        with self._conn() as c:
            for p in products:
                permalink = str(p.get("permalink") or "").strip()
                if not permalink:
                    continue
                src = p.get("source") if isinstance(p.get("source"), dict) else {}
                price = p.get("price")
                orig = p.get("originalPrice")
                disc = p.get("discountPercent")
                rating = p.get("rating")
                sold = p.get("soldQuantity")
                c.execute(
                    "INSERT INTO apify_products(permalink,name,termo,macro,seed,actor,run_id,"
                    "dataset_id,price,original_price,discount_pct,rating,seller,official_store,"
                    "sold_quantity,scraped_at,collected_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                    "ON CONFLICT(permalink) DO UPDATE SET name=excluded.name, termo=excluded.termo, "
                    "macro=excluded.macro, seed=excluded.seed, actor=excluded.actor, run_id=excluded.run_id, "
                    "dataset_id=excluded.dataset_id, price=excluded.price, "
                    "original_price=excluded.original_price, discount_pct=excluded.discount_pct, "
                    "rating=excluded.rating, seller=excluded.seller, "
                    "official_store=excluded.official_store, sold_quantity=excluded.sold_quantity, "
                    "scraped_at=excluded.scraped_at, collected_at=excluded.collected_at",
                    (
                        permalink,
                        str(p.get("name") or ""),
                        str(p.get("category") or "") or None,
                        str(p.get("macro") or "") or None,
                        str(p.get("seed") or "") or None,
                        str(src.get("actor") or "") or None,
                        str(src.get("runId") or "") or None,
                        str(src.get("datasetId") or "") or None,
                        float(price) if isinstance(price, (int, float)) else None,
                        float(orig) if isinstance(orig, (int, float)) else None,
                        float(disc) if isinstance(disc, (int, float)) else None,
                        float(rating) if isinstance(rating, (int, float)) else None,
                        str(p.get("seller") or "") or None,
                        1 if p.get("officialStore") else 0,
                        int(sold) if isinstance(sold, (int, float)) else None,
                        str(src.get("scrapedAt") or "") or None,
                        now,
                    ),
                )
                n += 1
        return n

    def count_apify_products(self) -> dict[str, Any]:
        with self._conn() as c:
            total = c.execute("SELECT COUNT(*) AS t FROM apify_products").fetchone()["t"]
            por_termo = c.execute(
                "SELECT termo, COUNT(*) AS n FROM apify_products GROUP BY termo ORDER BY n DESC"
            ).fetchall()
            por_macro = c.execute(
                "SELECT macro, COUNT(*) AS n FROM apify_products GROUP BY macro ORDER BY n DESC"
            ).fetchall()
            atualizado = c.execute("SELECT MAX(collected_at) AS m FROM apify_products").fetchone()["m"]
        return {
            "total": total,
            "porTermo": [{"termo": r["termo"], "count": r["n"]} for r in por_termo],
            "porMacro": [{"macro": r["macro"], "count": r["n"]} for r in por_macro],
            "atualizadoEm": atualizado,
        }

    def list_apify_products(self, limit: int = 500) -> list[dict[str, Any]]:
        """Lista os produtos do Mercado Livre persistidos na base local."""
        with self._conn() as c:
            rows = c.execute(
                "SELECT permalink, name, termo, macro, seed, actor, run_id, dataset_id, "
                "price, original_price, discount_pct, rating, seller, official_store, "
                "sold_quantity, scraped_at, collected_at FROM apify_products "
                "ORDER BY collected_at DESC, price DESC LIMIT ?",
                (limit,),
            ).fetchall()
        out = []
        for r in rows:
            permalink_str = r["permalink"] or ""
            channel = "mercadolivre"
            if "amazon" in permalink_str.lower() or (r["seed"] or "").lower() == "amazon" or (r["actor"] or "").lower() == "aisa_amazon":
                channel = "amazon"
            elif "tiktok" in permalink_str.lower() or (r["seed"] or "").lower() == "tiktok" or (r["actor"] or "").lower() == "aisa_tikhub":
                channel = "tiktok"

            out.append({
                "id": abs(hash(permalink_str)) % 10**9,
                "name": r["name"],
                "price": r["price"],
                "originalPrice": r["original_price"],
                "discountPercent": r["discount_pct"],
                "rating": r["rating"],
                "seller": r["seller"],
                "officialStore": bool(r["official_store"]),
                "soldQuantity": r["sold_quantity"],
                "category": r["macro"] or r["termo"] or ("Amazon" if channel == "amazon" else "Mercado Livre"),
                "termo": r["termo"] or ("Amazon" if channel == "amazon" else "Mercado Livre"),
                "currency": "BRL",
                "permalink": permalink_str,
                "channel": channel,
                "source": {
                    "system": channel,
                    "actor": r["actor"],
                    "runId": r["run_id"],
                    "scrapedAt": r["scraped_at"],
                },
            })
        return out


    def save_session(self, payload: dict[str, Any]) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT INTO sessions(payload,created_at) VALUES(?,?)",
                (json.dumps(payload, ensure_ascii=False), _now()),
            )

    def load_last_session(self) -> SessionSyncRequest | None:
        """Última sessão salva (usada quando /chat não recebe session)."""
        with self._conn() as c:
            row = c.execute(
                "SELECT payload FROM sessions ORDER BY id DESC LIMIT 1"
            ).fetchone()
        if not row:
            return None
        try:
            return SessionSyncRequest(**json.loads(row["payload"]))
        except Exception:
            return None

    def audit(self, event: str, actor: str = "local", detail: Any = None) -> None:
        """Registra ação operacional sem segredos nem conteúdo bruto."""
        payload = detail if isinstance(detail, str) else json.dumps(detail or {}, ensure_ascii=False)
        with self._conn() as c:
            c.execute(
                "INSERT INTO audit_log(event,actor,detail,created_at) VALUES(?,?,?,?)",
                (event, actor, payload, _now()),
            )

    def list_audit(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT id,event,actor,detail,created_at FROM audit_log ORDER BY id DESC LIMIT ?",
                (max(1, min(limit, 500)),),
            ).fetchall()
        out = []
        for row in rows:
            try:
                detail = json.loads(row["detail"])
            except Exception:
                detail = row["detail"]
            out.append(
                {
                    "id": row["id"],
                    "event": row["event"],
                    "actor": row["actor"],
                    "detail": detail,
                    "createdAt": row["created_at"],
                }
            )
        return out

    def api_usage(self, provider: str, day: str) -> int:
        with self._conn() as c:
            row = c.execute(
                "SELECT calls FROM api_usage WHERE provider=? AND day=?",
                (provider, day),
            ).fetchone()
        return int(row["calls"]) if row else 0

    def consume_api_quota(self, provider: str, day: str, limit: int) -> tuple[bool, int]:
        """Incrementa o contador diário se ainda houver cota. Retorna (ok, uso)."""
        with self._conn() as c:
            row = c.execute(
                "SELECT calls FROM api_usage WHERE provider=? AND day=?",
                (provider, day),
            ).fetchone()
            current = int(row["calls"]) if row else 0
            if current >= limit:
                return False, current
            c.execute(
                "INSERT INTO api_usage(provider,day,calls) VALUES(?,?,1) "
                "ON CONFLICT(provider,day) DO UPDATE SET calls=calls+1",
                (provider, day),
            )
            return True, current + 1

    def record_decision(self, d: DecisionIn) -> DecisionOut:
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO decisions(campaign_id,action,reason,metrics,outcome_roas_3d,outcome_roas_7d,approved,created_at) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (
                    d.campaign_id,
                    d.action.value,
                    d.reason,
                    json.dumps(d.metrics, ensure_ascii=False),
                    d.outcome_roas_3d,
                    d.outcome_roas_7d,
                    None if d.approved is None else int(d.approved),
                    _now(),
                ),
            )
            did = cur.lastrowid
            row = c.execute("SELECT * FROM decisions WHERE id=?", (did,)).fetchone()
        return DecisionOut(
            id=row["id"],
            campaign_id=row["campaign_id"],
            action=row["action"],
            reason=row["reason"],
            metrics=json.loads(row["metrics"]),
            outcome_roas_3d=row["outcome_roas_3d"],
            outcome_roas_7d=row["outcome_roas_7d"],
            approved=None if row["approved"] is None else bool(row["approved"]),
            created_at=row["created_at"],
        )

    def list_decisions(self, limit: int = 50) -> list[DecisionOut]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM decisions ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        out = []
        for r in rows:
            out.append(
                DecisionOut(
                    id=r["id"],
                    campaign_id=r["campaign_id"],
                    action=r["action"],
                    reason=r["reason"],
                    metrics=json.loads(r["metrics"]),
                    outcome_roas_3d=r["outcome_roas_3d"],
                    outcome_roas_7d=r["outcome_roas_7d"],
                    approved=None if r["approved"] is None else bool(r["approved"]),
                    created_at=r["created_at"],
                )
            )
        return out
