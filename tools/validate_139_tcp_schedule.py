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
expected = {1: (14000, 17000, 777), 15: (70000, 76000, 772), 101: (2900, 3100, 775)}
for mode, (lo, hi, notification_size) in expected.items():
    row = by_mode[mode]
    assert lo <= row["notification_delay_ms"] <= hi, (mode, row["notification_delay_ms"])
    assert row["notification_bytes"] == notification_size, (mode, row["notification_bytes"])
    schedule = module.MODE_TCP_SCHEDULES[mode]
    assert schedule and all(isinstance(delay, int) and isinstance(frame, bytes)
                            for delay, frame in schedule)
    assert all(frame != b"\x02" for _, frame in schedule)
    if mode == 101:
        assert sum(frame[0] == 3 for _, frame in schedule) == 2
        assert sum(frame[0] == 8 for _, frame in schedule) == 30
        notification_positions = [i for i, (_, frame) in enumerate(schedule)
                                  if frame[0] == 3 and i > 0]
        assert len(notification_positions) == 1
        assert schedule[notification_positions[0]][0] == 3000
        assert [delay for delay, _ in schedule] == sorted(delay for delay, _ in schedule)
print("Validated three mode-specific schedules; Zombie PvE notification is at 3000ms with all frames retained.")
