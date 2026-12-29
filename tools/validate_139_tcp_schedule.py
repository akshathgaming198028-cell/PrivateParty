#!/usr/bin/env python3
import importlib.util
import json
import sys
from pathlib import Path

module_path, summary_path = map(Path, sys.argv[1:3])
spec = importlib.util.spec_from_file_location("mode_tcp_schedule", module_path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
summary = json.loads(summary_path.read_text())
assert set(module.MODE_TCP_SCHEDULES) == {1, 15, 101}
by_mode = {row["mode_value"]: row for row in summary}
expected = {1: (14000, 17000, 777), 15: (70000, 76000, 772), 101: (70000, 76000, 775)}
for mode, (lo, hi, notification_size) in expected.items():
    row = by_mode[mode]
    assert lo <= row["notification_delay_ms"] <= hi, (mode, row["notification_delay_ms"])
    assert row["notification_bytes"] == notification_size, (mode, row["notification_bytes"])
    schedule = module.MODE_TCP_SCHEDULES[mode]
    assert schedule and all(isinstance(delay, int) and isinstance(frame, bytes)
                            for delay, frame in schedule)
    assert all(frame != b"\\x02" for _, frame in schedule)
print("Validated three mode-specific timed TCP schedules; opaque frames were not printed.")
