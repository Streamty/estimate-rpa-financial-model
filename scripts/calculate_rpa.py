#!/usr/bin/env python3
"""Calculate an RPA financial model from normalized JSON input."""

from __future__ import annotations

import argparse
import json
import math
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


SEGMENTS = ("paid", "nonpaid")


def fail(message: str) -> None:
    raise ValueError(message)


def number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        fail(f"{name} must be a number")
    value = float(value)
    if not math.isfinite(value):
        fail(f"{name} must be finite")
    return value


def nonnegative(value: Any, name: str) -> float:
    value = number(value, name)
    if value < 0:
        fail(f"{name} must be non-negative")
    return value


def normalize_order(order: Any, index: int) -> tuple[str, str, float]:
    if not isinstance(order, dict):
        fail(f"orders[{index}] must be an object")

    uid = str(order.get("uid", "")).strip()
    if not uid:
        fail(f"orders[{index}].uid is required")

    segment = str(order.get("segment", "")).strip().lower()
    if segment not in SEGMENTS:
        fail(f"orders[{index}].segment must be paid or nonpaid")

    amount = nonnegative(order.get("amount"), f"orders[{index}].amount")
    return uid, segment, amount


def deduplicate_orders(orders: Any) -> tuple[dict[str, list[float]], list[str]]:
    if not isinstance(orders, list):
        fail("orders must be an array")

    unique: dict[str, tuple[str, float]] = {}
    duplicate_uids: list[str] = []

    for index, order in enumerate(orders):
        uid, segment, amount = normalize_order(order, index)
        previous = unique.get(uid)
        if previous is None:
            unique[uid] = (segment, amount)
            continue

        if previous != (segment, amount):
            fail(
                f"UID {uid} has conflicting values: "
                f"{previous[0]}/{previous[1]} vs {segment}/{amount}"
            )
        duplicate_uids.append(uid)

    grouped = {segment: [] for segment in SEGMENTS}
    for segment, amount in unique.values():
        grouped[segment].append(amount)
    return grouped, sorted(set(duplicate_uids))


def rounded(value: float | None, digits: int = 2) -> float | None:
    if value is None:
        return None
    quantum = Decimal(1).scaleb(-digits)
    return float(Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP))


def segment_metrics(
    cost: float,
    denominator: float,
    amounts: list[float],
    renewal_rate: float,
    renewal_price: float,
) -> dict[str, Any]:
    count = len(amounts)
    revenue = sum(amounts)
    renewal_income = count * renewal_rate * renewal_price
    post_revenue = revenue + renewal_income

    if denominator == 0:
        average_cost = conversion_rate = current_rpa = post_rpa = None
    else:
        average_cost = cost / denominator
        conversion_rate = count / denominator
        current_rpa = revenue / denominator
        post_rpa = post_revenue / denominator

    raw = {
        "cost": cost,
        "denominator": denominator,
        "average_cost": average_cost,
        "unique_order_count": count,
        "unique_order_revenue": revenue,
        "conversion_rate": conversion_rate,
        "current_rpa": current_rpa,
        "current_profit": revenue - cost,
        "renewal_rate": renewal_rate,
        "renewal_unit_price": renewal_price,
        "estimated_renewal_income": renewal_income,
        "post_renewal_revenue": post_revenue,
        "post_renewal_rpa": post_rpa,
        "post_renewal_profit": post_revenue - cost,
    }
    display = {
        key: rounded(value, 4 if key == "conversion_rate" else 2)
        if isinstance(value, float)
        else value
        for key, value in raw.items()
    }
    return {"raw": raw, "display": display}


def calculate(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        fail("input must be a JSON object")

    renewal_rate = nonnegative(payload.get("renewal_rate", 0.5), "renewal_rate")
    renewal_price = nonnegative(
        payload.get("renewal_unit_price", 999), "renewal_unit_price"
    )
    if renewal_rate > 1:
        fail("renewal_rate must be between 0 and 1")

    paid_cost = nonnegative(payload.get("paid_cost", 0), "paid_cost")
    nonpaid_cost = nonnegative(payload.get("nonpaid_cost", 0), "nonpaid_cost")
    paid_count = nonnegative(payload.get("paid_example_count"), "paid_example_count")
    nonpaid_count = nonnegative(
        payload.get("nonpaid_example_count"), "nonpaid_example_count"
    )
    overall_count = nonnegative(
        payload.get("overall_example_count", paid_count + nonpaid_count),
        "overall_example_count",
    )

    grouped, duplicate_uids = deduplicate_orders(payload.get("orders", []))
    overall_amounts = grouped["paid"] + grouped["nonpaid"]

    result = {
        "scope": payload.get("scope"),
        "assumptions": {
            "renewal_rate": renewal_rate,
            "renewal_unit_price": renewal_price,
            "overall_denominator": overall_count,
            "paid_denominator": paid_count,
            "nonpaid_denominator": nonpaid_count,
            "duplicate_uids_removed": duplicate_uids,
        },
        "overall": segment_metrics(
            paid_cost + nonpaid_cost,
            overall_count,
            overall_amounts,
            renewal_rate,
            renewal_price,
        ),
        "paid": segment_metrics(
            paid_cost, paid_count, grouped["paid"], renewal_rate, renewal_price
        ),
        "nonpaid": segment_metrics(
            nonpaid_cost,
            nonpaid_count,
            grouped["nonpaid"],
            renewal_rate,
            renewal_price,
        ),
    }
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Input JSON file")
    parser.add_argument("--output", type=Path, help="Optional output JSON file")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        result = calculate(payload)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    text = json.dumps(
        result,
        ensure_ascii=False,
        indent=2 if args.pretty else None,
        separators=None if args.pretty else (",", ":"),
    )
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
