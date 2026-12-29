#!/usr/bin/env python3
"""Emit safe structural summaries of the captured 1.39 gacha catalog and replies."""
import argparse
import base64
import json
from pathlib import Path
import sys

LOTTERY_TYPE_NAMES = {
    0: "Type_NORMAL",
    1: "Type_TURNTABLE",
    2: "Type_ULTRAMATE",
    3: "Type_LEGENDARY",
}

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs" / "server"))
from matchmaking_protocol import parse_fields


def first_varint(fields, number):
    for field, wire, value in fields:
        if field == number and wire == 0:
            return value
    return None


def summarize_gacha_desc(body):
    rows = []
    for number, wire, value in parse_fields(body):
        if number != 1 or wire != 2:
            continue
        fields = parse_fields(value)
        type_field = next(((w, v) for f, w, v in fields if f == 2), None)
        chest_type = None
        if type_field:
            type_wire, type_value = type_field
            if type_wire == 0:
                chest_type = {"wire": 0, "value": type_value}
            elif type_wire == 2:
                try:
                    nested_type = parse_fields(type_value)
                    chest_type = {
                        "wire": 2,
                        "field_numbers": sorted({f for f, _, _ in nested_type}),
                        "varints": {str(f): v for f, w, v in nested_type if w == 0},
                        "lottery_type": (
                            first_varint(nested_type, 45)
                            if first_varint(nested_type, 45) is not None else 0
                        ),
                        "lottery_type_name": LOTTERY_TYPE_NAMES.get(
                            first_varint(nested_type, 45)
                            if first_varint(nested_type, 45) is not None else 0,
                            "unknown",
                        ),
                        "lottery_type_field_present": first_varint(nested_type, 45) is not None,
                        "forge_tab_id": first_varint(nested_type, 46),
                    }
                except Exception:
                    chest_type = {"wire": 2, "parse": "failed"}
        item_fields = [
            parse_fields(v) for f, w, v in fields if f == 3 and w == 2
        ]
        def counts_for(number):
            counts = {}
            for item in item_fields:
                value = first_varint(item, number)
                if value is not None:
                    counts[str(value)] = counts.get(str(value), 0) + 1
            return counts
        rows.append({
            "chest_id": first_varint(fields, 1),
            "chest_type": chest_type,
            "item_record_count": len(item_fields),
            "shown_item_count": sum(1 for item in item_fields if first_varint(item, 2) == 1),
            "item_type_counts": counts_for(5),
            "reward_level_counts": counts_for(7),
            "turntable_props_type_counts": counts_for(8),
            "drop_up_ratio_record_count": sum(
                1 for item in item_fields if any(f == 9 and w == 5 for f, w, _ in item)
            ),
            "extra_reward_record_count": sum(1 for f, w, _ in fields if f == 4 and w == 2),
            "present_fields": sorted({f for f, _, _ in fields}),
        })
    return rows


def summarize_gacha_info(body):
    rows = []
    for number, wire, value in parse_fields(body):
        if number != 1 or wire != 2:
            continue
        fields = parse_fields(value)
        rows.append({
            "chest_id": first_varint(fields, 1),
            "present_fields": sorted({f for f, _, _ in fields}),
        })
    return rows


def _nested_numbers(value):
    try:
        return sorted({f for f, _, _ in parse_fields(value)})
    except Exception:
        return None


def summarize_reply(entry):
    body = base64.b64decode(entry.get("b64", ""))
    try:
        fields = parse_fields(body) if body else []
        return {
            "bytes": len(body),
            "top_level_fields": [
                {
                    "number": number,
                    "wire": wire,
                    "nested_field_numbers": (
                        _nested_numbers(value)
                        if wire == 2 and isinstance(value, bytes) and value
                        and len(value) < 4096 else None
                    ),
                }
                for number, wire, value in fields
            ],
        }
    except Exception:
        return {"bytes": len(body), "parse": "failed"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--replies", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    replies = json.loads(args.replies.read_text(encoding="utf-8"))
    def body_for(key):
        entry = replies.get(key)
        return base64.b64decode(entry.get("b64", "")) if entry else b""

    report = {
        "get_gacha_desc": summarize_gacha_desc(body_for("GET /GetGachaDesc")),
        "get_gacha_info": summarize_gacha_info(body_for("GET /GetGachaInfo")),
        "get_gacha_special_exchange_desc": summarize_reply(
            replies.get("POST /GetGachaSpecialExchangeDesc", {})
        ),
        "purchase_gacha": summarize_reply(replies.get("POST /PurchaseGacha", {})),
        "exchange_gacha_extra_reward": summarize_reply(
            replies.get("POST /ExchangeGachaExtraReward", {})
        ),
        "privacy": "Only catalog chest IDs/types, record counts, field numbers and byte lengths are emitted; no reward item IDs, account values, tokens or payload strings.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "gacha_desc_count": len(report["get_gacha_desc"]),
        "gacha_info_count": len(report["get_gacha_info"]),
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
