#!/usr/bin/env python3
"""Extract relevant printable login/API string candidates from authorized 1.39 artifacts."""
import argparse
import re
from pathlib import Path

PATTERNS = re.compile(
    r"platform.?register|oauth|major.?login|get.?login.?data|login.?get.?desc|"
    r"client.?version|guest|access.?token|refresh.?token|open.?id|server.?url",
    re.IGNORECASE,
)


def scan(path: Path, label: str):
    data = path.read_bytes()
    found = set()
    for encoding, raw in (("ascii", data), ("utf16le", data)):
        if encoding == "ascii":
            matches = re.finditer(rb"[ -~]{4,}", raw)
            for match in matches:
                value = match.group().decode("ascii", errors="ignore")
                if PATTERNS.search(value):
                    found.add((match.start(), value[:300]))
        else:
            # Extract printable UTF-16LE runs without interpreting arbitrary binary as text.
            matches = re.finditer(rb"(?:[ -~]\\x00){4,}", raw)
            for match in matches:
                value = match.group().decode("utf-16le", errors="ignore")
                if PATTERNS.search(value):
                    found.add((match.start(), value[:300]))
    return [(label, offset, value) for offset, value in sorted(found)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--metadata", type=Path, required=True)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = scan(args.metadata, "global-metadata.dat") + scan(args.binary, "libil2cpp")
    rows.sort(key=lambda row: (row[0], row[1]))
    lines = ["%s +0x%X: %s" % row for row in rows]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\\n".join(lines) + "\\n", encoding="utf-8")
    print("Relevant login/API string candidates:", len(rows))
    for line in lines:
        print(line)


if __name__ == "__main__":
    main()
