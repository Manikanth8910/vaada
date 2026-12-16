from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
from typing import Any
import uuid

from hindsight_client import Hindsight
from hindsight_client_api.models.update_memory_request import UpdateMemoryRequest
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.entities import MemoryRecord, Rule

logger = logging.getLogger(__name__)


class VaadaMemoryGateway:
    """Single-module wrapper isolating all Hindsight retain/recall/reflect/inspect calls."""

    def __init__(self) -> None:
        self._ensured_banks: set[str] = set()

    def _build_client(self) -> Hindsight:
        settings = get_settings()
        return Hindsight(
            base_url=settings.hindsight_base_url,
            api_key=settings.hindsight_api_key or None,
            timeout=settings.hindsight_timeout_seconds,
            max_attempts=1,
        )

    async def check_health(self) -> dict[str, Any]:
        settings = get_settings()
        try:
            async with httpx.AsyncClient(timeout=min(2.5, settings.hindsight_timeout_seconds)) as http:
                resp = await http.get(f"{settings.hindsight_base_url.rstrip('/')}/health")
                if resp.status_code < 400:
                    return {"online": True, "url": settings.hindsight_base_url, "status_code": resp.status_code}
                return {"online": False, "url": settings.hindsight_base_url, "reason": f"HTTP {resp.status_code}"}
        except Exception as exc:
            return {"online": False, "url": settings.hindsight_base_url, "reason": str(exc)}

    async def ensure_bank(self, bank_id: str, shop_name: str) -> bool:
        if bank_id in self._ensured_banks:
            return True
        client = self._build_client()
        try:
            await asyncio.wait_for(
                client.acreate_bank(
                    bank_id=bank_id,
                    name=f"{shop_name} Memory Bank",
                    retain_mission=(
                        "Extract customer fitting preferences, delivery delays, vendor bottlenecks, "
                        "tailor performance notes, and owner-approved shop rules for a small boutique."
                    ),
                    reflect_mission=(
                        "Identify recurring promise delays, vendor bottlenecks, and customer fit patterns "
                        "that can become concise actionable shop rules."
                    ),
                ),
                timeout=get_settings().hindsight_timeout_seconds,
            )
            self._ensured_banks.add(bank_id)
            return True
        except Exception as exc:
            logger.warning("Hindsight ensure_bank failed for %s: %s", bank_id, exc)
            return False
        finally:
            await self._safe_close(client)

    async def retain(
        self,
        db: Session,
        shop_id: str,
        bank_id: str,
        shop_name: str,
        content: str,
        category: str = "experience",
        customer_id: str | None = None,
        order_id: str | None = None,
        metadata: dict[str, str] | None = None,
        tags: list[str] | None = None,
        existing_record: MemoryRecord | None = None,
    ) -> tuple[MemoryRecord, bool]:
        """Retain memory in Hindsight (with Postgres audit mirror & offline fallback)."""
        doc_id = (
            existing_record.hindsight_document_id
            if existing_record and existing_record.hindsight_document_id
            else f"vaada_{uuid.uuid4().hex[:14]}"
        )
        str_meta: dict[str, str] = {
            "shop_id": shop_id,
            "category": category,
            **({"customer_id": customer_id} if customer_id else {}),
            **({"order_id": order_id} if order_id else {}),
        }
        if metadata:
            for k, v in metadata.items():
                if v is not None:
                    str_meta[str(k)] = str(v)

        merged_tags = sorted({*(tags or []), f"category:{category}", *([f"customer:{customer_id}"] if customer_id else [])})

        hindsight_ok = False
        hindsight_mem_id: str | None = None
        client = self._build_client()
        try:
            if await self.ensure_bank(bank_id, shop_name):
                res = await asyncio.wait_for(
                    client.aretain(
                        bank_id=bank_id,
                        content=content,
                        timestamp=datetime.now(timezone.utc),
                        context=f"{shop_name} | {category}",
                        document_id=doc_id,
                        metadata=str_meta,
                        tags=merged_tags,
                    ),
                    timeout=get_settings().hindsight_timeout_seconds,
                )
                hindsight_ok = True
                op_id = getattr(res, "operation_id", None)
                if op_id:
                    hindsight_mem_id = str(op_id)
                # Try resolving actual memory unit id for this document_id when available
                try:
                    listed = await asyncio.wait_for(
                        client.alist_memories(bank_id=bank_id, document_id=doc_id, limit=5),
                        timeout=3.0,
                    )
                    if getattr(listed, "items", None):
                        hindsight_mem_id = str(listed.items[0].id)
                except Exception:
                    pass
        except Exception as exc:
            logger.warning("Hindsight retain unavailable, saving offline mirror: %s", exc)
        finally:
            await self._safe_close(client)

        if existing_record is not None:
            existing_record.text = content
            existing_record.hindsight_document_id = doc_id
            if hindsight_mem_id:
                existing_record.hindsight_memory_id = hindsight_mem_id
            existing_record.source = "hindsight" if hindsight_ok else "offline_queue"
            existing_record.metadata_json = {**(existing_record.metadata_json or {}), **str_meta}
            db.commit()
            db.refresh(existing_record)
            return existing_record, hindsight_ok

        rec = MemoryRecord(
            shop_id=shop_id,
            bank_id=bank_id,
            customer_id=customer_id,
            order_id=order_id,
            hindsight_memory_id=hindsight_mem_id,
            hindsight_document_id=doc_id,
            category=category,
            text=content,
            metadata_json=str_meta,
            state="valid",
            source="hindsight" if hindsight_ok else "offline_queue",
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        return rec, hindsight_ok

    async def recall(
        self,
        db: Session,
        shop_id: str,
        bank_id: str,
        query: str,
        customer_id: str | None = None,
        customer_name: str | None = None,
        item_type: str | None = None,
        limit: int = 6,
    ) -> tuple[list[dict[str, Any]], bool]:
        """Recall relevant memories from Hindsight, falling back to local DB keyword matching if offline."""
        client = self._build_client()
        try:
            res = await asyncio.wait_for(
                client.arecall(
                    bank_id=bank_id,
                    query=query,
                    budget="mid",
                    max_tokens=2048,
                ),
                timeout=get_settings().hindsight_timeout_seconds,
            )
            items = list(getattr(res, "results", None) or [])[:limit]
            formatted: list[dict[str, Any]] = []
            for item in items:
                meta = getattr(item, "metadata", None) or {}
                why = self._explain_recall_reason(
                    text=getattr(item, "text", ""),
                    meta=meta,
                    customer_name=customer_name,
                    item_type=item_type,
                )
                formatted.append(
                    {
                        "memory_id": str(getattr(item, "id", "")),
                        "text": getattr(item, "text", ""),
                        "why_recalled": why,
                        "category": str(meta.get("category") or getattr(item, "type", "experience") or "experience"),
                        "customer_id": meta.get("customer_id"),
                        "timestamp": str(getattr(item, "mentioned_at", "") or getattr(item, "occurred_start", "") or ""),
                        "source": "hindsight",
                    }
                )
            if formatted:
                return formatted, True
            # Hindsight answered cleanly with 0 results -> still check if un-synced local memories exist
            local_fallback = self._local_recall(db, shop_id, query, customer_id, customer_name, item_type, limit)
            return local_fallback, True
        except Exception as exc:
            logger.warning("Hindsight recall offline/error for %s: %s", bank_id, exc)
            return self._local_recall(db, shop_id, query, customer_id, customer_name, item_type, limit), False
        finally:
            await self._safe_close(client)

    async def reflect(
        self,
        db: Session,
        shop_id: str,
        bank_id: str,
        shop_name: str,
        query: str,
        response_schema: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], bool]:
        """Call Hindsight reflect on the shop's bank, returning structured synthesis or offline fallback."""
        client = self._build_client()
        try:
            await self.ensure_bank(bank_id, shop_name)
            res = await asyncio.wait_for(
                client.areflect(
                    bank_id=bank_id,
                    query=query,
                    budget="mid",
                    response_schema=response_schema,
                    include_facts=True,
                ),
                timeout=max(get_settings().hindsight_timeout_seconds, 15.0),
            )
            based_on = getattr(res, "based_on", None)
            mem_refs = []
            if based_on and getattr(based_on, "memories", None):
                mem_refs = [str(getattr(m, "id", "")) for m in based_on.memories if getattr(m, "id", None)]
            return {
                "text": getattr(res, "text", "") or "",
                "structured_output": getattr(res, "structured_output", None),
                "memory_refs": mem_refs,
            }, True
        except Exception as exc:
            logger.warning("Hindsight reflect offline/error for %s: %s", bank_id, exc)
            return {"text": "", "structured_output": None, "memory_refs": []}, False
        finally:
            await self._safe_close(client)

    async def edit_memory(self, db: Session, record: MemoryRecord, new_text: str, category: str | None = None) -> tuple[MemoryRecord, bool]:
        """Update a memory in Hindsight (if linked) and in Postgres."""
        client = self._build_client()
        hindsight_ok = False
        try:
            if record.hindsight_memory_id:
                await asyncio.wait_for(
                    client.memory.update_memory(
                        bank_id=record.bank_id,
                        memory_id=record.hindsight_memory_id,
                        update_memory_request=UpdateMemoryRequest(text=new_text),
                    ),
                    timeout=get_settings().hindsight_timeout_seconds,
                )
                hindsight_ok = True
        except Exception as exc:
            logger.warning("Hindsight update_memory fallback: %s", exc)
        finally:
            await self._safe_close(client)

        record.text = new_text
        if category:
            record.category = category
        record.source = "hindsight" if hindsight_ok else record.source
        db.commit()
        db.refresh(record)
        return record, hindsight_ok

    async def delete_memory(self, db: Session, record: MemoryRecord) -> bool:
        """Delete/invalidate memory in Hindsight and scrub DB references."""
        client = self._build_client()
        hindsight_ok = False
        try:
            if record.hindsight_document_id:
                await asyncio.wait_for(
                    client.documents.delete_document(
                        bank_id=record.bank_id,
                        document_id=record.hindsight_document_id,
                    ),
                    timeout=get_settings().hindsight_timeout_seconds,
                )
                hindsight_ok = True
            elif record.hindsight_memory_id:
                await asyncio.wait_for(
                    client.memory.update_memory(
                        bank_id=record.bank_id,
                        memory_id=record.hindsight_memory_id,
                        update_memory_request=UpdateMemoryRequest(
                            state="invalidated",
                            reason="Deleted by shop owner in Vaada Memory Inspector",
                        ),
                    ),
                    timeout=get_settings().hindsight_timeout_seconds,
                )
                hindsight_ok = True
        except Exception as exc:
            logger.warning("Hindsight delete/invalidate fallback: %s", exc)
        finally:
            await self._safe_close(client)

        # Remove references from rules (Section 17: deletion removes memory and DB references)
        target_ids = {record.id}
        if record.hindsight_memory_id:
            target_ids.add(record.hindsight_memory_id)
        rules = db.scalars(select(Rule).where(Rule.shop_id == record.shop_id)).all()
        for rule in rules:
            refs = rule.source_memory_refs or []
            filtered = [r for r in refs if r not in target_ids]
            if len(filtered) != len(refs):
                rule.source_memory_refs = filtered

        db.delete(record)
        db.commit()
        return hindsight_ok

    async def sync_pending_memories(self, db: Session, shop_id: str, bank_id: str, shop_name: str) -> int:
        """Push any offline-queued MemoryRecord rows to Hindsight when Hindsight comes online."""
        health = await self.check_health()
        if not health.get("online"):
            return 0
        pending = db.scalars(
            select(MemoryRecord)
            .where(MemoryRecord.shop_id == shop_id, MemoryRecord.source == "offline_queue", MemoryRecord.state == "valid")
            .limit(30)
        ).all()
        synced = 0
        for rec in pending:
            _, ok = await self.retain(
                db=db,
                shop_id=shop_id,
                bank_id=bank_id,
                shop_name=shop_name,
                content=rec.text,
                category=rec.category,
                customer_id=rec.customer_id,
                order_id=rec.order_id,
                metadata=rec.metadata_json,
                existing_record=rec,
            )
            if ok:
                synced += 1
        return synced

    @staticmethod
    def _explain_recall_reason(
        text: str,
        meta: dict[str, Any],
        customer_name: str | None,
        item_type: str | None,
    ) -> str:
        lower = text.lower()
        reasons: list[str] = []
        if customer_name and customer_name.split()[0].lower() in lower:
            reasons.append(f"matches customer {customer_name}")
        if item_type and item_type.lower() in lower:
            reasons.append(f"matches item '{item_type}'")
        cat = str(meta.get("category") or "")
        if cat == "preference":
            reasons.append("customer fit preference")
        elif cat == "return":
            reasons.append("past return/complaint")
        elif cat == "owner_decision":
            reasons.append("owner-approved shop rule")
        elif cat == "staff_note":
            reasons.append("workshop/vendor bottleneck")
        if not reasons:
            reasons.append("similar past boutique outcome")
        return "; ".join(reasons).capitalize()

    def _local_recall(
        self,
        db: Session,
        shop_id: str,
        query: str,
        customer_id: str | None,
        customer_name: str | None,
        item_type: str | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        records = db.scalars(
            select(MemoryRecord)
            .where(MemoryRecord.shop_id == shop_id, MemoryRecord.state == "valid")
            .order_by(MemoryRecord.created_at.desc())
        ).all()
        tokens = {t.strip(".,?!").lower() for t in query.split() if len(t.strip(".,?!")) >= 3}
        scored: list[tuple[float, MemoryRecord]] = []
        for rec in records:
            txt_l = rec.text.lower()
            score = 0.0
            if customer_id and rec.customer_id == customer_id:
                score += 6.0
            if customer_name and customer_name.split()[0].lower() in txt_l:
                score += 5.0
            if item_type and item_type.lower() in txt_l:
                score += 3.0
            if rec.category in ("preference", "return"):
                score += 1.5
            if rec.category == "owner_decision":
                score += 1.2
            score += sum(0.8 for tok in tokens if tok in txt_l)
            if score > 0:
                scored.append((score, rec))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        out: list[dict[str, Any]] = []
        for _, rec in scored[:limit]:
            out.append(
                {
                    "memory_id": rec.id,
                    "text": rec.text,
                    "why_recalled": self._explain_recall_reason(
                        rec.text, rec.metadata_json or {}, customer_name, item_type
                    ),
                    "category": rec.category,
                    "customer_id": rec.customer_id,
                    "timestamp": rec.created_at.isoformat(),
                    "source": rec.source,
                }
            )
        return out

    @staticmethod
    async def _safe_close(client: Hindsight) -> None:
        try:
            await client.aclose()
        except Exception:
            pass


memory_gateway = VaadaMemoryGateway()
