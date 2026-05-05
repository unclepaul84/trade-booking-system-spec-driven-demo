"""Produce a single FIXML trade capture report to Kafka for testing."""
from __future__ import annotations

import argparse
import os
import sys
import uuid
from datetime import date


KAFKA_BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_TOPIC = os.environ.get("KAFKA_TOPIC", "trade-inbound")

# OCC put/call FIX encoding: C=1, P=0
_PUT_CALL = {"C": "1", "P": "0"}
# FIX Side: Buy=1, Sell=2
_SIDE = {"Buy": "1", "Sell": "2"}


def build_fixml(
    symbol: str,
    exchange: str,
    put_call: str,
    strike: str,
    maturity: str,
    qty: int,
    price: str,
    trade_date: str,
    side: str,
    account: str,
    rpt_id: str,
    exec_id: str,
) -> str:
    pc_num = _PUT_CALL[put_call.upper()]
    side_num = _SIDE[side.capitalize()]
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
  <TrdCaptRpt RptID="{rpt_id}" LastQty="{qty}" LastPx="{price}" TrdDt="{trade_date}" ExecID="{exec_id}">
    <Instrmt Sym="{symbol}" Exch="{exchange}" MMY="{maturity}" PutCall="{pc_num}" StrkPx="{strike}" SecTyp="OPT"/>
    <RptSide Side="{side_num}" Acct="{account}"/>
  </TrdCaptRpt>
</FIXML>"""


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Produce a single FIXML trade capture report to Kafka."
    )
    parser.add_argument("--symbol", required=True, help="Underlying symbol, e.g. AAPL")
    parser.add_argument("--exchange", required=True, help="Exchange MIC, e.g. XCBO")
    parser.add_argument("--put-call", required=True, choices=["C", "P"], help="C or P")
    parser.add_argument("--strike", required=True, help="Strike price, e.g. 200.0")
    parser.add_argument("--maturity", required=True, help="Maturity YYYYMMDD, e.g. 20261219")
    parser.add_argument("--account", required=True, help="Account reference, e.g. ACCT-001")
    parser.add_argument("--side", required=True, choices=["Buy", "Sell"])
    parser.add_argument("--qty", required=True, type=int, help="Quantity (contracts)")
    parser.add_argument("--price", required=True, help="Price per contract, e.g. 12.50")
    parser.add_argument("--trade-date", default=date.today().isoformat(), help="Trade date YYYY-MM-DD (default: today)")
    parser.add_argument("--topic", default=KAFKA_TOPIC, help=f"Kafka topic (default: {KAFKA_TOPIC})")
    parser.add_argument("--rpt-id", default=None, help="Custom RptID (auto-generated if omitted)")

    args = parser.parse_args()

    rpt_id = args.rpt_id or f"MANUAL-{uuid.uuid4().hex[:12].upper()}"
    exec_id = f"EXEC-{rpt_id}"

    xml = build_fixml(
        symbol=args.symbol,
        exchange=args.exchange,
        put_call=args.put_call,
        strike=args.strike,
        maturity=args.maturity,
        qty=args.qty,
        price=args.price,
        trade_date=args.trade_date,
        side=args.side,
        account=args.account,
        rpt_id=rpt_id,
        exec_id=exec_id,
    )

    try:
        from confluent_kafka import Producer
    except ImportError:
        print("ERROR: confluent-kafka not installed. Run: pip install confluent-kafka", file=sys.stderr)
        sys.exit(1)

    producer = Producer({"bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS})

    delivery_result: dict = {}

    def _on_delivery(err, msg):
        if err:
            delivery_result["error"] = str(err)
        else:
            delivery_result["offset"] = msg.offset()
            delivery_result["partition"] = msg.partition()

    producer.produce(args.topic, value=xml.encode("utf-8"), callback=_on_delivery)
    producer.flush()

    if "error" in delivery_result:
        print(f"ERROR: delivery failed — {delivery_result['error']}", file=sys.stderr)
        sys.exit(1)

    print(f"Produced to topic='{args.topic}' partition={delivery_result.get('partition')} offset={delivery_result.get('offset')}")
    print(f"RptID: {rpt_id}")
    print(f"\nFIXML:\n{xml}")


if __name__ == "__main__":
    main()
