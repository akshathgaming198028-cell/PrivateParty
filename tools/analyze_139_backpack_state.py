#!/usr/bin/env python3
"""Summarize 1.39 backpack/loadout structure without exposing inventory IDs or balances."""
import argparse
import base64
import json
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs" / "server"))
from matchmaking_protocol import parse_fields


def first_bytes(fields, number):
    return next((v for f, w, v in fields if f == number and w == 2), None)


def values(fields, number):
    return [v for f, w, v in fields if f == number and w == 0]


def count_packed_varints(data):
    if not isinstance(data, bytes):
        return 0
    count = 0
    pos = 0
    while pos < len(data):
        value = 0
        shift = 0
        while True:
            if pos >= len(data) or shift > 63:
                raise ValueError("invalid packed varint")
            byte = data[pos]
            pos += 1
            value |= (byte & 0x7f) << shift
            if not byte & 0x80:
                break
            shift += 7
        count += 1
    return count



def field_shape_counts(fields):
    """Count wire types and occurrences per field without emitting field values."""
    counts = {}
    for number, wire, value in fields:
        key = str(number)
        row = counts.setdefault(key, {"wire_types": {}, "occurrences": 0})
        row["occurrences"] += 1
        row["wire_types"][str(wire)] = row["wire_types"].get(str(wire), 0) + 1
    return counts


def nested_shape_counts(fields):
    """Summarize nested length-delimited messages by parent field number."""
    nested = {}
    for number, wire, value in fields:
        if wire != 2 or not isinstance(value, bytes) or not value:
            continue
        key = str(number)
        row = nested.setdefault(key, {"messages": 0, "parse_failures": 0, "child_fields": {}})
        row["messages"] += 1
        try:
            child = parse_fields(value)
        except Exception:
            row["parse_failures"] += 1
            continue
        for child_number, child_wire, _ in child:
            child_key = str(child_number)
            child_row = row["child_fields"].setdefault(
                child_key, {"wire_types": {}, "occurrences": 0}
            )
            child_row["occurrences"] += 1
            wire_key = str(child_wire)
            child_row["wire_types"][wire_key] = child_row["wire_types"].get(wire_key, 0) + 1
    return nested

def summarize_backpack(body):
    top = parse_fields(body)
    wallet = first_bytes(top, 1)
    selected = first_bytes(top, 2)
    items = [v for f, w, v in top if f == 3 and w == 2]
    selected_summary = {}
    if selected is not None:
        sf = parse_fields(selected)
        clothes_packed = first_bytes(sf, 3)
        clothes_repeated = values(sf, 3)
        loadouts = [v for f, w, v in sf if f == 4 and w == 2]
        slots_packed = first_bytes(sf, 7)
        shows_packed = first_bytes(sf, 9)
        ranking_packed = first_bytes(sf, 11)
        emotes = first_bytes(sf, 8)
        selected_summary = {
            "field_numbers": sorted({f for f, _, _ in sf}),
            "field_shapes": field_shape_counts(sf),
            "nested_shapes": nested_shape_counts(sf),
            "clothes_count": len(clothes_repeated) + count_packed_varints(clothes_packed),
            "loadout_count": len(loadouts),
            "loadout_field_numbers": (
                sorted({f for f, _, _ in parse_fields(loadouts[0])})
                if loadouts else []
            ),
            "slots_count": len(values(sf, 7)) + count_packed_varints(slots_packed),
            "shows_count": len(values(sf, 9)) + count_packed_varints(shows_packed),
            "ranking_cards_count": len(values(sf, 11)) + count_packed_varints(ranking_packed),
            "emotes_field_numbers": (
                sorted({f for f, _, _ in parse_fields(emotes)})
                if emotes else []
            ),
        }
    item_types = Counter()
    item_subtypes = Counter()
    item_statuses = Counter()
    item_field_shapes = {}
    item_nested_shapes = {}
    for raw in items:
        item = parse_fields(raw)
        for number, shape in field_shape_counts(item).items():
            target = item_field_shapes.setdefault(number, {"wire_types": {}, "occurrences": 0})
            target["occurrences"] += shape["occurrences"]
            for wire, count in shape["wire_types"].items():
                target["wire_types"][wire] = target["wire_types"].get(wire, 0) + count
        for number, shape in nested_shape_counts(item).items():
            target = item_nested_shapes.setdefault(
                number, {"messages": 0, "parse_failures": 0, "child_fields": {}}
            )
            target["messages"] += shape["messages"]
            target["parse_failures"] += shape["parse_failures"]
            for child_number, child_shape in shape["child_fields"].items():
                child = target["child_fields"].setdefault(
                    child_number, {"wire_types": {}, "occurrences": 0}
                )
                child["occurrences"] += child_shape["occurrences"]
                for wire, count in child_shape["wire_types"].items():
                    child["wire_types"][wire] = child["wire_types"].get(wire, 0) + count
        for number, counter in ((8, item_types), (9, item_subtypes), (7, item_statuses)):
            for value in values(item, number):
                counter[str(value)] += 1
    wallet_fields = []
    if wallet is not None:
        wallet_fields = sorted({f for f, _, _ in parse_fields(wallet)})
    return {
        "bytes": len(body),
        "top_level_fields": sorted({f for f, _, _ in top}),
        "wallet_field_numbers": wallet_fields,
        "selected_items": selected_summary,
        "inventory_item_count": len(items),
        "item_type_counts": dict(sorted(item_types.items())),
        "item_subtype_counts": dict(sorted(item_subtypes.items())),
        "item_status_counts": dict(sorted(item_statuses.items())),
        "item_field_shapes": item_field_shapes,
        "item_nested_shapes": item_nested_shapes,
        "privacy": "No item IDs, item quantities, wallet balances, nicknames, account IDs or tokens are emitted.",
    }


def summarize_reply(entry):
    body = base64.b64decode(entry.get("b64", ""))
    try:
        fields = parse_fields(body) if body else []
        nested = {}
        for number, wire, value in fields:
            if wire == 2 and isinstance(value, bytes) and value:
                try:
                    nested[str(number)] = {
                        "field_numbers": sorted({f for f, _, _ in parse_fields(value)}),
                        "wire_types": sorted({w for _, w, _ in parse_fields(value)}),
                    }
                except Exception:
                    nested[str(number)] = {"parse": "failed"}
        return {
            "bytes": len(body),
            "field_numbers": sorted({f for f, _, _ in fields}),
            "wire_types": sorted({w for _, w, _ in fields}),
            "nested": nested,
        }
    except Exception:
        return {"bytes": len(body), "parse": "failed"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--replies", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    replies = json.loads(args.replies.read_text(encoding="utf-8"))
    entry = replies.get("POST /GetBackpack") or replies.get("GET /GetBackpack")
    if not entry:
        raise SystemExit("GetBackpack response not found")
    report = {
        "get_backpack": summarize_backpack(base64.b64decode(entry.get("b64", ""))),
        "choose_loadout": summarize_reply(replies.get("GET /ChooseLoadout", {})),
        "select_profile": summarize_reply(replies.get("POST /SelectProfile", {})),
        "select_collection": summarize_reply(replies.get("POST /SelectCollection", {})),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "inventory_item_count": report["get_backpack"]["inventory_item_count"],
        "item_type_count": len(report["get_backpack"]["item_type_counts"]),
        "loadout_count": report["get_backpack"]["selected_items"].get("loadout_count", 0),
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
