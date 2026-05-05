"""Seed script — populates reference data and produces 20 sample FIXML messages."""
from __future__ import annotations

import os
import sys
import uuid
from datetime import date, datetime, timezone

# Add api directory to path when run as a script
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import sqlalchemy as sa
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

DATABASE_URL = os.environ["DATABASE_URL"].replace("+asyncpg", "+psycopg2")
KAFKA_BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_TOPIC = os.environ.get("KAFKA_TOPIC", "trade-inbound")

# ── Reference data ─────────────────────────────────────────────────────────────

EXCHANGES = [
    {"mic": "XCBO", "short_name": "CBOE", "full_name": "Chicago Board Options Exchange"},
    {"mic": "XARC", "short_name": "NYSE Arca", "full_name": "NYSE Arca Options"},
    {"mic": "XPHL", "short_name": "Nasdaq PHLX", "full_name": "Nasdaq Philadelphia Exchange"},
    {"mic": "XISE", "short_name": "ISE", "full_name": "International Securities Exchange"},
    {"mic": "XBOS", "short_name": "BX Options", "full_name": "Nasdaq BX Options"},
    {"mic": "XISX", "short_name": "ISE Gemini", "full_name": "ISE Gemini"},
]

UNDERLYINGS = [
    {"symbol": "AAPL", "description": "Apple Inc."},
    {"symbol": "MSFT", "description": "Microsoft Corporation"},
    {"symbol": "SPY",  "description": "SPDR S&P 500 ETF Trust"},
    {"symbol": "QQQ",  "description": "Invesco QQQ Trust"},
    {"symbol": "TSLA", "description": "Tesla Inc."},
]

# OCC symbol format: {Sym:<6}{YY}{MM}{DD}{P|C}{Strike*1000:08d}
OPTION_SERIES = [
    {"occ_symbol": "AAPL  261219C00200000", "symbol": "AAPL", "put_call": "C", "strike": "200.0000", "exp": date(2026, 12, 19), "exch": "XCBO"},
    {"occ_symbol": "AAPL  261219P00180000", "symbol": "AAPL", "put_call": "P", "strike": "180.0000", "exp": date(2026, 12, 19), "exch": "XCBO"},
    {"occ_symbol": "MSFT  261219C00350000", "symbol": "MSFT", "put_call": "C", "strike": "350.0000", "exp": date(2026, 12, 19), "exch": "XCBO"},
    {"occ_symbol": "MSFT  261219P00320000", "symbol": "MSFT", "put_call": "P", "strike": "320.0000", "exp": date(2026, 12, 19), "exch": "XARC"},
    {"occ_symbol": "SPY   261219C00530000", "symbol": "SPY",  "put_call": "C", "strike": "530.0000", "exp": date(2026, 12, 19), "exch": "XPHL"},
    {"occ_symbol": "SPY   261219P00510000", "symbol": "SPY",  "put_call": "P", "strike": "510.0000", "exp": date(2026, 12, 19), "exch": "XPHL"},
    {"occ_symbol": "QQQ   261219C00440000", "symbol": "QQQ",  "put_call": "C", "strike": "440.0000", "exp": date(2026, 12, 19), "exch": "XISE"},
    {"occ_symbol": "QQQ   261219P00420000", "symbol": "QQQ",  "put_call": "P", "strike": "420.0000", "exp": date(2026, 12, 19), "exch": "XISE"},
    {"occ_symbol": "TSLA  261219C00260000", "symbol": "TSLA", "put_call": "C", "strike": "260.0000", "exp": date(2026, 12, 19), "exch": "XBOS"},
    {"occ_symbol": "TSLA  261219P00220000", "symbol": "TSLA", "put_call": "P", "strike": "220.0000", "exp": date(2026, 12, 19), "exch": "XBOS"},
]

ACCOUNTS = [
    {"account_id": "ACCT-001", "account_name": "Customer Alpha",    "account_type": "customer",    "clearing_firm": "Goldman Sachs"},
    {"account_id": "ACCT-002", "account_name": "Customer Beta",     "account_type": "customer",    "clearing_firm": "Morgan Stanley"},
    {"account_id": "ACCT-003", "account_name": "Prop Desk A",       "account_type": "proprietary", "clearing_firm": "Self"},
    {"account_id": "ACCT-004", "account_name": "Market Maker Alpha","account_type": "market-maker","clearing_firm": "Citadel Securities"},
]

AUTO_ACTION_RULES = [
    {
        "name": "Auto-book AAPL buys",
        "description": "Automatically book any buy-side AAPL options trade up to 50 contracts.",
        "expression": 'underlying == "AAPL" and side == "Buy" and quantity <= 50',
        "action": "book",
        "rejection_reason": None,
        "is_active": True,
        "priority": 10,
    },
    {
        "name": "Auto-book small SPY buys",
        "description": "Automatically book small SPY call buy trades (≤20 contracts).",
        "expression": 'underlying == "SPY" and side == "Buy" and option_type == "C" and quantity <= 20',
        "action": "book",
        "rejection_reason": None,
        "is_active": True,
        "priority": 20,
    },
    {
        "name": "Reject large TSLA trades",
        "description": "Reject any TSLA options trade exceeding 20 contracts — requires manual review.",
        "expression": 'underlying == "TSLA" and quantity > 20',
        "action": "reject",
        "rejection_reason": "TSLA position size exceeds auto-booking limit — manual review required.",
        "is_active": True,
        "priority": 5,
    },
    {
        "name": "Auto-book prop desk buys",
        "description": "Automatically book all buy trades originating from the proprietary desk account.",
        "expression": 'side == "Buy" and account_ref == "ACCT-003"',
        "action": "book",
        "rejection_reason": None,
        "is_active": True,
        "priority": 30,
    },
    {
        "name": "Reject MSFT puts (inactive)",
        "description": "Placeholder rule — reject all MSFT put buys. Currently disabled.",
        "expression": 'underlying == "MSFT" and option_type == "P" and side == "Buy"',
        "action": "reject",
        "rejection_reason": "MSFT put buying restricted pending risk review.",
        "is_active": False,
        "priority": 50,
    },
]


def _make_fixml(
    rpt_id: str,
    sym: str,
    exch: str,
    maturity: str,
    put_call: str,
    strk_px: str,
    last_qty: int,
    last_px: str,
    trd_dt: str,
    buy_acct: str,
    sell_acct: str,
) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
  <TrdCaptRpt RptID="{rpt_id}" LastQty="{last_qty}" LastPx="{last_px}" TrdDt="{trd_dt}" ExecID="EXEC-{rpt_id}">
    <Instrmt Sym="{sym}" Exch="{exch}" MMY="{maturity}" PutCall="{put_call}" StrkPx="{strk_px}" SecTyp="OPT"/>
    <RptSide Side="1" Acct="{buy_acct}"/>
    <RptSide Side="2" Acct="{sell_acct}"/>
  </TrdCaptRpt>
</FIXML>"""


def seed_db(session: Session) -> dict:
    """Upsert all reference data. Returns maps of symbol/mic → id."""
    exchange_ids: dict[str, uuid.UUID] = {}
    for exch in EXCHANGES:
        row = session.execute(
            text("SELECT id FROM exchanges WHERE mic = :mic"), {"mic": exch["mic"]}
        ).fetchone()
        if row:
            exchange_ids[exch["mic"]] = row[0]
        else:
            eid = uuid.uuid4()
            session.execute(
                text(
                    "INSERT INTO exchanges (id, mic, short_name, full_name, active) "
                    "VALUES (:id, :mic, :sn, :fn, true)"
                ),
                {"id": eid, "mic": exch["mic"], "sn": exch["short_name"], "fn": exch["full_name"]},
            )
            exchange_ids[exch["mic"]] = eid
    session.commit()
    print(f"[seed] Exchanges: {len(exchange_ids)} upserted")

    underlying_ids: dict[str, uuid.UUID] = {}
    for und in UNDERLYINGS:
        row = session.execute(
            text("SELECT id FROM underlyings WHERE symbol = :sym"), {"sym": und["symbol"]}
        ).fetchone()
        if row:
            underlying_ids[und["symbol"]] = row[0]
        else:
            uid = uuid.uuid4()
            session.execute(
                text(
                    "INSERT INTO underlyings (id, symbol, description, active) "
                    "VALUES (:id, :sym, :desc, true)"
                ),
                {"id": uid, "sym": und["symbol"], "desc": und["description"]},
            )
            underlying_ids[und["symbol"]] = uid
    session.commit()
    print(f"[seed] Underlyings: {len(underlying_ids)} upserted")

    option_series_ids: dict[str, uuid.UUID] = {}
    for opt in OPTION_SERIES:
        sym = opt["symbol"]
        row = session.execute(
            text("SELECT id FROM option_series WHERE occ_symbol = :occ"),
            {"occ": opt["occ_symbol"]},
        ).fetchone()
        if row:
            option_series_ids[opt["occ_symbol"]] = row[0]
        else:
            oid = uuid.uuid4()
            session.execute(
                text(
                    "INSERT INTO option_series "
                    "(id, occ_symbol, underlying_id, put_call, strike_price, expiration_date, lot_size, listed_exchange_id, active) "
                    "VALUES (:id, :occ, :uid, :pc, :sp, :exp, 100, :eid, true)"
                ),
                {
                    "id": oid,
                    "occ": opt["occ_symbol"],
                    "uid": underlying_ids[sym],
                    "pc": opt["put_call"],
                    "sp": opt["strike"],
                    "exp": opt["exp"],
                    "eid": exchange_ids[opt["exch"]],
                },
            )
            option_series_ids[opt["occ_symbol"]] = oid
    session.commit()
    print(f"[seed] Option series: {len(option_series_ids)} upserted")

    for acct in ACCOUNTS:
        row = session.execute(
            text("SELECT id FROM accounts WHERE account_id = :aid"), {"aid": acct["account_id"]}
        ).fetchone()
        if not row:
            session.execute(
                text(
                    "INSERT INTO accounts (id, account_id, account_name, account_type, clearing_firm, active) "
                    "VALUES (:id, :aid, :name, :type, :cf, true)"
                ),
                {
                    "id": uuid.uuid4(),
                    "aid": acct["account_id"],
                    "name": acct["account_name"],
                    "type": acct["account_type"],
                    "cf": acct["clearing_firm"],
                },
            )
    session.commit()
    print(f"[seed] Accounts: {len(ACCOUNTS)} upserted")

    # ── Auto-action rules ─────────────────────────────────────────────────────
    rules_upserted = 0
    for rule in AUTO_ACTION_RULES:
        row = session.execute(
            text("SELECT id FROM auto_action_rules WHERE name = :name"), {"name": rule["name"]}
        ).fetchone()
        if not row:
            session.execute(
                text(
                    "INSERT INTO auto_action_rules "
                    "(id, name, description, expression, action, rejection_reason, is_active, priority) "
                    "VALUES (:id, :name, :description, :expression, :action, :rejection_reason, :is_active, :priority)"
                ),
                {
                    "id": uuid.uuid4(),
                    "name": rule["name"],
                    "description": rule["description"],
                    "expression": rule["expression"],
                    "action": rule["action"],
                    "rejection_reason": rule["rejection_reason"],
                    "is_active": rule["is_active"],
                    "priority": rule["priority"],
                },
            )
            rules_upserted += 1
    session.commit()
    print(f"[seed] Auto-action rules: {rules_upserted} inserted ({len(AUTO_ACTION_RULES) - rules_upserted} already existed)")

    return {"exchange_ids": exchange_ids, "option_series": OPTION_SERIES}


def produce_messages(exchange_ids: dict, option_series: list) -> None:
    from confluent_kafka import Producer

    producer = Producer({"bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS})

    today = date.today().strftime("%Y-%m-%d")
    # Two-sided trade data per OCC FIXML spec:
    # (occ_sym, Sym, Exch MIC, Maturity YYYYMMDD, PutCall 0=P/1=C, StrkPx, BuyAcct, SellAcct, Qty, Px)
    series_params = [
        # 15 valid trades — both accounts known
        ("AAPL  261219C00200000", "AAPL", "XCBO", "20261219", "1", "200.0", "ACCT-001", "ACCT-003", 10, "12.50"),
        ("AAPL  261219P00180000", "AAPL", "XCBO", "20261219", "0", "180.0", "ACCT-002", "ACCT-004",  5,  "8.25"),
        ("MSFT  261219C00350000", "MSFT", "XCBO", "20261219", "1", "350.0", "ACCT-001", "ACCT-002", 20, "15.75"),
        ("MSFT  261219P00320000", "MSFT", "XARC", "20261219", "0", "320.0", "ACCT-003", "ACCT-004",  8,  "9.00"),
        ("SPY   261219C00530000", "SPY",  "XPHL", "20261219", "1", "530.0", "ACCT-004", "ACCT-001", 50,  "6.50"),
        ("SPY   261219P00510000", "SPY",  "XPHL", "20261219", "0", "510.0", "ACCT-002", "ACCT-003", 30,  "5.75"),
        ("QQQ   261219C00440000", "QQQ",  "XISE", "20261219", "1", "440.0", "ACCT-001", "ACCT-004", 15,  "7.20"),
        ("QQQ   261219P00420000", "QQQ",  "XISE", "20261219", "0", "420.0", "ACCT-003", "ACCT-002", 10,  "6.80"),
        ("TSLA  261219C00260000", "TSLA", "XBOS", "20261219", "1", "260.0", "ACCT-004", "ACCT-001", 25, "20.00"),
        ("TSLA  261219P00220000", "TSLA", "XBOS", "20261219", "0", "220.0", "ACCT-002", "ACCT-003", 12, "18.50"),
        ("AAPL  261219C00200000", "AAPL", "XCBO", "20261219", "1", "200.0", "ACCT-002", "ACCT-004",  7, "13.00"),
        ("MSFT  261219C00350000", "MSFT", "XCBO", "20261219", "1", "350.0", "ACCT-004", "ACCT-003",  3, "16.25"),
        ("SPY   261219C00530000", "SPY",  "XPHL", "20261219", "1", "530.0", "ACCT-003", "ACCT-001", 40,  "7.10"),
        ("QQQ   261219C00440000", "QQQ",  "XISE", "20261219", "1", "440.0", "ACCT-001", "ACCT-002", 18,  "7.90"),
        ("TSLA  261219C00260000", "TSLA", "XBOS", "20261219", "1", "260.0", "ACCT-002", "ACCT-004",  6, "21.00"),
        # 3 trades with unknown sell-side account (VALIDATION_FAILED — VAL-08)
        ("AAPL  261219C00200000", "AAPL", "XCBO", "20261219", "1", "200.0", "ACCT-001", "UNKNOWN-999",  5, "12.00"),
        ("MSFT  261219C00350000", "MSFT", "XCBO", "20261219", "1", "350.0", "ACCT-002", "UNKNOWN-999",  8, "15.00"),
        ("SPY   261219C00530000", "SPY",  "XPHL", "20261219", "1", "530.0", "ACCT-003", "UNKNOWN-999",  3,  "6.00"),
        # 2 trades with unknown symbol FAKE (VALIDATION_FAILED — VAL-01)
        ("",                      "FAKE", "XCBO", "20261219", "0", "100.0", "ACCT-001", "ACCT-002",  2,  "5.00"),
        ("",                      "FAKE", "XARC", "20261219", "1", "100.0", "ACCT-003", "ACCT-004",  4,  "4.50"),
    ]

    count = 0
    for i, params in enumerate(series_params):
        occ, sym, exch, mat, pc, strk, buy_acct, sell_acct, qty, px = params
        rpt_id = f"SEED-{i+1:04d}-{uuid.uuid4().hex[:8].upper()}"
        xml = _make_fixml(rpt_id, sym, exch, mat, pc, strk, qty, px, today, buy_acct, sell_acct)
        producer.produce(KAFKA_TOPIC, value=xml.encode("utf-8"))
        count += 1
        if count % 5 == 0:
            producer.flush()

    producer.flush()
    print(f"[seed] Produced {count} FIXML messages to topic '{KAFKA_TOPIC}'")
    print(f"         - 15 valid trades (both sides known — should become PENDING_BOOKING)")
    print(f"         - 3 trades with unknown sell-side account UNKNOWN-999 (VALIDATION_FAILED)")
    print(f"         - 2 trades with unknown symbol FAKE (VALIDATION_FAILED)")


def main():
    print(f"[seed] Connecting to database...")
    engine = create_engine(DATABASE_URL)
    with Session(engine) as session:
        refs = seed_db(session)
    print(f"[seed] Producing Kafka messages to {KAFKA_BOOTSTRAP_SERVERS}...")
    produce_messages(refs["exchange_ids"], refs["option_series"])
    print("[seed] Done.")


if __name__ == "__main__":
    main()
