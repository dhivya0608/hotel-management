"""Extract from the app DB, clean/transform with pandas, load a star schema into `warehouse`."""
import logging
import os
import pandas as pd
from sqlalchemy import create_engine, text

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("etl")
url = os.getenv("DATABASE_URL", "postgresql+psycopg://hotel:hotel@localhost:5432/hotel")
for p in ("postgres://", "postgresql://"):
    if url.startswith(p):
        url = "postgresql+psycopg://" + url[len(p):]
engine = create_engine(url)
TABLES = ["guests", "rooms", "reservations", "invoices", "payments"]


def extract(conn):
    data = {t: pd.read_sql(f"SELECT * FROM public.{t}", conn) for t in TABLES}
    for t, df in data.items():
        log.info("extracted %-12s %6d rows", t, len(df))
    return data


def clean(d):
    g = d["guests"].drop_duplicates("email").copy()
    g["name"] = g["name"].str.strip().str.title()
    g["country"] = g["country"].str.strip().replace("", "Unknown")
    r = d["reservations"].drop_duplicates("id").copy()
    for col in ("check_in", "check_out"):
        r[col] = pd.to_datetime(r[col])
    bad = r["check_out"] <= r["check_in"]
    if bad.any():
        log.warning("dropping %d reservations with invalid dates", bad.sum())
    return {**d, "guests": g, "reservations": r[~bad]}


def transform(d):
    dim_guest = d["guests"][["id", "name", "country"]].rename(columns={"id": "guest_id"})
    dim_room = d["rooms"][["id", "number", "type"]].rename(columns={"id": "room_id"})

    inv = d["invoices"][["id", "reservation_id", "amount", "tax", "total"]]
    paid = d["payments"].groupby("invoice_id")["amount"].sum().rename("paid")
    inv = inv.join(paid, on="id").drop(columns="id").fillna({"paid": 0})
    f = d["reservations"].merge(inv, left_on="id", right_on="reservation_id", how="left")
    f = f.drop(columns="reservation_id").rename(columns={"id": "reservation_id"})
    money = ["amount", "tax", "total", "paid"]
    f[money] = f[money].astype(float).fillna(0)
    f["nights"] = (f["check_out"] - f["check_in"]).dt.days
    f["outstanding"] = f["total"] - f["paid"]

    # one row per occupied room-night: makes occupancy, ADR and RevPAR correct across months
    stays = f[f["status"].isin(["checked_in", "checked_out"])]
    n = stays.loc[stays.index.repeat(stays["nights"])].copy()
    n["date"] = n["check_in"] + pd.to_timedelta(n.groupby(level=0).cumcount(), unit="D")
    fact_night = n[["reservation_id", "room_id", "guest_id", "date", "rate"]].reset_index(drop=True)
    fact_night["rate"] = fact_night["rate"].astype(float)

    end = max(f["check_out"].max(), pd.Timestamp.today().normalize()) if len(f) else pd.Timestamp.today().normalize()
    start = f["check_in"].min() if len(f) else end
    days = pd.date_range(start, end)
    dim_date = pd.DataFrame({"date": days, "year": days.year, "month": days.month,
                             "month_name": days.strftime("%b"), "weekday": days.strftime("%a"),
                             "is_weekend": days.dayofweek >= 5})
    out = {"dim_date": dim_date, "dim_guest": dim_guest, "dim_room": dim_room,
           "fact_reservation": f.drop(columns="rate"), "fact_room_night": fact_night}
    for df in out.values():
        for c in {"date", "check_in", "check_out"} & set(df.columns):
            df[c] = df[c].dt.date
    return out


def load(conn, tables):
    conn.execute(text("CREATE SCHEMA IF NOT EXISTS warehouse"))
    for name, df in tables.items():
        exists = conn.scalar(text("SELECT to_regclass(:n)"), {"n": f"warehouse.{name}"})
        if exists:  # truncate + append keeps views and Power BI connections intact
            conn.execute(text(f"TRUNCATE warehouse.{name}"))
        df.to_sql(name, conn, schema="warehouse", if_exists="append", index=False, chunksize=2000)
        log.info("loaded    %-16s %6d rows", name, len(df))


if __name__ == "__main__":
    with engine.begin() as conn:  # single transaction: all tables refresh or none do
        load(conn, transform(clean(extract(conn))))
    log.info("done")
