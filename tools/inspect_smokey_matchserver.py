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

            # GoReSym reads Go's pclntab/moduledata and can recover names from
            # stripped binaries where the ELF symbol table has been removed.
            goresym_report = {"available": False}
            try:
                attempts = []
                gr = None
                for extra in ([], ["-v", "go1.27.0"]):
                    gr = subprocess.run(
                        ["GoReSym", *extra, "-p", "-t", "-strings", str(binary)],
                        capture_output=True, text=True, timeout=300,
                    )
                    attempts.append({
                        "args": extra,
                        "returncode": gr.returncode,
                        "stdout": gr.stdout[:20_000],
                        "stderr": gr.stderr[:20_000],
                    })
                    if gr.returncode == 0:
                        break
                goresym_report = {
                    "available": True,
                    "returncode": gr.returncode,
                    "attempts": attempts,
                }
                if gr.returncode == 0:
                    parsed = json.loads(gr.stdout)
                    funcs = parsed.get("UserFunctions", [])
                    types = parsed.get("Types", [])
                    strings = parsed.get("Strings", [])
                    files = parsed.get("Files", [])
                    goresym_report.update({
                        "version": parsed.get("Version"),
                        "arch": parsed.get("Arch"),
                        "os": parsed.get("OS"),
                        "pclntab": parsed.get("TabMeta"),
                        "user_function_count": len(funcs),
                        "match_functions": [
                            f for f in funcs
                            if INTERESTING.search(
                                str(f.get("FullName", "")) + " " +
                                str(f.get("PackageName", ""))
                            )
                        ][:3000],
                        "match_types": [
                            t for t in types
                            if INTERESTING.search(str(t.get("Name", "")))
                        ][:500],
                        "match_source_files": [
                            f for f in files
                            if "libmadoka/match-server" in str(f)
                        ][:500],
                        "match_strings": [
                            s for s in strings
                            if INTERESTING.search(str(s.get("Value", s)))
                        ][:500],
                    })
            except FileNotFoundError:
                goresym_report = {"available": False, "error": "GoReSym executable not found"}
            except Exception as exc:
                goresym_report = {"available": True, "error": type(exc).__name__ + ": " + str(exc)}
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
                "goresym": goresym_report,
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
