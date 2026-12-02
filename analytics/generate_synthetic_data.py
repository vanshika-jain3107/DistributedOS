"""Generate 9 months of realistic B2B distribution data and seed MySQL.

Reads DATABASE_URL from backend/.env without hardcoding credentials.
Preserves existing user/admin accounts and is safe to re-run.
"""

from __future__ import annotations

import argparse
import os
import random
import sys
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

# Ensure backend/app is importable regardless of working directory
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
sys.path.insert(0, str(BACKEND_DIR))

load_dotenv(BACKEND_DIR / ".env")

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402

from app.models import (  # noqa: E402
    Invoice,
    Order,
    OrderItem,
    OrderStatus,
    Payment,
    PaymentMode,
    PaymentStatus,
    Product,
    Retailer,
    SalesActivity,
    User,
    UserRole,
)
from app.services.auth_service import hash_password  # noqa: E402

RNG = random.Random(42)

SALESPERSON_SEEDS = [
    ("Aarav Mehta", "aarav.rep@distributor.local"),
    ("Priya Nair", "priya.rep@distributor.local"),
    ("Rohan Kulkarni", "rohan.rep@distributor.local"),
    ("Sneha Sharma", "sneha.rep@distributor.local"),
    ("Vikram Joshi", "vikram.rep@distributor.local"),
]

PRODUCT_SEEDS = [
    # Cooking Oils
    ("OIL-SUN-1L", "Sunflower Refined Oil 1L", "Cooking Oils", "145.00", 420, 80),
    ("OIL-SUN-5L", "Sunflower Refined Oil 5L Jar", "Cooking Oils", "690.00", 140, 35),
    ("OIL-MUS-1L", "Kachi Ghani Mustard Oil 1L", "Cooking Oils", "168.00", 310, 60),
    ("OIL-GND-1L", "Cold-Pressed Groundnut Oil 1L", "Cooking Oils", "215.00", 45, 50),
    ("OIL-SOY-1L", "Soybean Cooking Oil 1L", "Cooking Oils", "132.00", 280, 60),
    ("OIL-RICE-5L", "Rice Bran Oil 5L Can", "Cooking Oils", "660.00", 28, 30),
    ("OIL-GHEE-1L", "Pure Cow Ghee 1L", "Cooking Oils", "595.00", 95, 25),
    # Grains & Pulses
    ("GRN-BAS-5K", "Aged Basmati Rice 5kg", "Grains & Pulses", "540.00", 210, 45),
    ("GRN-SON-10K", "Sona Masoori Rice 10kg", "Grains & Pulses", "620.00", 175, 40),
    ("GRN-ATT-10K", "Chakki Fresh Atta 10kg", "Grains & Pulses", "410.00", 340, 75),
    ("GRN-TOO-1K", "Unpolished Toor Dal 1kg", "Grains & Pulses", "165.00", 290, 60),
    ("GRN-MOO-1K", "Yellow Moong Dal 1kg", "Grains & Pulses", "142.00", 38, 45),
    ("GRN-CHANA-1K", "Kabuli Chana 1kg", "Grains & Pulses", "158.00", 190, 40),
    ("GRN-SUG-5K", "Refined White Sugar 5kg", "Grains & Pulses", "235.00", 260, 50),
    ("GRN-POH-1K", "Thick Poha Flakes 1kg", "Grains & Pulses", "68.00", 220, 45),
    # Beverages
    ("BEV-TEA-500", "Assam Gold Leaf Tea 500g", "Beverages", "265.00", 240, 50),
    ("BEV-COF-200", "Classic Instant Coffee 200g", "Beverages", "390.00", 130, 30),
    ("BEV-COL-2L", "Sparkling Cola 2L (Case of 6)", "Beverages", "480.00", 160, 40),
    ("BEV-MNG-1L", "Alphonso Mango Drink 1L (Pack 12)", "Beverages", "840.00", 22, 30),
    ("BEV-ENR-250", "Electrolyte Energy Drink 250ml (24)", "Beverages", "720.00", 110, 25),
    ("BEV-WAT-1L", "Mineral Water 1L (Case of 12)", "Beverages", "195.00", 500, 100),
    ("BEV-GRN-100", "Green Tea Bags 100ct", "Beverages", "210.00", 85, 20),
    # Dairy & Packaged
    ("DRY-MILK-1L", "UHT Toned Milk 1L (Pack 12)", "Dairy & Packaged", "780.00", 150, 35),
    ("DRY-BUT-500", "Salted Table Butter 500g", "Dairy & Packaged", "275.00", 90, 25),
    ("DRY-CHZ-1K", "Processed Cheese Block 1kg", "Dairy & Packaged", "510.00", 18, 20),
    ("DRY-BIS-24", "Butter Cookies Family Pack (24)", "Dairy & Packaged", "430.00", 200, 45),
    ("DRY-NOD-12", "Masala Instant Noodles (Pack 12)", "Dairy & Packaged", "162.00", 390, 80),
    ("DRY-KET-1K", "Tomato Ketchup 1kg Pouch", "Dairy & Packaged", "135.00", 215, 45),
    ("DRY-JAM-500", "Mixed Fruit Jam 500g", "Dairy & Packaged", "148.00", 115, 25),
    ("DRY-OAT-1K", "Rolled Oats 1kg", "Dairy & Packaged", "185.00", 140, 30),
    # Personal Care
    ("PER-SOP-4", "Herbal Bath Soap 125g (Pack 4)", "Personal Care", "140.00", 330, 70),
    ("PER-SHM-650", "Anti-Dandruff Shampoo 650ml", "Personal Care", "365.00", 125, 30),
    ("PER-TPS-200", "Mint Fresh Toothpaste 200g", "Personal Care", "115.00", 295, 60),
    ("PER-HR-300", "Coconut Hair Oil 300ml", "Personal Care", "152.00", 25, 35),
    ("PER-FW-150", "Neem Purifying Face Wash 150ml", "Personal Care", "178.00", 145, 30),
    ("PER-SAN-500", "Hand Sanitizer Gel 500ml", "Personal Care", "190.00", 170, 35),
    ("PER-TAL-400", "Cooling Talcum Powder 400g", "Personal Care", "160.00", 95, 20),
    # Cleaning Supplies
    ("CLN-DET-4K", "Matic Front Load Detergent 4kg", "Cleaning Supplies", "640.00", 130, 30),
    ("CLN-DET-1K", "Active Wash Powder 1kg", "Cleaning Supplies", "118.00", 360, 75),
    ("CLN-DSH-750", "Lemon Dishwash Gel 750ml", "Cleaning Supplies", "155.00", 240, 50),
    ("CLN-FLR-2L", "Pine Floor Disinfectant 2L", "Cleaning Supplies", "260.00", 19, 30),
    ("CLN-GLS-500", "Streak-Free Glass Cleaner 500ml", "Cleaning Supplies", "98.00", 185, 35),
    ("CLN-TOI-1L", "Thick Toilet Cleaner 1L", "Cleaning Supplies", "172.00", 210, 45),
    ("CLN-FAB-1L", "Fabric Conditioner 1L", "Cleaning Supplies", "225.00", 110, 25),
    ("CLN-SPG-6", "Heavy Duty Scrub Pads (Pack 6)", "Cleaning Supplies", "88.00", 310, 60),
]

CITY_AREAS = [
    "MG Road",
    "Station Bazaar",
    "Industrial Estate",
    "Civil Lines",
    "Gandhi Nagar",
    "Market Yard",
    "Ring Road",
    "Nehru Chowk",
]

STORE_SUFFIXES = [
    "Supermart",
    "Traders",
    "Wholesale Mart",
    "Provision Store",
    "Kirana & General",
    "Cash & Carry",
    "Enterprises",
    "Bazaar",
]

PAYMENT_MODES = [
    PaymentMode.UPI,
    PaymentMode.BANK_TRANSFER,
    PaymentMode.CASH,
    PaymentMode.CHEQUE,
]


def _get_session() -> Session:
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("DATABASE_URL not found in backend/.env")
    engine = create_engine(db_url, pool_pre_ping=True)
    session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return session_local()


def _reset_synthetic_tables(db: Session) -> None:
    """Clear transactional & master data tables while preserving ADMIN users."""
    db.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
    for table in (
        "payments",
        "invoices",
        "order_items",
        "orders",
        "sales_activities",
        "retailers",
        "products",
    ):
        db.execute(text(f"TRUNCATE TABLE {table}"))
    db.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
    db.commit()


def seed_synthetic_data(reset: bool = False) -> None:
    db = _get_session()
    try:
        if reset:
            _reset_synthetic_tables(db)

        existing_retailers = db.query(Retailer).count()
        existing_orders = db.query(Order).count()
        if existing_retailers >= 60 and existing_orders >= 800 and not reset:
            print(
                f"Database already seeded ({existing_retailers} retailers, {existing_orders} orders). "
                "Pass --reset to re-seed."
            )
            return

        # 1. Ensure salespersons exist
        salespersons: list[User] = db.query(User).filter(User.role == UserRole.SALESPERSON).all()
        existing_emails = {u.email for u in salespersons}
        default_hash = hash_password("Sales@1234")
        for name, email in SALESPERSON_SEEDS:
            if email not in existing_emails:
                sp = User(
                    name=name,
                    email=email,
                    password_hash=default_hash,
                    role=UserRole.SALESPERSON,
                    is_active=True,
                )
                db.add(sp)
                salespersons.append(sp)
        db.flush()

        # 2. Ensure 45 SKUs exist
        existing_skus = {p.sku: p for p in db.query(Product).all()}
        products: list[Product] = list(existing_skus.values())
        for sku, name, cat, price, stock, threshold in PRODUCT_SEEDS:
            if sku not in existing_skus:
                prod = Product(
                    sku=sku,
                    name=name,
                    category=cat,
                    unit_price=Decimal(price),
                    stock_quantity=stock,
                    reorder_threshold=threshold,
                )
                db.add(prod)
                products.append(prod)
        db.flush()

        # 3. Create 65 Retailers with 3 payment habit profiles
        retailer_profiles: dict[int, str] = {}
        retailers: list[Retailer] = db.query(Retailer).all()
        needed_retailers = max(0, 65 - len(retailers))
        for idx in range(needed_retailers):
            num = len(retailers) + 1
            roll = RNG.random()
            if roll < 0.55:
                habit = "reliable"
                credit_limit = Decimal(str(RNG.choice([75000, 100000, 150000, 200000])))
            elif roll < 0.80:
                habit = "occasional_late"
                credit_limit = Decimal(str(RNG.choice([50000, 80000, 120000])))
            else:
                habit = "chronic_late"
                credit_limit = Decimal(str(RNG.choice([40000, 60000, 90000])))

            sp = RNG.choice(salespersons)
            area = RNG.choice(CITY_AREAS)
            suffix = RNG.choice(STORE_SUFFIXES)
            ret = Retailer(
                business_name=f"{area.split()[0]} {suffix} #{num}",
                contact_person=f"Proprietor {num}",
                phone=f"98{RNG.randint(10000000, 99999999)}",
                address=f"Plot {RNG.randint(10, 299)}, {area}",
                assigned_salesperson_id=sp.user_id,
                credit_limit=credit_limit,
                current_balance=Decimal("0.00"),
            )
            db.add(ret)
            db.flush()
            retailers.append(ret)
            retailer_profiles[ret.retailer_id] = habit

        # Assign habits to any pre-existing retailers too
        for ret in retailers:
            if ret.retailer_id not in retailer_profiles:
                retailer_profiles[ret.retailer_id] = "reliable"

        # 4. Generate ~900 historical orders over the last 270 days
        today = date.today()
        now = datetime.now(UTC)
        balance_by_retailer: dict[int, Decimal] = {r.retailer_id: Decimal("0.00") for r in retailers}
        orders_to_create = max(0, 900 - existing_orders)

        for _ in range(orders_to_create):
            ret = RNG.choice(retailers)
            habit = retailer_profiles[ret.retailer_id]
            days_ago = RNG.randint(1, 270)
            order_dt = now - timedelta(days=days_ago, hours=RNG.randint(1, 10))
            inv_date = (now - timedelta(days=days_ago)).date()
            due_dt = inv_date + timedelta(days=30)

            chosen_products = RNG.sample(products, k=RNG.randint(1, 4))
            order_items: list[OrderItem] = []
            total_amount = Decimal("0.00")
            for prod in chosen_products:
                qty = RNG.randint(2, 18)
                price = Decimal(prod.unit_price)
                sub = price * qty
                total_amount += sub
                order_items.append(
                    OrderItem(
                        product_id=prod.product_id,
                        quantity=qty,
                        unit_price=price,
                        subtotal=sub,
                    )
                )

            sp_id = ret.assigned_salesperson_id or salespersons[0].user_id
            status = OrderStatus.DELIVERED if days_ago > 10 else RNG.choice(
                [OrderStatus.CONFIRMED, OrderStatus.DISPATCHED, OrderStatus.DELIVERED]
            )
            order = Order(
                retailer_id=ret.retailer_id,
                salesperson_id=sp_id,
                order_date=order_dt,
                status=status,
                total_amount=total_amount,
                items=order_items,
            )
            db.add(order)
            db.flush()

            # Create invoice + realistic payments
            paid_amount = Decimal("0.00")
            p_status = PaymentStatus.UNPAID
            payments_to_add: list[Payment] = []

            if habit == "reliable":
                if due_dt <= today or RNG.random() < 0.75:
                    delay = RNG.randint(-10, 2)
                    pay_dt = datetime.combine(
                        min(today, due_dt + timedelta(days=delay)),
                        datetime.min.time(),
                        tzinfo=UTC,
                    )
                    paid_amount = total_amount
                    p_status = PaymentStatus.PAID
                    payments_to_add.append(
                        Payment(
                            retailer_id=ret.retailer_id,
                            payment_date=pay_dt,
                            amount_paid=total_amount,
                            payment_mode=RNG.choice(PAYMENT_MODES),
                            recorded_by=sp_id,
                        )
                    )
            elif habit == "occasional_late":
                if days_ago > 55:
                    delay = RNG.randint(5, 25)
                    pay_dt = datetime.combine(
                        min(today, due_dt + timedelta(days=delay)),
                        datetime.min.time(),
                        tzinfo=UTC,
                    )
                    paid_amount = total_amount
                    p_status = PaymentStatus.PAID
                    payments_to_add.append(
                        Payment(
                            retailer_id=ret.retailer_id,
                            payment_date=pay_dt,
                            amount_paid=total_amount,
                            payment_mode=RNG.choice(PAYMENT_MODES),
                            recorded_by=sp_id,
                        )
                    )
                elif RNG.random() < 0.5:
                    partial = (total_amount * Decimal("0.45")).quantize(Decimal("0.01"))
                    paid_amount = partial
                    p_status = PaymentStatus.PARTIAL
                    payments_to_add.append(
                        Payment(
                            retailer_id=ret.retailer_id,
                            payment_date=order_dt + timedelta(days=RNG.randint(10, 35)),
                            amount_paid=partial,
                            payment_mode=RNG.choice(PAYMENT_MODES),
                            recorded_by=sp_id,
                        )
                    )
            else:
                # chronic_late: frequent long delays and open overdue invoices
                if days_ago > 130 and RNG.random() < 0.65:
                    delay = RNG.randint(35, 95)
                    pay_dt = datetime.combine(
                        min(today, due_dt + timedelta(days=delay)),
                        datetime.min.time(),
                        tzinfo=UTC,
                    )
                    paid_amount = total_amount
                    p_status = PaymentStatus.PAID
                    payments_to_add.append(
                        Payment(
                            retailer_id=ret.retailer_id,
                            payment_date=pay_dt,
                            amount_paid=total_amount,
                            payment_mode=RNG.choice(PAYMENT_MODES),
                            recorded_by=sp_id,
                        )
                    )
                elif RNG.random() < 0.4:
                    partial = (total_amount * Decimal("0.25")).quantize(Decimal("0.01"))
                    paid_amount = partial
                    p_status = PaymentStatus.PARTIAL
                    payments_to_add.append(
                        Payment(
                            retailer_id=ret.retailer_id,
                            payment_date=order_dt + timedelta(days=RNG.randint(25, 65)),
                            amount_paid=partial,
                            payment_mode=RNG.choice(PAYMENT_MODES),
                            recorded_by=sp_id,
                        )
                    )

            if p_status != PaymentStatus.PAID and due_dt < today:
                p_status = PaymentStatus.OVERDUE if paid_amount == Decimal("0.00") else PaymentStatus.PARTIAL

            invoice = Invoice(
                order_id=order.order_id,
                retailer_id=ret.retailer_id,
                invoice_date=inv_date,
                due_date=due_dt,
                total_amount=total_amount,
                paid_amount=paid_amount,
                payment_status=p_status,
            )
            db.add(invoice)
            db.flush()

            for pay in payments_to_add:
                pay.invoice_id = invoice.invoice_id
                db.add(pay)

            balance_by_retailer[ret.retailer_id] += total_amount - paid_amount

        # Reconcile retailer current_balance from open invoices
        all_open = db.query(Invoice).filter(Invoice.payment_status != PaymentStatus.PAID).all()
        reconciled: dict[int, Decimal] = {r.retailer_id: Decimal("0.00") for r in retailers}
        for inv in all_open:
            reconciled[inv.retailer_id] = reconciled.get(inv.retailer_id, Decimal("0.00")) + (
                Decimal(inv.total_amount) - Decimal(inv.paid_amount)
            )
        for ret in retailers:
            ret.current_balance = reconciled.get(ret.retailer_id, Decimal("0.00"))

        # 5. Add sample sales_activities if empty
        if db.query(SalesActivity).count() == 0:
            outcomes = ["Order Placed", "Payment Collected", "Follow-up Needed", "Stock Checked"]
            for _ in range(120):
                ret = RNG.choice(retailers)
                db.add(
                    SalesActivity(
                        salesperson_id=ret.assigned_salesperson_id or salespersons[0].user_id,
                        retailer_id=ret.retailer_id,
                        visit_date=now - timedelta(days=RNG.randint(1, 90)),
                        notes="Routine distributor field visit and stock/payment review.",
                        outcome=RNG.choice(outcomes),
                    )
                )

        db.commit()
        print(
            f"Seeded successfully: {db.query(Retailer).count()} retailers, "
            f"{db.query(Product).count()} products, {db.query(Order).count()} orders, "
            f"{db.query(Invoice).count()} invoices, {db.query(Payment).count()} payments."
        )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed synthetic B2B data into DistributorOS MySQL.")
    parser.add_argument("--reset", action="store_true", help="Truncate and re-seed tables.")
    args = parser.parse_args()
    seed_synthetic_data(reset=args.reset)
