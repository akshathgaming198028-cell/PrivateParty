#!/usr/bin/env python3
"""Extract Go symbol/build metadata from Smokey's embedded native match-server.

Only a compact report is emitted. The APK and native libraries remain unchanged.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import zipfile
from pathlib import Path

INTERESTING = re.compile(
    r"(bot|npc|training|spawn|match|player|udp|settle|result|battle|room)",
    re.IGNORECASE,
)


def run(command: list[str], timeout: int = 120) -> dict:
    try:
        p = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
        return {
            "returncode": p.returncode,
            "stdout": p.stdout[:2_000_000],
            "stderr": p.stderr[:20_000],
        }
    except Exception as exc:
        return {"error": type(exc).__name__ + ": " + str(exc)}


def inspect_apk(apk: Path, workdir: Path) -> list[dict]:
    rows = []
    with zipfile.ZipFile(apk) as z:
        members = [
            n for n in z.namelist()
            if n.endswith("/libmatchserver.so")
            and ("/arm64-v8a/" in n or "/armeabi-v7a/" in n)
        ]
        for member in members:
            abi = "arm64-v8a" if "/arm64-v8a/" in member else "armeabi-v7a"
            outdir = workdir / apk.stem / abi
            outdir.mkdir(parents=True, exist_ok=True)
            binary = outdir / "libmatchserver.so"
            binary.write_bytes(z.read(member))

            buildinfo = run(["go", "version", "-m", str(binary)])
            nm = run(["go", "tool", "nm", str(binary)], timeout=180)

            # Parse Go's .gopclntab with the current Go standard library. This
            # works even when the ELF .symtab has been stripped.
            pclntab_report = {"returncode": None}
            try:
                helper = Path(__file__).resolve().with_name("go_pclntab_dump.go")
                gp = subprocess.run(
                    ["go", "run", str(helper), str(binary)],
                    capture_output=True, text=True, timeout=360,
                )
                pclntab_report = {
                    "returncode": gp.returncode,
                    "stderr": gp.stderr[:20_000],
                }
                if gp.returncode == 0:
                    parsed = json.loads(gp.stdout)
                    pclntab_report.update(parsed)
            except Exception as exc:
                pclntab_report = {"error": type(exc).__name__ + ": " + str(exc)}
            symbols = []
            if nm.get("returncode") == 0:
                for line in nm.get("stdout", "").splitlines():
                    parts = line.split(None, 2)
                    if len(parts) == 3 and INTERESTING.search(parts[2]):
                        symbols.append({
                            "address": parts[0],
                            "kind": parts[1],
                            "name": parts[2][:400],
                        })
                        if len(symbols) >= 2500:
                            break

            objdump = None
            named = [
                s["name"] for s in symbols
                if re.search(r"(bot|npc|training|spawn)", s["name"], re.I)
            ][:20]
            if named:
                # Restrict disassembly to bot/training/spawn-related functions.
                pattern = "|".join(re.escape(name) for name in named)
                objdump = run(
                    ["go", "tool", "objdump", "-s", pattern, str(binary)],
                    timeout=180,
                )
                if "stdout" in objdump:
                    objdump["stdout"] = objdump["stdout"][:350_000]

            rows.append({
                "apk": apk.name,
                "abi": abi,
                "archive_member": member,
                "binary_bytes": binary.stat().st_size,
                "go_build_info": buildinfo,
                "go_tool_nm": {
                    "returncode": nm.get("returncode"),
                    "stderr": nm.get("stderr", ""),
                    "matched_symbols": symbols,
                },
                "go_pclntab": pclntab_report,
                "selected_objdump": objdump,
            })
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apk", type=Path, action="append", required=True)
    ap.add_argument("--workdir", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    report = {
        "purpose": "Identify Smokey's Go match-server functions relevant to bots, spawning, training and match settlement for a version-aware 1.39 conversion review.",
        "note": "This is static reference analysis only; no 1.70 protocol IDs or code are copied into the 1.39 runtime.",
        "binaries": [],
    }
    for apk in args.apk:
        report["binaries"].extend(inspect_apk(apk, args.workdir))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for row in report["binaries"]:
        print(
            row["apk"], row["abi"], row["binary_bytes"],
            "matched_symbols", len(row["go_tool_nm"]["matched_symbols"]),
            "nm_rc", row["go_tool_nm"]["returncode"],
        )


if __name__ == "__main__":
    main()
