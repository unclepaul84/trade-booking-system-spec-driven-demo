"""pytest fixtures for api/tests/"""
import uuid
from datetime import date

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Use SQLite for unit tests (in-memory)
TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
    # Create tables manually since Alembic targets PostgreSQL
    with eng.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS exchanges (
                id TEXT PRIMARY KEY,
                mic TEXT UNIQUE NOT NULL,
                short_name TEXT,
                full_name TEXT,
                active INTEGER NOT NULL DEFAULT 1
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS underlyings (
                id TEXT PRIMARY KEY,
                symbol TEXT UNIQUE NOT NULL,
                description TEXT,
                primary_exchange_id TEXT,
                active INTEGER NOT NULL DEFAULT 1
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS option_series (
                id TEXT PRIMARY KEY,
                occ_symbol TEXT UNIQUE NOT NULL,
                underlying_id TEXT NOT NULL,
                put_call TEXT,
                strike_price REAL,
                expiration_date TEXT,
                lot_size INTEGER DEFAULT 100,
                listed_exchange_id TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS accounts (
                id TEXT PRIMARY KEY,
                account_id TEXT UNIQUE NOT NULL,
                account_name TEXT,
                account_type TEXT,
                clearing_firm TEXT,
                active INTEGER NOT NULL DEFAULT 1
            )
        """))
    return eng


@pytest.fixture
def db_session(engine):
    """Provide a database session pre-populated with one exchange, option series, and account."""
    Session = sessionmaker(bind=engine)
    session = Session()

    exchange_id = str(uuid.uuid4())
    underlying_id = str(uuid.uuid4())
    series_id = str(uuid.uuid4())
    account_id = str(uuid.uuid4())

    # Seed data
    session.execute(text(
        "INSERT OR IGNORE INTO exchanges (id, mic, short_name, active) VALUES (:id, :mic, :sn, 1)"
    ), {"id": exchange_id, "mic": "XCBO", "sn": "CBOE"})

    session.execute(text(
        "INSERT OR IGNORE INTO underlyings (id, symbol, active) VALUES (:id, :sym, 1)"
    ), {"id": underlying_id, "sym": "AAPL"})

    session.execute(text(
        "INSERT OR IGNORE INTO option_series (id, occ_symbol, underlying_id, put_call, strike_price, "
        "expiration_date, listed_exchange_id, active) "
        "VALUES (:id, :occ, :uid, 'C', 200.00, '2026-05-15', :eid, 1)"
    ), {"id": series_id, "occ": "AAPL  260515C00200000", "uid": underlying_id, "eid": exchange_id})

    session.execute(text(
        "INSERT OR IGNORE INTO accounts (id, account_id, account_type, active) VALUES (:id, :acct, 'customer', 1)"
    ), {"id": account_id, "acct": "ACCT-001"})

    session.commit()
    yield session
    session.close()
