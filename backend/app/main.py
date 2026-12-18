import os
from contextlib import asynccontextmanager
from decimal import Decimal, ROUND_HALF_UP
from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from . import models as m, schemas as s
from .auth import admin_only, create_token, current_user, hash_password, verify_password
from .db import Base, engine, get_db

TAX_RATE = Decimal(os.getenv("TAX_RATE", "0.12"))


@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)  # use Alembic for a real production app
    yield


app = FastAPI(title="Hotel Management API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["*"], allow_headers=["*"],
)


@app.exception_handler(IntegrityError)
def integrity_error(_req, _exc):
    return JSONResponse({"detail": "Duplicate value or record is linked to other data"}, 409)


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/auth/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(m.User).where(m.User.email == form.username))
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    return {"access_token": create_token(user), "token_type": "bearer"}


@app.get("/api/auth/me")
def me(user: m.User = Depends(current_user)):
    return {"id": user.id, "email": user.email, "role": user.role}


@app.post("/api/users", status_code=201, dependencies=[Depends(admin_only)])
def create_user(body: s.UserIn, db: Session = Depends(get_db)):
    user = m.User(email=body.email, role=body.role, password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    return {"id": user.id, "email": user.email, "role": user.role}


api = APIRouter(prefix="/api", dependencies=[Depends(current_user)])


def get_or_404(db: Session, model, id: int, lock=False):
    obj = db.get(model, id, with_for_update=lock)
    if not obj:
        raise HTTPException(404, f"{model.__name__} not found")
    return obj


def crud(path: str, model, schema):
    @api.get(f"/{path}")
    def list_all(db: Session = Depends(get_db)):
        return db.scalars(select(model).order_by(model.id.desc())).all()

    @api.post(f"/{path}", status_code=201)
    def create(body: schema, db: Session = Depends(get_db)):
        if model is m.HousekeepingTask:
            get_or_404(db, m.Room, body.room_id)
        obj = model(**body.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    @api.put(f"/{path}/{{id}}")
    def update(id: int, body: schema, db: Session = Depends(get_db)):
        obj = get_or_404(db, model, id)
        for k, v in body.model_dump().items():
            setattr(obj, k, v)
        if model is m.HousekeepingTask and body.status == "done":
            room = get_or_404(db, m.Room, body.room_id, lock=True)
            if room.status == "dirty":
                room.status = "available"
        db.commit()
        return obj

    @api.delete(f"/{path}/{{id}}", status_code=204, dependencies=[Depends(admin_only)])
    def delete(id: int, db: Session = Depends(get_db)):
        db.delete(get_or_404(db, model, id))
        db.commit()


crud("guests", m.Guest, s.GuestIn)
crud("rooms", m.Room, s.RoomIn)
crud("housekeeping", m.HousekeepingTask, s.TaskIn)


def check_room_free(db: Session, body: s.ReservationIn, exclude_id=None):
    room = get_or_404(db, m.Room, body.room_id, lock=True)  # serialises concurrent bookings
    get_or_404(db, m.Guest, body.guest_id)
    if room.status == "maintenance":
        raise HTTPException(409, "Room is under maintenance")
    q = select(m.Reservation.id).where(
        m.Reservation.room_id == body.room_id,
        m.Reservation.status.in_(["booked", "checked_in"]),
        m.Reservation.check_in < body.check_out,
        m.Reservation.check_out > body.check_in,
    )
    if exclude_id:
        q = q.where(m.Reservation.id != exclude_id)
    if db.scalar(q.limit(1)):
        raise HTTPException(409, "Room is already booked for these dates")
    return room


@api.get("/reservations")
def list_reservations(db: Session = Depends(get_db)):
    return db.scalars(select(m.Reservation).order_by(m.Reservation.id.desc())).all()


@api.post("/reservations", status_code=201)
def create_reservation(body: s.ReservationIn, db: Session = Depends(get_db)):
    room = check_room_free(db, body)
    r = m.Reservation(**body.model_dump(), rate=room.price)
    db.add(r)
    db.commit()
    return r


@api.put("/reservations/{id}")
def update_reservation(id: int, body: s.ReservationIn, db: Session = Depends(get_db)):
    r = get_or_404(db, m.Reservation, id, lock=True)
    if r.status != "booked":
        raise HTTPException(409, "Only booked reservations can be edited")
    room = check_room_free(db, body, exclude_id=id)
    if r.room_id != room.id:
        r.rate = room.price
    for k, v in body.model_dump().items():
        setattr(r, k, v)
    db.commit()
    return r


@api.post("/reservations/{id}/{action}")
def reservation_action(id: int, action: str, db: Session = Depends(get_db)):
    r = get_or_404(db, m.Reservation, id, lock=True)
    room = get_or_404(db, m.Room, r.room_id, lock=True)
    required = {"check-in": "booked", "check-out": "checked_in", "cancel": "booked"}
    if action not in required:
        raise HTTPException(404, "Unknown action")
    if r.status != required[action]:
        raise HTTPException(409, f"Cannot {action} a reservation that is {r.status}")
    if action == "check-in":
        if room.status != "available":
            raise HTTPException(409, f"Room is {room.status}")
        r.status, room.status = "checked_in", "occupied"
    elif action == "cancel":
        r.status = "cancelled"
    else:
        r.status, room.status = "checked_out", "dirty"
        amount = r.rate * (r.check_out - r.check_in).days
        tax = (amount * TAX_RATE).quantize(Decimal("0.01"), ROUND_HALF_UP)
        db.add(m.Invoice(reservation_id=r.id, amount=amount, tax=tax, total=amount + tax))
        db.add(m.HousekeepingTask(room_id=room.id, notes="Post check-out cleaning"))
    db.commit()
    return r


@api.get("/invoices")
def list_invoices(db: Session = Depends(get_db)):
    paid = (select(m.Payment.invoice_id, func.sum(m.Payment.amount).label("paid"))
            .group_by(m.Payment.invoice_id).subquery())
    rows = db.execute(select(m.Invoice, func.coalesce(paid.c.paid, 0))
                      .outerjoin(paid, paid.c.invoice_id == m.Invoice.id)
                      .order_by(m.Invoice.id.desc())).all()
    return [{"id": i.id, "reservation_id": i.reservation_id, "amount": i.amount, "tax": i.tax,
             "total": i.total, "paid": p, "balance": i.total - p} for i, p in rows]


@api.post("/payments", status_code=201)
def create_payment(body: s.PaymentIn, db: Session = Depends(get_db)):
    inv = get_or_404(db, m.Invoice, body.invoice_id, lock=True)
    paid = db.scalar(select(func.coalesce(func.sum(m.Payment.amount), 0))
                     .where(m.Payment.invoice_id == inv.id))
    if paid + body.amount > inv.total:
        raise HTTPException(409, f"Payment exceeds balance of {inv.total - paid}")
    p = m.Payment(**body.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@api.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    rooms = dict(db.execute(select(m.Room.status, func.count()).group_by(m.Room.status)).all())
    revenue = db.scalar(select(func.coalesce(func.sum(m.Payment.amount), 0)))
    billed = db.scalar(select(func.coalesce(func.sum(m.Invoice.total), 0)))
    total = sum(rooms.values())
    return {
        "guests": db.scalar(select(func.count()).select_from(m.Guest)),
        "rooms": rooms,
        "occupancy_pct": round(100 * rooms.get("occupied", 0) / total, 1) if total else 0,
        "revenue": revenue, "outstanding": billed - revenue,
        "pending_tasks": db.scalar(select(func.count()).select_from(m.HousekeepingTask)
                                   .where(m.HousekeepingTask.status != "done")),
    }


app.include_router(api)
