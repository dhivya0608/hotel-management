"""Create tables and load ~2 years of demo data. Skips if data already exists."""
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from sqlalchemy import select
from app import models as m
from app.auth import hash_password
from app.db import Base, SessionLocal, engine

random.seed(42)
Base.metadata.create_all(engine)
with SessionLocal() as db:
    if db.scalar(select(m.User).limit(1)):
        raise SystemExit("Already seeded, skipping.")
    db.add_all([
        m.User(email="admin@hotel.dev", password_hash=hash_password("admin12345"), role="admin"),
        m.User(email="staff@hotel.dev", password_hash=hash_password("staff12345"), role="staff"),
    ])
    first = "Aarav Priya John Sara Ahmed Mei Liam Ananya David Fatima Ravi Emma".split()
    last = "Sharma Smith Khan Lee Iyer Brown Nair Wilson Das Chen".split()
    guests = [m.Guest(name=f"{random.choice(first)} {random.choice(last)}",
                      email=f"guest{i}@example.com", phone=f"+91 90000{i:05}",
                      country=random.choice(["India", "UK", "USA", "UAE", "Singapore"]))
              for i in range(300)]
    kinds = [("standard", 3000)] * 15 + [("deluxe", 5500)] * 10 + [("suite", 11000)] * 5
    rooms = [m.Room(number=str((i // 10 + 1) * 100 + i % 10 + 1), type=t, price=p)
             for i, (t, p) in enumerate(kinds)]
    db.add_all(guests + rooms)
    db.flush()
    today = date.today()
    for room in rooms:
        d = today - timedelta(days=730)
        while True:
            d += timedelta(days=random.randint(1, 8))
            out = d + timedelta(days=random.randint(1, 6))
            if out >= today:
                break
            cancelled = random.random() < 0.1
            r = m.Reservation(guest_id=random.choice(guests).id, room_id=room.id,
                              check_in=d, check_out=out, rate=room.price,
                              source=random.choice(["direct", "website", "agent", "ota"]),
                              status="cancelled" if cancelled else "checked_out")
            db.add(r)
            db.flush()
            if not cancelled:
                amt = Decimal(room.price) * (out - d).days
                tax = amt * Decimal("0.12")
                at = datetime.combine(out, time(11))
                inv = m.Invoice(reservation_id=r.id, amount=amt, tax=tax,
                                total=amt + tax, issued_at=at)
                db.add(inv)
                db.flush()
                db.add(m.Payment(invoice_id=inv.id, amount=amt + tax, paid_at=at,
                                 method=random.choice(["cash", "card", "upi"])))
            d = out
    for room in rooms[:8]:
        db.add(m.Reservation(guest_id=random.choice(guests).id, room_id=room.id, check_in=today,
                             check_out=today + timedelta(days=3), rate=room.price))
    db.commit()
    print("Seeded. Login: admin@hotel.dev / admin12345")
