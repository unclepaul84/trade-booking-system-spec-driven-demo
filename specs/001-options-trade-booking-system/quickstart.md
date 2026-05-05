# Quickstart: US Listed Options Trade Booking System

**Branch**: `001-options-trade-booking-system`
**Date**: 2026-05-04

---

## Prerequisites

- Docker Desktop (or Docker Engine + Docker Compose v2) installed and running
- Ports 3000, 3001, 5432, 9092, 2181 available on localhost

---

## 1. Clone and Start

```bash
git clone https://github.com/unclepaul84/trade-booking-system-spec-driven-demo.git
cd trade-booking-system-spec-driven-demo
cp .env.example .env
docker compose up --build
```

Wait ~60–90 seconds for all services to be healthy. The console will show:
- `migrate` service exits with code 0 (migrations complete)
- `api` service logs `Application startup complete`
- `consumer` service logs `Subscribed to topic: trade-inbound`
- `ui` service logs `Local: http://localhost:3000`

---

## 2. Open the UI

Navigate to [http://localhost:3000](http://localhost:3000) in your browser.

You should see the **Dashboard** with empty trade counts and a **Kafka: Connected** indicator in the header.

---

## 3. Seed Reference Data and Sample Trades

In a new terminal:

```bash
docker compose run --rm api python scripts/seed.py
```

The seed script will:
1. Upsert 6 exchanges (XCBO, XARC, XPHL, XISE, XBOS, XISX)
2. Upsert 5 underlyings (AAPL, MSFT, SPY, QQQ, TSLA)
3. Upsert 10 option series
4. Upsert 4 accounts (2 customer, 1 proprietary, 1 market-maker)
5. Produce 20 FIXML trade messages to Kafka:
   - 15 valid trades → appear as `PENDING_BOOKING`
   - 3 trades with unknown accounts → appear as `VALIDATION_FAILED`
   - 2 trades with unknown symbols → appear as `VALIDATION_FAILED`

After ~5 seconds, refresh the Dashboard. You should see 15 `PENDING_BOOKING` and 5 `VALIDATION_FAILED`.

---

## 4. Explore the UI

### Trades Blotter (`/trades`)
- View all 20 trades
- Filter by status: select `VALIDATION_FAILED` to see the 5 invalid trades
- Click any `PENDING_BOOKING` trade → click **Book** → status changes to `BOOKED`
- Click any `VALIDATION_FAILED` trade → edit the account field → click **Re-validate** → if corrected, status becomes `PENDING_BOOKING`

### Raw Messages (`/messages`)
- See all 20 raw FIXML messages
- Click any message to view the verbatim XML with syntax highlighting
- Filter by `parse_status = parse_error` (none if all seeded messages were well-formed)

### Ref Data
- **Underlyings** (`/ref-data/underlyings`): Add a new underlying (e.g., NVDA)
- **Option Series** (`/ref-data/option-series`): Add a new series for NVDA
- **Exchanges** (`/ref-data/exchanges`): View the 6 pre-seeded exchanges

### Accounts (`/accounts`)
- View the 4 seeded accounts
- Add a new account

### New Trade (`/trades/new`)
- Manually enter a trade using the form dropdowns
- Submit and see it appear in the blotter

---

## 5. Produce a Custom Kafka Trade

Use the seed script's producer utility to send a custom FIXML message:

```bash
docker compose run --rm api python scripts/produce_trade.py \
  --symbol "AAPL  260515C00200000" \
  --account "ACCT-001" \
  --side 1 \
  --qty 5 \
  --price 3.75 \
  --exchange XCBO
```

The trade appears in the blotter within ~5 seconds.

---

## 6. Stop the System

```bash
docker compose down
```

To also remove the database volume (full reset):

```bash
docker compose down -v
```

---

## Service URLs

| Service | URL | Description |
|---|---|---|
| UI | http://localhost:3000 | React-Admin frontend |
| API | http://localhost:3001 | FastAPI backend (REST + WebSocket) |
| API Docs | http://localhost:3001/docs | FastAPI auto-generated Swagger UI |
| PostgreSQL | localhost:5432 | User: `trade_user`, DB: `trade_booking` |
| Kafka | localhost:29092 | External broker address for tools |

---

## Environment Variables (`.env.example`)

```dotenv
# Database
POSTGRES_DB=trade_booking
POSTGRES_USER=trade_user
POSTGRES_PASSWORD=changeme

# API
DATABASE_URL=postgresql+asyncpg://trade_user:changeme@db:5432/trade_booking

# Kafka Consumer
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
KAFKA_TOPIC=trade-inbound
KAFKA_CONSUMER_GROUP=trade-booking-consumer
KAFKA_AUTO_OFFSET_RESET=earliest

# API base URL (for UI)
VITE_API_URL=http://localhost:3001
VITE_WS_URL=ws://localhost:3001/ws
```

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| UI shows "Kafka: Disconnected" on startup | Kafka takes ~30s to be ready; wait and refresh |
| Seed script fails with "broker not available" | Run `docker compose ps` to check kafka and zookeeper are up; retry in 10s |
| 0 trades after seeding | Check consumer logs: `docker compose logs consumer` |
| Migrations fail | Check `docker compose logs migrate`; common cause is DB not yet ready |
| Port conflict | Ensure ports 3000, 3001, 5432, 9092, 2181 are free before starting |
