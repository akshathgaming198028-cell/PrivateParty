#!/usr/bin/env python3
"""Audit that the integrated 1.39 APK preserves the Barbosa client payload.

The OGs release is used only as a byte-for-byte comparison reference. The
build139 APK remains the candidate foundation for subsequent modifications.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import zipfile
from pathlib import Path

IGNORED_BASE_PATHS = {
    "AndroidManifest.xml",  # apktool/aapt2 rebuild
    "resources.arsc",       # apktool/aapt2 rebuild
}


def sha256_stream(stream) -> str:
    digest = hashlib.sha256()
    while True:
        block = stream.read(1024 * 1024)
        if not block:
            break
        digest.update(block)
    return digest.hexdigest()


def file_sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return sha256_stream(handle)


def ignored(path: str) -> bool:
    return (
        path in IGNORED_BASE_PATHS
        or path.startswith("META-INF/")
        or path.startswith("res/")  # aapt2 resource-table rebuild renames compiled resource entries
        or path in {"classes4.dex", "classes5.dex", "assets/localConfig.json",
                    "assets/chaquopy/app.imy"}
        or path.startswith("assets/chaquopy/")
        or path.rsplit("/", 1)[-1] in {
            "libchaquopy_java.so", "libcrypto_chaquopy.so",
            "libcrypto_python.so", "libpython3.11.so", "libpython3.so",
            "libsqlite3_chaquopy.so", "libsqlite3_python.so",
            "libssl_chaquopy.so", "libssl_python.so",
        }
    )


def zip_entry_hash(archive: zipfile.ZipFile, name: str) -> str:
    with archive.open(name, "r") as handle:
        return sha256_stream(handle)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True, type=Path,
                        help="BarbosaReferenceOG.apk comparison reference")
    parser.add_argument("--candidate", required=True, type=Path,
                        help="Barbosa139-srv.apk integrated candidate")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    report = {
        "purpose": "Verify that the integrated 1.39 build preserves the Barbosa client payload.",
        "base_file": args.base.name,
        "candidate_file": args.candidate.name,
        "base_sha256": file_sha256(args.base),
        "candidate_sha256": file_sha256(args.candidate),
        "base_size": args.base.stat().st_size,
        "candidate_size": args.candidate.stat().st_size,
        "missing_original_entries": [],
        "changed_original_entries": [],
        "added_candidate_entries": [],
        "ignored_rebuilt_or_injected_entries": [],
        "native_core": [],
        "result": "NOT_CHECKED",
    }

    with zipfile.ZipFile(args.base) as base, zipfile.ZipFile(args.candidate) as candidate:
        base_files = {i.filename for i in base.infolist() if not i.is_dir()}
        candidate_files = {i.filename for i in candidate.infolist() if not i.is_dir()}
        report["base_entry_count"] = len(base_files)
        report["candidate_entry_count"] = len(candidate_files)

        for name in sorted(base_files):
            if ignored(name):
                report["ignored_rebuilt_or_injected_entries"].append(name)
                continue
            if name not in candidate_files:
                report["missing_original_entries"].append(name)
                continue
            if zip_entry_hash(base, name) != zip_entry_hash(candidate, name):
                report["changed_original_entries"].append(name)

        report["added_candidate_entries"] = sorted(
            name for name in candidate_files
            if name not in base_files and not ignored(name)
        )

        native_names = sorted(
            name for name in candidate_files
            if name.endswith("/libil2cpp.so") or name.endswith("global-metadata.dat")
        )
        if not any(name.endswith("/libil2cpp.so") for name in native_names):
            raise RuntimeError("No libil2cpp.so found in candidate APK")
        if not any(name.endswith("global-metadata.dat") for name in native_names):
            raise RuntimeError("No global-metadata.dat found in candidate APK")

        native_dir = args.out / "native"
        native_dir.mkdir(exist_ok=True)
        for name in native_names:
            if name not in base_files:
                raise RuntimeError(f"Native core file was injected, not inherited: {name}")
            base_hash = zip_entry_hash(base, name)
            candidate_hash = zip_entry_hash(candidate, name)
            same = base_hash == candidate_hash
            report["native_core"].append({
                "path": name,
                "base_sha256": base_hash,
                "candidate_sha256": candidate_hash,
                "unchanged": same,
            })
            if not same:
                raise RuntimeError(f"Native core file differs from Barbosa reference: {name}")
            output_name = name.replace("/", "__")
            target = native_dir / output_name
            with candidate.open(name) as src, target.open("wb") as dst:
                while True:
                    block = src.read(1024 * 1024)
                    if not block:
                        break
                    dst.write(block)

    if report["missing_original_entries"] or report["changed_original_entries"]:
        report["result"] = "FAIL"
    else:
        report["result"] = "PASS"

    (args.out / "integrity-report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    summary = [
        f"Result: {report['result']}",
        f"Barbosa reference entries: {report['base_entry_count']}",
        f"Integrated candidate entries: {report['candidate_entry_count']}",
        f"Missing original entries: {len(report['missing_original_entries'])}",
        f"Changed original entries: {len(report['changed_original_entries'])}",
        f"Additional candidate entries: {len(report['added_candidate_entries'])}",
        f"Native core files extracted: {len(report['native_core'])}",
    ]
    (args.out / "SUMMARY.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("\n".join(summary))
    if report["missing_original_entries"]:
        print("Missing:", *report["missing_original_entries"][:30], sep="\n")
    if report["changed_original_entries"]:
        print("Changed:", *report["changed_original_entries"][:30], sep="\n")
    return 0 if report["result"] == "PASS" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"AUDIT ERROR: {exc}", file=sys.stderr)
        raise
