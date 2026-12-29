#!/usr/bin/env python3
"""Inventory the HTTP response table embedded in the Barbosa 1.39 base APK.

The report contains paths, methods, lengths, hashes and JSON key names only.
It never emits response bodies, bearer tokens, refresh tokens, or identifiers.
"""
import argparse
import base64
import ast
import base64
import collections
import hashlib
import io
import json
import re
import zipfile
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs" / "server"))
from matchmaking_protocol import parse_fields

APP_IMY = "assets/chaquopy/app.imy"
LOCAL_CONFIG = "assets/localConfig.json"
LOCAL_CONFIG_KEYS = ("skipVersionCheck", "skipResourceDownload", "legacyGuest", "debugSkipRoomCheck", "testIAPBundleAllPurchasable", "serverUrl", "CDNAddr", "verAddr", "BillboardDesc")


def safe_proto_shape(data, depth=0):
    try:
        fields = parse_fields(data)
    except Exception:
        return None
    result = []
    for number, wire, value in fields:
        if wire == 0:
            shown = value if value <= 1000 else "<large-varint>"
        elif wire == 2:
            endpoint = None
            try:
                text_value = value.decode("utf-8")
                if text_value.isprintable() and re.match(r"^\d{1,3}(?:\.\d{1,3}){3}:\d{1,5}$", text_value):
                    endpoint = text_value
            except Exception:
                pass
            if endpoint:
                shown = {"endpoint": endpoint}
            elif depth < 2 and len(value) <= 256:
                nested = safe_proto_shape(value, depth + 1)
                shown = {"bytes": len(value), "nested": nested} if nested else {"bytes": len(value)}
            else:
                shown = {"bytes": len(value)}
        else:
            shown = {"bytes": len(value)}
        result.append({"field": number, "wire": wire, "value": shown})
    return result


def jwt_time_summary(token):
    """Return only JWT time claims; never return token text or identity claims."""
    if not isinstance(token, str):
        return {"format": "not-a-string"}
    parts = token.split(".")
    if len(parts) != 3:
        return {"format": "not-three-part-jwt"}
    try:
        payload_part = parts[1]
        payload_part += "=" * ((4 - len(payload_part) % 4) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_part).decode("utf-8"))
        if not isinstance(payload, dict):
            return {"format": "invalid-payload"}
        times = {key: int(payload[key]) for key in ("iat", "nbf", "exp")
                 if isinstance(payload.get(key), (int, float))}
        if "iat" in times and "exp" in times:
            times["lifetime_seconds"] = times["exp"] - times["iat"]
        return {"format": "jwt", **times}
    except Exception:
        return {"format": "unreadable-jwt-payload"}


def summarize_body(body, path=None):
    result = {
        "body_bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "looks_json": body.lstrip().startswith((b"{", b"[")),
    }
    try:
        value = json.loads(body.decode("utf-8"))
        if isinstance(value, dict):
            result["json_keys"] = sorted(value.keys())
            for key in ("expires_in", "expiry_time", "refresh_expiry_time", "create_time"):
                if isinstance(value.get(key), (int, float)):
                    result[key] = int(value[key])
            if path == "/oauth/guest/token/grant":
                result["jwt_time_claims"] = {
                    key: jwt_time_summary(value[key])
                    for key in ("access_token", "refresh_token")
                    if key in value
                }
    except Exception:
        shape = safe_proto_shape(body)
        if shape:
            result["protobuf_shape"] = shape
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apk", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    local_config = {"present": False}
    resource_inventory = {}
    with zipfile.ZipFile(args.apk) as apk:
        archive_names = apk.namelist()
        top_level = collections.Counter(name.split("/", 1)[0] for name in archive_names)
        keywords = ("assetbundle", "abhotupdates", "expansion", "resource", "streamingassets", "obb", "hotupdate", "sbt", "download")
        resource_matches = [name for name in archive_names if any(word in name.lower() for word in keywords)]
        resource_inventory = {
            "archive_entry_count": len(archive_names),
            "top_level_entry_counts": dict(sorted(top_level.items())),
            "resource_keyword_match_count": len(resource_matches),
            "resource_keyword_match_sample": resource_matches[:250],
        }
        if LOCAL_CONFIG in archive_names:
            try:
                config = json.loads(apk.read(LOCAL_CONFIG).decode("utf-8"))
                local_config = {"present": True, "values": {k: config.get(k) for k in LOCAL_CONFIG_KEYS if k in config}}
            except Exception:
                local_config = {"present": True, "parse": "invalid-json"}
        if APP_IMY not in apk.namelist():
            raise ValueError("base APK does not contain app.imy")
        with zipfile.ZipFile(io.BytesIO(apk.read(APP_IMY))) as app:
            source = app.read("replies_data.py").decode("utf-8")

    tree = ast.parse(source, filename="embedded/replies_data.py")
    literals = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in ("DATA", "LOGIN_DATA_B64"):
                    literals[target.id] = ast.literal_eval(node.value)
    data = literals["DATA"]
    by_path = collections.defaultdict(list)
    entries = []
    for key, value in data.items():
        if " " not in key:
            continue
        method, path = key.split(" ", 1)
        body = base64.b64decode(value["b64"])
        summary = summarize_body(body, path)
        row = {"method": method, "path": path, **summary}
        entries.append(row)
        by_path[path].append(row)

    collisions = []
    for path, variants in sorted(by_path.items()):
        hashes = {v["sha256"] for v in variants}
        if len(variants) > 1:
            collisions.append({
                "path": path,
                "methods": [v["method"] for v in variants],
                "variant_count": len(variants),
                "different_bodies": len(hashes) > 1,
                "body_hashes": sorted(hashes),
            })

    login_data = {}
    encoded = literals.get("LOGIN_DATA_B64")
    if encoded:
        try:
            raw = base64.b64decode(encoded)
            obj = json.loads(raw.decode("utf-8"))
            if isinstance(obj, dict):
                login_data = {
                    "json_keys": sorted(obj.keys()),
                    **{k: int(obj[k]) for k in
                       ("expires_in", "expiry_time", "refresh_expiry_time", "create_time")
                       if isinstance(obj.get(k), (int, float))}
                }
        except Exception:
            raw = base64.b64decode(encoded)
            login_data = {
                "body_bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "protobuf_shape": safe_proto_shape(raw),
            }

    report = {
        "total_method_path_entries": len(entries),
        "unique_paths": len(by_path),
        "entries": entries,
        "duplicate_paths": collisions,
        "different_body_collisions": sum(x["different_bodies"] for x in collisions),
        "embedded_login_data": login_data,
        "local_config": local_config,
        "resource_asset_inventory": resource_inventory,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "total_entries": len(entries),
        "unique_paths": len(by_path),
        "duplicate_paths": len(collisions),
        "different_body_collisions": report["different_body_collisions"],
        "login_data": login_data,
        "local_config": local_config,
        "resource_asset_inventory": resource_inventory,
    }, indent=2))


if __name__ == "__main__":
    main()
