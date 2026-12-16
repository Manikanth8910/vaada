from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
import random
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import (
    Customer,
    LedgerEntry,
    LocalEvent,
    LossAlert,
    MemoryRecord,
    Order,
    OrderEvent,
    ReturnIncident,
    Rule,
    Shop,
    Staff,
    Supplier,
)


LAKSHMI_CUSTOMERS = [
    ("Meena Devi", "+91-90000-00101", "Prefers full sleeves with 1 inch extra at sleeve. Returned blouse once for tight sleeves.", {"sleeve": "full +1 inch ease", "fit": "relaxed armhole"}),
    ("Kavitha Rao", "+91-90000-00102", "Prefers boat neck, avoids deep back neck. Likes soft cotton lining on silk.", {"neckline": "boat neck", "lining": "soft cotton"}),
    ("Swapna Reddy", "+91-90000-00103", "Prefers ankle-length kurta, 44 inch length.", {"length": "44 inches", "slit": "side high"}),
    ("Priya Sharma", "+91-90000-00104", "Wedding buyer; likes zari borders and padded blouse.", {"padding": "yes", "border": "zari"}),
    ("Anitha Nair", "+91-90000-00105", "Always picks up on Saturdays. Prefers side zip on salwar.", {"zip": "side zip", "pickup_day": "Saturday"}),
    ("Latha Kumari", "+91-90000-00106", "Sensitive to stiff buckram; prefers soft canvas collar.", {"collar": "soft canvas"}),
    ("Divya Krishnan", "+91-90000-00107", "Likes matching tassels (latkan) on bridal blouses.", {"tassels": "matching latkan"}),
    ("Padmavathi G", "+91-90000-00108", "Prefers front hook opening on blouses.", {"opening": "front hook"}),
    ("Srilakshmi K", "+91-90000-00109", "Daily cotton wearer; standard 38 chest.", {"chest": "38", "fit": "regular"}),
    ("Bhavani Prasad", "+91-90000-00110", "Prefers maggam work borders with light piping.", {"piping": "gold thin"}),
    ("Harika V", "+91-90000-00111", "Orders school uniforms and daily cotton alterations.", {"uniform_ease": "extra 1 inch hem"}),
    ("Roja Rani", "+91-90000-00112", "Prefers princess-cut blouse with elbow sleeves.", {"cut": "princess", "sleeve": "elbow"}),
    ("Sunitha Devi", "+91-90000-00113", "Prefers loose churidar bottoms.", {"bottom": "loose churidar"}),
    ("Vijaya Lakshmi", "+91-90000-00114", "Likes contrast piping on silk kurtas.", {"piping": "contrast"}),
    ("Nirmala Rao", "+91-90000-00115", "Requests 2-inch inner seam allowance on every outfit.", {"seam_allowance": "2 inch"}),
    ("Jyothi M", "+91-90000-00116", "Prefers puff sleeves on festival blouses.", {"sleeve": "short puff"}),
    ("Kalyani S", "+91-90000-00117", "Prefers cotton malmal lining in georgette.", {"lining": "malmal"}),
    ("Archana P", "+91-90000-00118", "Orders heavy bridal lehengas; needs trial 2 days prior.", {"trial": "required"}),
    ("Deepika T", "+91-90000-00119", "Prefers keyhole back neck.", {"back_neck": "keyhole"}),
    ("Vasavi N", "+91-90000-00120", "Prefers three-quarter sleeves.", {"sleeve": "3/4"}),
    ("Sujatha B", "+91-90000-00121", "Prefers straight-cut pant with pockets.", {"pocket": "both sides"}),
    ("Rajeswari D", "+91-90000-00122", "Likes traditional round neck.", {"neck": "round"}),
    ("Madhavi L", "+91-90000-00123", "Prefers dori tie at back.", {"dori": "yes"}),
    ("Usha Kiran", "+91-90000-00124", "Brings fabric pre-washed.", {"prewash": "done"}),
    ("Sailaja R", "+91-90000-00125", "Standard fit, prefers evening pickup.", {"pickup": "after 6pm"}),
    ("Geetha V", "+91-90000-00126", "Prefers collar neck kurtas.", {"neck": "mandarin collar"}),
]

ANANYA_CUSTOMERS = [
    ("Keerthi Reddy", "+91-90000-00201", "Prefers minimal embroidery and crisp cotton kurtas.", {"fit": "slim"}),
    ("Shalini Verma", "+91-90000-00202", "Orders office wear salwar sets.", {"pocket": "right side"}),
    ("Pavani K", "+91-90000-00203", "Prefers elbow-length silk blouses.", {"sleeve": "elbow"}),
    ("Sindhu M", "+91-90000-00204", "Orders kids' uniform alterations.", {"hem": "double fold"}),
]


def _dt_on(d: date, hour: int = 11) -> datetime:
    return datetime.combine(d, time(hour, 0, tzinfo=timezone.utc))


def ensure_seed_data(db: Session, force: bool = False) -> dict[str, int]:
    """Seed fictional synthetic boutique shops, customers, orders, events, rules, and memory records."""
    existing_shop = db.scalar(select(Shop).where(Shop.id == "lakshmi_boutique"))
    if existing_shop and not force:
        extra = ensure_pillar_seed_data(db)
        return {"seeded": 0, **extra}

    if force:
        for shop in db.scalars(select(Shop)).all():
            db.delete(shop)
        db.flush()

    today = date.today()
    rng = random.Random(2026)

    lakshmi = Shop(
        id="lakshmi_boutique",
        name="Lakshmi Boutique",
        owner_name="Lakshmi",
        city="Guntur",
        hindsight_bank_id="shop_lakshmi_boutique",
    )
    ananya = Shop(
        id="ananya_tailors",
        name="Ananya Tailors",
        owner_name="Ananya",
        city="Vijayawada",
        hindsight_bank_id="shop_ananya_tailors",
    )
    db.add_all([lakshmi, ananya])
    db.flush()

    staff_ravi = Staff(id="staff_ravi", shop_id=lakshmi.id, name="Ravi", skills="Cotton kurtas, alterations; sometimes tight on blouse sleeves")
    staff_suresh = Staff(id="staff_suresh", shop_id=lakshmi.id, name="Suresh", skills="Heavy bridal blouses, maggam coordination, lehengas")
    staff_padma = Staff(id="staff_padma", shop_id=lakshmi.id, name="Padma", skills="Salwar sets, silk lining, finishing")
    staff_kiran = Staff(id="staff_kiran", shop_id=ananya.id, name="Kiran", skills="Office kurtas, salwar sets")
    staff_divya = Staff(id="staff_divya", shop_id=ananya.id, name="Divya", skills="Blouses, alterations")
    db.add_all([staff_ravi, staff_suresh, staff_padma, staff_kiran, staff_divya])
    db.flush()

    lakshmi_cust_objs: list[Customer] = []
    for idx, (name, phone, notes, prefs) in enumerate(LAKSHMI_CUSTOMERS):
        c = Customer(
            id=f"cust_lak_{idx + 1:02d}",
            shop_id=lakshmi.id,
            name=name,
            phone_fake=phone,
            notes_summary=notes,
            preferences_json=prefs,
        )
        lakshmi_cust_objs.append(c)
        db.add(c)

    ananya_cust_objs: list[Customer] = []
    for idx, (name, phone, notes, prefs) in enumerate(ANANYA_CUSTOMERS):
        c = Customer(
            id=f"cust_ana_{idx + 1:02d}",
            shop_id=ananya.id,
            name=name,
            phone_fake=phone,
            notes_summary=notes,
            preferences_json=prefs,
        )
        ananya_cust_objs.append(c)
        db.add(c)
    db.flush()

    meena = lakshmi_cust_objs[0]
    kavitha = lakshmi_cust_objs[1]
    priya = lakshmi_cust_objs[3]
    anitha = lakshmi_cust_objs[4]

    memory_rows: list[MemoryRecord] = []

    def add_mem(
        shop_id: str,
        bank_id: str,
        category: str,
        text: str,
        customer_id: str | None = None,
        order_id: str | None = None,
        meta: dict | None = None,
    ) -> MemoryRecord:
        m = MemoryRecord(
            shop_id=shop_id,
            bank_id=bank_id,
            customer_id=customer_id,
            order_id=order_id,
            category=category,
            text=text,
            metadata_json=meta or {},
            state="valid",
            source="offline_queue",
        )
        memory_rows.append(m)
        db.add(m)
        return m

    # Seed key narrative memories for Lakshmi Boutique
    add_mem(
        lakshmi.id,
        lakshmi.hindsight_bank_id,
        "preference",
        "Meena Devi prefers full sleeves with 1 inch extra ease at the sleeve and relaxed armhole.",
        customer_id=meena.id,
        meta={"customer_name": meena.name, "item_type": "blouse"},
    )
    add_mem(
        lakshmi.id,
        lakshmi.hindsight_bank_id,
        "preference",
        "Kavitha Rao prefers boat neck on kurtas and blouses, avoids deep back neck, and requests soft cotton lining on silk.",
        customer_id=kavitha.id,
        meta={"customer_name": kavitha.name, "item_type": "kurta"},
    )
    add_mem(
        lakshmi.id,
        lakshmi.hindsight_bank_id,
        "staff_note",
        "Ravi is fast on cotton alterations (1-2 days) but slower on heavy silk blouses and tends to cut sleeves slightly tight unless 1 inch ease is noted.",
        meta={"tailor": "Ravi"},
    )
    add_mem(
        lakshmi.id,
        lakshmi.hindsight_bank_id,
        "staff_note",
        "Kaveri Embroidery Works (external hand-embroidery vendor) takes 3 to 4 extra days during wedding and festival weeks.",
        meta={"vendor": "Kaveri Embroidery Works", "embellishment": "heavy"},
    )

    # Historical completed orders for Lakshmi Boutique (64 orders)
    completed_profiles = [
        # Heavy embroidery blouses: 7 of last 8 ran late (promised ~3d, took 6-8d due to vendor)
        ("blouse", "silk", "heavy", "wedding", 3, 7, "late", "Embroidery vendor Kaveri Works delay (+4d)", staff_suresh.id, 2400),
        ("blouse", "silk", "heavy", "wedding", 3, 8, "late", "Embroidery vendor Kaveri Works delay (+4d) + silk finishing", staff_suresh.id, 2600),
        ("blouse", "cotton", "heavy", "festival", 3, 6, "late", "Embroidery vendor delay (+3d)", staff_suresh.id, 1800),
        ("blouse", "silk", "heavy", "wedding", 4, 8, "late", "Embroidery vendor backlog during wedding week", staff_suresh.id, 2500),
        ("blouse", "georgette", "heavy", "festival", 3, 7, "late", "Embroidery vendor delay (+3d)", staff_padma.id, 2100),
        ("blouse", "silk", "heavy", "wedding", 4, 7, "late", "Embroidery vendor delay + trial adjustment", staff_suresh.id, 2700),
        ("blouse", "silk", "heavy", "wedding", 7, 7, "delivered", "On time because 7 days buffer was quoted", staff_suresh.id, 2600),
        ("blouse", "cotton", "heavy", "festival", 3, 6, "late", "Embroidery vendor delay (+3d)", staff_ravi.id, 1900),
        # Heavy embroidery lehengas (6 orders, mostly late when promised < 8 days)
        ("lehenga", "silk", "heavy", "wedding", 5, 10, "late", "Heavy bridal maggam work + silk can-can finishing delay", staff_suresh.id, 6500),
        ("lehenga", "silk", "heavy", "wedding", 6, 11, "late", "Embroidery vendor + wedding week crunch", staff_suresh.id, 7200),
        ("lehenga", "georgette", "heavy", "wedding", 5, 9, "late", "Embroidery vendor delay", staff_suresh.id, 5800),
        ("lehenga", "silk", "heavy", "festival", 6, 10, "late", "Silk lining + embroidery vendor delay", staff_padma.id, 6200),
        ("lehenga", "silk", "heavy", "wedding", 10, 10, "delivered", "Delivered on time with 10-day wedding schedule", staff_suresh.id, 6800),
    ]

    # Add deterministic variety across 64 completed orders
    base_profiles_regular = [
        ("blouse", "cotton", "none", "daily", 2, 2, "delivered", "", staff_ravi.id, 650),
        ("blouse", "cotton", "light", "daily", 3, 3, "delivered", "", staff_padma.id, 950),
        ("blouse", "silk", "light", "festival", 3, 5, "late", "Silk lining & hand-hemming took 2 extra days", staff_padma.id, 1400),
        ("kurta", "cotton", "none", "daily", 3, 3, "delivered", "", staff_ravi.id, 850),
        ("kurta", "silk", "light", "festival", 3, 5, "late", "Silk fabric handling + festival rush", staff_padma.id, 1650),
        ("kurta", "cotton", "light", "festival", 3, 4, "late", "Festival backlog (+1d)", staff_ravi.id, 1100),
        ("salwar set", "cotton", "none", "daily", 4, 4, "delivered", "", staff_padma.id, 1200),
        ("salwar set", "georgette", "light", "festival", 4, 5, "late", "Lining matching delay", staff_padma.id, 1600),
        ("salwar set", "silk", "light", "wedding", 4, 6, "late", "Silk finishing + piping delay", staff_padma.id, 2100),
        ("alterations", "cotton", "none", "daily", 1, 1, "delivered", "", staff_ravi.id, 250),
    ]

    order_counter = 0

    def create_order_with_event(
        shop: Shop,
        cust: Customer,
        item_type: str,
        fabric: str,
        emb: str,
        occ: str,
        created_d: date,
        promised_days: int,
        actual_days: int | None,
        status: str,
        cause: str,
        staff_id: str | None,
        price: int,
        modifications: str = "",
        retain_mem: bool = False,
    ) -> Order:
        nonlocal order_counter
        order_counter += 1
        oid = f"ord_{shop.id[:3]}_{order_counter:03d}"
        promised_d = created_d + timedelta(days=promised_days)
        delivered_d = (created_d + timedelta(days=actual_days)) if actual_days is not None else None
        ready_d = (delivered_d - timedelta(days=0)) if status in ("ready", "delivered", "late", "returned") and delivered_d else None
        if status == "ready":
            ready_d = today
            delivered_d = None

        ord_obj = Order(
            id=oid,
            shop_id=shop.id,
            customer_id=cust.id,
            item_type=item_type,
            fabric=fabric,
            embellishment=emb,
            occasion=occ,
            modifications=modifications,
            measurements_json=cust.preferences_json or {},
            price=price,
            created_at=_dt_on(created_d, 10),
            promised_date=promised_d,
            ready_date=ready_d,
            delivered_date=delivered_d,
            status=status,
            assigned_staff_id=staff_id,
            public_token=f"tok_{shop.id[:3]}_{order_counter:03d}",
        )
        db.add(ord_obj)
        db.flush()

        db.add(
            OrderEvent(
                order_id=oid,
                type="promise",
                payload_json={"promised_date": promised_d.isoformat(), "customer_name": cust.name},
                created_at=_dt_on(created_d, 10),
            )
        )
        if status in ("late", "returned", "delivered") and delivered_d is not None:
            evt_type = "return" if status == "returned" else ("delay" if status == "late" else "delivered")
            db.add(
                OrderEvent(
                    order_id=oid,
                    type=evt_type,
                    payload_json={
                        "actual_date": delivered_d.isoformat(),
                        "days_taken": actual_days,
                        "cause": cause,
                    },
                    created_at=_dt_on(delivered_d, 17),
                )
            )

        if retain_mem and status in ("late", "returned"):
            days_late = max(0, (delivered_d - promised_d).days) if delivered_d else 0
            if status == "returned":
                mem_text = f"{cust.name} returned {fabric} {item_type}: {cause}"
                cat = "return"
            else:
                mem_text = (
                    f"{cust.name}'s {emb}-embroidery {fabric} {item_type} was delivered {days_late} day(s) late "
                    f"({actual_days}d actual vs {promised_days}d promised). Cause: {cause}"
                )
                cat = "outcome"
            add_mem(
                shop.id,
                shop.hindsight_bank_id,
                cat,
                mem_text,
                customer_id=cust.id,
                order_id=oid,
                meta={"customer_name": cust.name, "item_type": item_type, "embellishment": emb, "fabric": fabric},
            )
        return ord_obj

    # Special recurring return story for Meena Devi (tailor Ravi, tight sleeves)
    create_order_with_event(
        lakshmi,
        meena,
        "blouse",
        "silk",
        "heavy",
        "wedding",
        today - timedelta(days=48),
        3,
        7,
        "returned",
        "Sleeves too tight at upper arm and delayed by embroidery vendor. Tailor: Ravi.",
        staff_ravi.id,
        2400,
        modifications="Full sleeves",
        retain_mem=True,
    )
    create_order_with_event(
        lakshmi,
        meena,
        "blouse",
        "cotton",
        "none",
        "daily",
        today - timedelta(days=28),
        2,
        2,
        "delivered",
        "Delivered on time with 1 inch extra sleeve ease noted.",
        staff_padma.id,
        700,
        modifications="Full sleeves + 1 inch extra ease",
        retain_mem=False,
    )
    # Special story for Kavitha Rao (deep neck complaint -> prefers boat neck)
    create_order_with_event(
        lakshmi,
        kavitha,
        "kurta",
        "silk",
        "light",
        "festival",
        today - timedelta(days=34),
        3,
        5,
        "returned",
        "Back neck cut too deep; customer prefers boat neck and cotton lining.",
        staff_ravi.id,
        1650,
        modifications="Boat neck",
        retain_mem=True,
    )

    # Seed the 13 heavy-embroidery orders
    for idx, prof in enumerate(completed_profiles):
        item_type, fabric, emb, occ, prom_d, act_d, st, cause, st_id, price = prof
        created_d = today - timedelta(days=68 - idx * 4)
        cust = lakshmi_cust_objs[(idx + 2) % len(lakshmi_cust_objs)]
        create_order_with_event(
            lakshmi,
            cust,
            item_type,
            fabric,
            emb,
            occ,
            created_d,
            prom_d,
            act_d,
            st,
            cause,
            st_id,
            price,
            retain_mem=(idx < 6),
        )

    # Seed 48 more varied completed orders across customers (total ~64 completed in Lakshmi Boutique)
    for idx in range(48):
        prof = base_profiles_regular[idx % len(base_profiles_regular)]
        item_type, fabric, emb, occ, prom_d, act_d, st, cause, st_id, price = prof
        # Add realistic stochastic variation
        if st == "delivered" and idx % 9 == 0:
            act_d = prom_d + 1
            st = "late"
            cause = "Unexpected alteration rework (+1d)"
        created_d = today - timedelta(days=72 - (idx % 60))
        cust = lakshmi_cust_objs[(idx + 4) % len(lakshmi_cust_objs)]
        create_order_with_event(
            lakshmi,
            cust,
            item_type,
            fabric,
            emb,
            occ,
            created_d,
            prom_d,
            act_d,
            st,
            cause,
            st_id,
            price,
            retain_mem=(st == "late" and idx % 4 == 0),
        )

    # Seed 6 open orders for Lakshmi Boutique (visible on Dashboard + Morning Briefing!)
    open_orders_spec = [
        (meena, "blouse", "silk", "heavy", "wedding", today - timedelta(days=3), 4, "in_progress", staff_suresh.id, 2500, "Full sleeves + 1 inch extra ease"),
        (priya, "lehenga", "silk", "heavy", "wedding", today - timedelta(days=4), 5, "in_progress", staff_suresh.id, 6800, "Matching latkan tassels, padded blouse"),
        (kavitha, "kurta", "silk", "light", "festival", today - timedelta(days=2), 3, "received", staff_padma.id, 1700, "Boat neck, cotton lining"),
        (anitha, "salwar set", "cotton", "none", "daily", today - timedelta(days=1), 4, "in_progress", staff_padma.id, 1250, "Side zip"),
        (lakshmi_cust_objs[7], "blouse", "cotton", "none", "daily", today - timedelta(days=2), 2, "ready", staff_ravi.id, 650, "Front hook"),
        (lakshmi_cust_objs[11], "blouse", "georgette", "heavy", "festival", today - timedelta(days=1), 3, "received", staff_ravi.id, 2100, "Princess cut, elbow sleeves"),
    ]
    for cust, item_t, fab, emb, occ, c_date, p_days, st, st_id, price, mods in open_orders_spec:
        create_order_with_event(
            lakshmi, cust, item_t, fab, emb, occ, c_date, p_days, None, st, "", st_id, price, modifications=mods, retain_mem=False
        )

    # Seed rules for Lakshmi Boutique (1 approved, 1 proposed ready for review)
    r1 = Rule(
        id="rule_lak_01",
        shop_id=lakshmi.id,
        text="Silk fabric adds +2 days for lining prep and hand-finishing.",
        rationale="Observed 2-day delays across silk kurtas and silk blouses during past festival weeks.",
        status="approved",
        source_memory_refs=[m.id for m in memory_rows[:2]],
    )
    r2 = Rule(
        id="rule_lak_02",
        shop_id=lakshmi.id,
        text="Heavy embroidery orders require +3 days buffer for Kaveri Embroidery Works.",
        rationale="7 of last 8 heavy embroidery orders missed 3-4 day promises due to external vendor turnaround.",
        status="proposed",
        source_memory_refs=[m.id for m in memory_rows[3:6]],
    )
    db.add_all([r1, r2])
    add_mem(
        lakshmi.id,
        lakshmi.hindsight_bank_id,
        "owner_decision",
        "Owner approved rule: Silk fabric adds +2 days for lining prep and hand-finishing.",
        meta={"rule_id": r1.id},
    )

    # Seed Shop 2: Ananya Tailors (different profile to show bank isolation!)
    ananya_orders = [
        ("kurta", "cotton", "none", "daily", 2, 2, "delivered", "", staff_kiran.id, 900),
        ("kurta", "cotton", "none", "daily", 2, 2, "delivered", "", staff_kiran.id, 900),
        ("kurta", "cotton", "light", "festival", 3, 3, "delivered", "", staff_kiran.id, 1200),
        ("salwar set", "cotton", "none", "daily", 3, 3, "delivered", "", staff_kiran.id, 1300),
        ("blouse", "silk", "none", "daily", 3, 3, "delivered", "", staff_divya.id, 1100),
        ("blouse", "cotton", "none", "daily", 2, 2, "delivered", "", staff_divya.id, 700),
        ("alterations", "cotton", "none", "daily", 1, 1, "delivered", "", staff_divya.id, 250),
    ]
    for idx, prof in enumerate(ananya_orders):
        item_t, fab, emb, occ, prom_d, act_d, st, cause, st_id, price = prof
        cust = ananya_cust_objs[idx % len(ananya_cust_objs)]
        create_order_with_event(
            ananya, cust, item_t, fab, emb, occ, today - timedelta(days=20 - idx * 2), prom_d, act_d, st, cause, st_id, price
        )
    # 1 open order in Ananya Tailors
    create_order_with_event(
        ananya, ananya_cust_objs[0], "kurta", "cotton", "none", "daily", today - timedelta(days=1), 2, None, "in_progress", "", staff_kiran.id, 950, modifications="Slim fit"
    )
    add_mem(
        ananya.id,
        ananya.hindsight_bank_id,
        "preference",
        "Keerthi Reddy prefers slim-fit cotton kurtas and collects orders promptly on weekday evenings.",
        customer_id=ananya_cust_objs[0].id,
        meta={"customer_name": ananya_cust_objs[0].name},
    )

    db.commit()
    extra = ensure_pillar_seed_data(db)
    return {
        "seeded": 1,
        "shops": 2,
        "lakshmi_customers": len(lakshmi_cust_objs),
        "ananya_customers": len(ananya_cust_objs),
        "orders": order_counter,
        "memories": len(memory_rows),
        **extra,
    }


def ensure_pillar_seed_data(db: Session) -> dict[str, int]:
    """Idempotently seed ReturnSense, BazaarBrain, and ShopShield data for existing shops."""
    if db.scalar(select(Supplier).where(Supplier.shop_id == "lakshmi_boutique")):
        return {"pillar_seeded": 0}

    today = date.today()
    lakshmi = db.get(Shop, "lakshmi_boutique")
    ananya = db.get(Shop, "ananya_tailors")
    if not lakshmi:
        return {"pillar_seeded": 0}

    # --- 1. ReturnSense: Suppliers & Return Incidents ---
    sup_kaveri = Supplier(
        id="sup_kaveri",
        shop_id=lakshmi.id,
        name="Kaveri Embroidery Works",
        category="hand_embroidery",
        city="Guntur",
        notes="Skilled maggam & zardosi work, but misses deadlines during wedding weeks and occasionally snags delicate georgette.",
    )
    sup_surat = Supplier(
        id="sup_surat",
        shop_id=lakshmi.id,
        name="Surat Silk Mills",
        category="silk_fabric",
        city="Surat",
        notes="Multiple shrinkage and zari-border bleeding complaints on recent batches unless pre-steam treated.",
    )
    sup_cotton = Supplier(
        id="sup_cotton",
        shop_id=lakshmi.id,
        name="Guntur Cotton House",
        category="cotton_lining",
        city="Guntur",
        notes="Reliable pre-shrunk malmal and cotton linings; zero quality returns.",
    )
    db.add_all([sup_kaveri, sup_surat, sup_cotton])

    if ananya:
        db.add(
            Supplier(
                id="sup_vja_zari",
                shop_id=ananya.id,
                name="Vijayawada Zari Depot",
                category="trim_and_cotton",
                city="Vijayawada",
                notes="Consistent cotton trims for office kurtas.",
            )
        )
    db.flush()

    returns_seed = [
        ReturnIncident(
            id="ret_lak_01",
            shop_id=lakshmi.id,
            customer_id="cust_lak_01",
            supplier_id=sup_kaveri.id,
            item_type="blouse",
            fabric="silk",
            reason_category="sizing_fit",
            complaint_text="Meena Devi returned silk blouse: upper arm sleeve cut too tight by Ravi.",
            preventive_action="Always add +1 inch sleeve ease for Meena Devi and verify measurement card before cutting.",
            rework_cost_inr=550,
            created_at=_dt_on(today - timedelta(days=42)),
        ),
        ReturnIncident(
            id="ret_lak_02",
            shop_id=lakshmi.id,
            customer_id="cust_lak_02",
            supplier_id=sup_surat.id,
            item_type="kurta",
            fabric="silk",
            reason_category="misleading_expectation",
            complaint_text="Kavitha Rao returned silk kurta: back neck cut deeper than expected; expected boat neck.",
            preventive_action="Send front/back neck sketch on WhatsApp before cutting Kavitha's orders.",
            rework_cost_inr=450,
            created_at=_dt_on(today - timedelta(days=30)),
        ),
        ReturnIncident(
            id="ret_lak_03",
            shop_id=lakshmi.id,
            customer_id="cust_lak_04",
            supplier_id=sup_surat.id,
            item_type="lehenga",
            fabric="silk",
            reason_category="supplier_defect",
            complaint_text="Surat Silk Mills silk batch bled red border dye during steam press.",
            preventive_action="Require cold-sponge colorfast test on Surat Silk Mills batches before stitching.",
            rework_cost_inr=1200,
            created_at=_dt_on(today - timedelta(days=24)),
        ),
        ReturnIncident(
            id="ret_lak_04",
            shop_id=lakshmi.id,
            customer_id="cust_lak_06",
            supplier_id=sup_surat.id,
            item_type="blouse",
            fabric="silk",
            reason_category="supplier_defect",
            complaint_text="Surat Silk Mills lining shrank 0.75 inch after first press, causing shoulder pull.",
            preventive_action="Pre-shrink Surat Silk Mills fabric or switch lining to Guntur Cotton House.",
            rework_cost_inr=600,
            created_at=_dt_on(today - timedelta(days=17)),
        ),
        ReturnIncident(
            id="ret_lak_05",
            shop_id=lakshmi.id,
            customer_id="cust_lak_17",
            supplier_id=sup_kaveri.id,
            item_type="salwar set",
            fabric="georgette",
            reason_category="care_installation",
            complaint_text="Georgette zari border snagged on home iron because no dry-clean-only care tag was given.",
            preventive_action="Attach dry-clean & reverse-iron care card on every georgette/embroidery delivery.",
            rework_cost_inr=400,
            created_at=_dt_on(today - timedelta(days=11)),
        ),
        ReturnIncident(
            id="ret_lak_06",
            shop_id=lakshmi.id,
            customer_id="cust_lak_12",
            supplier_id=sup_kaveri.id,
            item_type="blouse",
            fabric="silk",
            reason_category="sizing_fit",
            complaint_text="Princess-cut blouse armhole pinched slightly when worn with heavy wedding saree.",
            preventive_action="Schedule 2-day pre-delivery trial for bridal princess-cut blouses.",
            rework_cost_inr=500,
            created_at=_dt_on(today - timedelta(days=6)),
        ),
    ]
    db.add_all(returns_seed)

    # --- 2. BazaarBrain: Local Neighbourhood Events & Market Patterns ---
    events_seed = [
        LocalEvent(
            id="loc_lak_01",
            shop_id=lakshmi.id,
            title="Pedakakani Temple Brahmotsavam",
            event_type="temple_festival",
            start_date=today - timedelta(days=38),
            end_date=today - timedelta(days=32),
            demand_shift_pct=62,
            turnaround_delta_days=2,
            weather_or_traffic_note="Heavy footfall near temple road; silk saree & blouse rush.",
            outcome_observation="Silk blouse inquiries jumped +62% and vendor delays stretched turnaround by +2 days.",
        ),
        LocalEvent(
            id="loc_lak_02",
            shop_id=lakshmi.id,
            title="Coastal Depression Heavy Rainfall",
            event_type="heavy_rainfall",
            start_date=today - timedelta(days=22),
            end_date=today - timedelta(days=19),
            demand_shift_pct=-35,
            turnaround_delta_days=1,
            weather_or_traffic_note="Waterlogging in Arundelpet; walk-ins dropped, courier fabric deliveries delayed 1 day.",
            outcome_observation="Walk-ins fell 35%, while WhatsApp pickup reschedules spiked and steam-press drying took +1 day.",
        ),
        LocalEvent(
            id="loc_lak_03",
            shop_id=lakshmi.id,
            title="Margasira Wedding Muhurtham Peak",
            event_type="wedding_muhurtham",
            start_date=today - timedelta(days=1),
            end_date=today + timedelta(days=6),
            demand_shift_pct=55,
            turnaround_delta_days=2,
            weather_or_traffic_note="Peak bridal & heavy-embroidery week across Guntur.",
            outcome_observation="Active now: bridal maggam orders surging +55%; quote +2d seasonal buffer.",
        ),
        LocalEvent(
            id="loc_lak_04",
            shop_id=lakshmi.id,
            title="Brodipet Flyover Road Closure",
            event_type="road_closure",
            start_date=today,
            end_date=today + timedelta(days=9),
            demand_shift_pct=-15,
            turnaround_delta_days=1,
            weather_or_traffic_note="Main junction diversion slows Kaveri Embroidery Works pickup & drop.",
            outcome_observation="Active now: external vendor dispatch takes +1 extra day; offer home delivery for customers.",
        ),
        LocalEvent(
            id="loc_lak_05",
            shop_id=lakshmi.id,
            title="Sankranti Festival Week",
            event_type="temple_festival",
            start_date=today + timedelta(days=24),
            end_date=today + timedelta(days=31),
            demand_shift_pct=70,
            turnaround_delta_days=3,
            weather_or_traffic_note="Annual Sankranti rush for new silk kurtas & half-sarees.",
            outcome_observation="Upcoming: pre-stock cotton linings from Guntur Cotton House and freeze same-week rush quotes.",
        ),
    ]
    db.add_all(events_seed)
    if ananya:
        db.add(
            LocalEvent(
                id="loc_ana_01",
                shop_id=ananya.id,
                title="Benz Circle Metro Diversion",
                event_type="road_closure",
                start_date=today - timedelta(days=2),
                end_date=today + timedelta(days=5),
                demand_shift_pct=-10,
                turnaround_delta_days=0,
                weather_or_traffic_note="Evening office rush shifted to WhatsApp pickups.",
                outcome_observation="Customers prefer 7pm WhatsApp pickup confirmation.",
            )
        )

    # --- 3. ShopShield: Ledger Entries & Hidden Loss Signals ---
    ledger_seed = [
        LedgerEntry(
            id="led_lak_01",
            shop_id=lakshmi.id,
            entry_date=today - timedelta(days=5),
            entry_type="daily_settlement",
            party_name="Saturday Counter Settlement",
            reference_code="DAY-SAT-01",
            expected_amount_inr=11400,
            actual_amount_inr=11400,
            payment_mode="upi+cash",
            notes="Balanced settlement.",
        ),
        LedgerEntry(
            id="led_lak_02",
            shop_id=lakshmi.id,
            entry_date=today - timedelta(days=2),
            entry_type="daily_settlement",
            party_name="Counter Cash vs UPI Drawer",
            reference_code="DAY-TUE-02",
            expected_amount_inr=14850,
            actual_amount_inr=13400,
            payment_mode="cash",
            notes="Two UPI customer screenshots marked paid in notebook, ₹1,450 missing from cash/bank tally.",
        ),
        LedgerEntry(
            id="led_lak_03",
            shop_id=lakshmi.id,
            entry_date=today - timedelta(days=4),
            entry_type="supplier_invoice",
            party_name="Surat Silk Mills",
            reference_code="SSM-402",
            expected_amount_inr=4800,
            actual_amount_inr=4800,
            payment_mode="upi",
            quantity_invoiced=12,
            quantity_received=12,
            notes="Batch 1 silk meters paid via UPI.",
        ),
        LedgerEntry(
            id="led_lak_04",
            shop_id=lakshmi.id,
            entry_date=today - timedelta(days=3),
            entry_type="supplier_invoice",
            party_name="Surat Silk Mills",
            reference_code="SSM-402",
            expected_amount_inr=4800,
            actual_amount_inr=4800,
            payment_mode="bank_transfer",
            quantity_invoiced=12,
            quantity_received=12,
            notes="Duplicate bank transfer for same invoice SSM-402.",
        ),
        LedgerEntry(
            id="led_lak_05",
            shop_id=lakshmi.id,
            entry_date=today - timedelta(days=1),
            entry_type="supplier_invoice",
            party_name="Kaveri Embroidery Works",
            reference_code="KEW-119",
            expected_amount_inr=6600,
            actual_amount_inr=6600,
            payment_mode="upi",
            quantity_invoiced=22,
            quantity_received=18,
            notes="Invoice billed 22 blouse pieces; bundle count on delivery was 18 pieces.",
        ),
        LedgerEntry(
            id="led_lak_06",
            shop_id=lakshmi.id,
            entry_date=today - timedelta(days=1),
            entry_type="customer_refund",
            party_name="Priya Sharma",
            reference_code="REF-088",
            expected_amount_inr=0,
            actual_amount_inr=650,
            payment_mode="cash",
            notes="Unrecorded cash alteration refund paid at counter without receipt entry.",
        ),
        LedgerEntry(
            id="led_lak_07",
            shop_id=lakshmi.id,
            entry_date=today,
            entry_type="billing_entry",
            party_name="Bhavani Prasad (Heavy Silk Blouse)",
            reference_code="BILL-514",
            expected_amount_inr=2400,
            actual_amount_inr=750,
            payment_mode="upi",
            notes="Heavy embroidery silk blouse mistakenly billed at plain cotton blouse rate (₹750 vs standard ₹2,400).",
        ),
    ]
    db.add_all(ledger_seed)

    # Seed memory items linking ReturnSense, BazaarBrain, and ShopShield into Hindsight bank
    cleaned_memories = [
        MemoryRecord(
            shop_id=lakshmi.id,
            bank_id=lakshmi.hindsight_bank_id,
            category="return",
            text="Surat Silk Mills batches bled dye and shrank 0.75 inch on two silk orders — run cold-sponge test and pre-shrink before cutting.",
            metadata_json={"pillar": "returnsense", "supplier": "Surat Silk Mills", "fabric": "silk"},
            state="valid",
            source="offline_queue",
        ),
        MemoryRecord(
            shop_id=lakshmi.id,
            bank_id=lakshmi.hindsight_bank_id,
            category="market_event",
            text="During Pedakakani Temple festival and Margasira wedding weeks, heavy silk blouse demand rises ~60% and turnaround stretches +2 days.",
            metadata_json={"pillar": "bazaarbrain", "event_type": "temple_festival"},
            state="valid",
            source="offline_queue",
        ),
        MemoryRecord(
            shop_id=lakshmi.id,
            bank_id=lakshmi.hindsight_bank_id,
            category="market_event",
            text="Coastal heavy rainfall drops walk-ins by 35% and adds +1 day to courier & steam-press turnaround.",
            metadata_json={"pillar": "bazaarbrain", "event_type": "heavy_rainfall"},
            state="valid",
            source="offline_queue",
        ),
        MemoryRecord(
            shop_id=lakshmi.id,
            bank_id=lakshmi.hindsight_bank_id,
            category="loss_alert",
            text="ShopShield detected recurring invoice mismatch with Kaveri Embroidery Works and duplicate UPI/bank payment risk on Surat Silk Mills invoices.",
            metadata_json={"pillar": "shopshield", "party": "Surat Silk Mills"},
            state="valid",
            source="offline_queue",
        ),
    ]
    db.add_all(cleaned_memories)
    db.commit()

    # Ensure 3rd multi-trade fictional demo shop (Sri Sai Furniture & Appliances)
    if not db.get(Shop, "sri_sai_furniture"):
        sai = Shop(
            id="sri_sai_furniture",
            name="Sri Sai Furniture & Appliances",
            owner_name="Ramesh",
            city="Guntur",
            hindsight_bank_id="shop_sri_sai_furniture",
        )
        db.add(sai)
        db.flush()
        db.add(Staff(id="staff_mahesh", shop_id=sai.id, name="Mahesh", skills="Custom teak polishing, wardrobe fitting, RO installation"))
        c1 = Customer(id="cust_sai_01", shop_id=sai.id, name="Venkatesh Rao", phone_fake="+91-90000-00301", notes_summary="Prefers matte teak finish and Saturday morning delivery.", preferences_json={"finish": "matte teak"})
        c2 = Customer(id="cust_sai_02", shop_id=sai.id, name="Saritha Devi", phone_fake="+91-90000-00302", notes_summary="Needs Kannada/Telugu installation card for RO purifier.", preferences_json={"guide": "Telugu card"})
        db.add_all([c1, c2])
        sup_godavari = Supplier(id="sup_godavari", shop_id=sai.id, name="Godavari Timber & Fittings", category="timber", city="Rajahmundry", notes="Occasional wet-season polish delay; check hinge count on delivery.")
        db.add(sup_godavari)
        db.flush()
        for idx, (item_t, fab, prom_d, act_d, st) in enumerate([
            ("dining table", "teak", 5, 8, "late"),
            ("dining table", "teak", 5, 9, "late"),
            ("dining table", "teak", 8, 8, "delivered"),
            ("water purifier", "appliance", 2, 2, "delivered"),
            ("wardrobe", "plywood", 6, 7, "late"),
        ]):
            cd = today - timedelta(days=25 - idx * 4)
            db.add(
                Order(
                    id=f"ord_sai_{idx + 1:03d}",
                    shop_id=sai.id,
                    customer_id=c1.id if idx % 2 == 0 else c2.id,
                    item_type=item_t,
                    fabric=fab,
                    embellishment="none",
                    occasion="daily",
                    modifications="Matte polish" if item_t == "dining table" else "Wall mount kit",
                    price=18500 if item_t == "dining table" else 7500,
                    created_at=_dt_on(cd),
                    promised_date=cd + timedelta(days=prom_d),
                    ready_date=cd + timedelta(days=act_d),
                    delivered_date=cd + timedelta(days=act_d),
                    status=st,
                    assigned_staff_id="staff_mahesh",
                    public_token=f"tok_sai_{idx + 1:03d}",
                )
            )
        db.add(
            Order(
                id="ord_sai_open_1",
                shop_id=sai.id,
                customer_id=c1.id,
                item_type="dining table",
                fabric="teak",
                embellishment="none",
                occasion="daily",
                modifications="6-seater matte finish",
                price=22000,
                created_at=_dt_on(today - timedelta(days=3)),
                promised_date=today + timedelta(days=1),
                status="in_progress",
                assigned_staff_id="staff_mahesh",
                public_token="tok_sai_open_1",
            )
        )
        db.add(
            ReturnIncident(
                id="ret_sai_01",
                shop_id=sai.id,
                customer_id=c2.id,
                supplier_id=sup_godavari.id,
                item_type="water purifier",
                fabric="appliance",
                reason_category="care_installation",
                complaint_text="Customer returned water purifier due to confusion over inlet valve installation.",
                preventive_action="Include 1-page Telugu/Hindi valve diagram & technician call before dispatch.",
                rework_cost_inr=350,
            )
        )
        db.add(
            LocalEvent(
                id="loc_sai_01",
                shop_id=sai.id,
                title="Autonagar Timber Yard Road Repair",
                event_type="road_closure",
                start_date=today,
                end_date=today + timedelta(days=5),
                demand_shift_pct=-15,
                turnaround_delta_days=2,
                weather_or_traffic_note="Heavy truck diversion delays timber & polish delivery by +2 days.",
                outcome_observation="Quote +2 days for custom teak furniture deliveries during road work.",
            )
        )
        db.add(
            LedgerEntry(
                id="led_sai_01",
                shop_id=sai.id,
                entry_date=today - timedelta(days=1),
                entry_type="supplier_invoice",
                party_name="Godavari Timber & Fittings",
                reference_code="GTF-88",
                expected_amount_inr=9600,
                actual_amount_inr=9600,
                payment_mode="bank_transfer",
                quantity_invoiced=24,
                quantity_received=20,
                notes="Invoice charged 24 soft-close hinges; 20 received in carton.",
            )
        )
        db.add(
            MemoryRecord(
                shop_id=sai.id,
                bank_id=sai.hindsight_bank_id,
                category="outcome",
                text="Custom teak dining tables took 8-9 days during humid weeks due to wood polish drying time.",
                metadata_json={"pillar": "vaada", "item_type": "dining table"},
                state="valid",
                source="offline_queue",
            )
        )
        db.commit()

    return {"pillar_seeded": 1, "suppliers": 3, "returns": len(returns_seed), "local_events": len(events_seed), "ledger_entries": len(ledger_seed)}
