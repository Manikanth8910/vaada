from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any
import uuid

from sqlalchemy import Date, DateTime, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_id(prefix: str = "") -> str:
    raw = uuid.uuid4().hex[:12]
    return f"{prefix}_{raw}" if prefix else raw


class Shop(Base):
    __tablename__ = "shops"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    owner_name: Mapped[str] = mapped_column(String(120), nullable=False)
    city: Mapped[str] = mapped_column(String(120), default="Guntur")
    hindsight_bank_id: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    customers: Mapped[list["Customer"]] = relationship(back_populates="shop", cascade="all, delete-orphan")
    staff: Mapped[list["Staff"]] = relationship(back_populates="shop", cascade="all, delete-orphan")
    orders: Mapped[list["Order"]] = relationship(back_populates="shop", cascade="all, delete-orphan")
    rules: Mapped[list["Rule"]] = relationship(back_populates="shop", cascade="all, delete-orphan")


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("cust"))
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone_fake: Mapped[str] = mapped_column(String(40), nullable=False)
    notes_summary: Mapped[str] = mapped_column(Text, default="")
    preferences_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    shop: Mapped["Shop"] = relationship(back_populates="customers")
    orders: Mapped[list["Order"]] = relationship(back_populates="customer", cascade="all, delete-orphan")


class Staff(Base):
    __tablename__ = "staff"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("staff"))
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    skills: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    shop: Mapped["Shop"] = relationship(back_populates="staff")
    orders: Mapped[list["Order"]] = relationship(back_populates="assigned_staff")


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        Index("ix_orders_comparable", "shop_id", "item_type", "embellishment"),
        Index("ix_orders_shop_status", "shop_id", "status"),
        UniqueConstraint("shop_id", "idempotency_key", name="uq_orders_shop_idempotency"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("ord"))
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"), index=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), index=True)
    item_type: Mapped[str] = mapped_column(String(80), nullable=False)
    fabric: Mapped[str] = mapped_column(String(80), default="cotton")
    embellishment: Mapped[str] = mapped_column(String(80), default="none")
    occasion: Mapped[str] = mapped_column(String(80), default="daily")
    modifications: Mapped[str] = mapped_column(Text, default="")
    measurements_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    price: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    promised_date: Mapped[date] = mapped_column(Date, nullable=False)
    ready_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    delivered_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="received")
    assigned_staff_id: Mapped[str | None] = mapped_column(ForeignKey("staff.id", ondelete="SET NULL"), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    public_token: Mapped[str] = mapped_column(String(64), unique=True, default=lambda: uuid.uuid4().hex[:16])

    shop: Mapped["Shop"] = relationship(back_populates="orders")
    customer: Mapped["Customer"] = relationship(back_populates="orders")
    assigned_staff: Mapped["Staff | None"] = relationship(back_populates="orders")
    events: Mapped[list["OrderEvent"]] = relationship(back_populates="order", cascade="all, delete-orphan")


class OrderEvent(Base):
    __tablename__ = "order_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("evt"))
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(64), nullable=False)  # promise, delay, return, complaint, note, delivered
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    order: Mapped["Order"] = relationship(back_populates="events")


class Rule(Base):
    __tablename__ = "rules"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("rule"))
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="proposed")  # proposed | approved | rejected
    source_memory_refs: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    shop: Mapped["Shop"] = relationship(back_populates="rules")


class Suggestion(Base):
    __tablename__ = "suggestions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("sug"))
    order_id: Mapped[str | None] = mapped_column(ForeignKey("orders.id", ondelete="SET NULL"), nullable=True, index=True)
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"), index=True)
    customer_name: Mapped[str] = mapped_column(String(160), default="")
    requested_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    suggested_date: Mapped[date] = mapped_column(Date, nullable=False)
    risk: Mapped[str] = mapped_column(String(32), nullable=False)  # low | medium | high
    confidence: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    owner_choice: Mapped[str] = mapped_column(String(64), default="pending")  # pending | accepted_safe | overrode | cancelled
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class SimRun(Base):
    __tablename__ = "sim_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("sim"))
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"), index=True)
    mode: Mapped[str] = mapped_column(String(16), nullable=False)  # on | off
    seed: Mapped[int] = mapped_column(Integer, nullable=False)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    timeline_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class MemoryRecord(Base):
    __tablename__ = "memory_records"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("mem"))
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"), index=True)
    bank_id: Mapped[str] = mapped_column(String(120), index=True)
    customer_id: Mapped[str | None] = mapped_column(ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True)
    order_id: Mapped[str | None] = mapped_column(ForeignKey("orders.id", ondelete="SET NULL"), nullable=True, index=True)
    hindsight_memory_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    hindsight_document_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(64), default="outcome")
    text: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    state: Mapped[str] = mapped_column(String(32), default="valid")  # valid | invalidated | deleted
    source: Mapped[str] = mapped_column(String(32), default="hindsight")  # hindsight | offline_queue
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("sup"))
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(80), default="fabric")
    city: Mapped[str] = mapped_column(String(80), default="Guntur")
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class ReturnIncident(Base):
    __tablename__ = "return_incidents"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("ret"))
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"), index=True)
    order_id: Mapped[str | None] = mapped_column(ForeignKey("orders.id", ondelete="SET NULL"), nullable=True)
    customer_id: Mapped[str | None] = mapped_column(ForeignKey("customers.id", ondelete="SET NULL"), nullable=True)
    supplier_id: Mapped[str | None] = mapped_column(ForeignKey("suppliers.id", ondelete="SET NULL"), nullable=True)
    item_type: Mapped[str] = mapped_column(String(80), nullable=False)
    fabric: Mapped[str] = mapped_column(String(80), default="cotton")
    reason_category: Mapped[str] = mapped_column(String(64), nullable=False)
    complaint_text: Mapped[str] = mapped_column(Text, nullable=False)
    preventive_action: Mapped[str] = mapped_column(Text, default="")
    rework_cost_inr: Mapped[int] = mapped_column(Integer, default=450)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class LocalEvent(Base):
    __tablename__ = "local_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("loc"))
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    demand_shift_pct: Mapped[int] = mapped_column(Integer, default=0)
    turnaround_delta_days: Mapped[int] = mapped_column(Integer, default=0)
    weather_or_traffic_note: Mapped[str] = mapped_column(Text, default="")
    outcome_observation: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("led"))
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"), index=True)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    entry_type: Mapped[str] = mapped_column(String(64), nullable=False)
    party_name: Mapped[str] = mapped_column(String(160), nullable=False)
    reference_code: Mapped[str] = mapped_column(String(80), default="")
    expected_amount_inr: Mapped[int] = mapped_column(Integer, default=0)
    actual_amount_inr: Mapped[int] = mapped_column(Integer, default=0)
    payment_mode: Mapped[str] = mapped_column(String(40), default="upi")
    quantity_invoiced: Mapped[int] = mapped_column(Integer, default=1)
    quantity_received: Mapped[int] = mapped_column(Integer, default=1)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class LossAlert(Base):
    __tablename__ = "loss_alerts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("lrt"))
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"), index=True)
    ledger_entry_id: Mapped[str | None] = mapped_column(ForeignKey("ledger_entries.id", ondelete="SET NULL"), nullable=True)
    alert_type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_loss_inr: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="open")  # open | resolved | false_alarm
    resolved_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
