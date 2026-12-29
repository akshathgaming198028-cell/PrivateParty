"""Deterministic 1.39 match-mode routing helpers.

This module deliberately does not infer a mode from UDP packet size or source IP.
The caller must supply metadata decoded from the matchmaking-success notification.
"""
from __future__ import annotations

REQUEST_MODE_METADATA = {
    1: (1, 1, 1),
    15: (1, 15, 1),
    101: (6, 101, 1),
}

MODE_BY_METADATA = {
    (1, 1, 1): "classic_br",
    (1, 15, 1): "clash_squad",
    (6, 101, 1): "zombie_pve",
}

def mode_from_metadata(map_id, game_mode, match_mode):
    values = (map_id, game_mode, match_mode)
    if any(isinstance(value, bool) or not isinstance(value, int) for value in values):
        raise ValueError("match metadata must contain integer values")
    mode = MODE_BY_METADATA.get(values)
    if mode is None:
        raise ValueError("unsupported or unverified match metadata: %r" % (values,))
    return mode

def mode_from_request_value(mode_value):
    if isinstance(mode_value, bool) or not isinstance(mode_value, int):
        raise ValueError("client request mode must be an integer")
    metadata = REQUEST_MODE_METADATA.get(mode_value)
    if metadata is None:
        raise ValueError("unsupported or unverified client request mode: %r" % mode_value)
    return mode_from_metadata(*metadata)


def validate_request_notification_mode(mode_value, map_id, game_mode, match_mode):
    expected = REQUEST_MODE_METADATA.get(mode_value)
    actual = (map_id, game_mode, match_mode)
    if expected is None:
        raise ValueError("unsupported or unverified client request mode: %r" % mode_value)
    if actual != expected:
        raise ValueError("client request mode %r conflicts with notification metadata %r" %
                         (mode_value, actual))
    return mode_from_metadata(*actual)


def udp_stage_for_mode(mode, packet_length):
    """Return the verified logical stage for a mode and observed cmd=100 frame size."""
    if isinstance(packet_length, bool) or not isinstance(packet_length, int) or packet_length <= 0:
        raise ValueError("packet_length must be a positive integer")
    if mode == "zombie_pve":
        if packet_length == 868:
            return "direct_pve"
        raise ValueError("unrecognized direct PvE cmd=100 packet length: %d" % packet_length)
    if mode in ("classic_br", "clash_squad"):
        if packet_length == 780:
            return "waiting_island"
        if packet_length == 868:
            return "battle"
        raise ValueError("unrecognized PvP cmd=100 packet length: %d" % packet_length)
    raise ValueError("unknown mode: %r" % (mode,))


class PvpStageTracker:
    """Advance PvP from waiting to battle only after a full waiting replay completes.

    A generation protects a newly queued match from a late completion callback
    belonging to the previous match. The caller supplies a stable client key.
    """
    def __init__(self):
        import threading
        self._lock = threading.Lock()
        self._states = {}

    def begin_match(self, client_key):
        with self._lock:
            generation = self._states.get(client_key, {}).get("generation", 0) + 1
            self._states[client_key] = {
                "generation": generation,
                "stage": "waiting",
            }
            return generation

    def current_stage(self, client_key):
        with self._lock:
            state = self._states.get(client_key)
            if state is None or state["stage"] == "waiting":
                return "waiting"
            return "battle"

    def current_generation(self, client_key):
        with self._lock:
            state = self._states.get(client_key)
            return state["generation"] if state is not None else 0

    def mark_stream_complete(self, client_key, generation, completed_stage):
        if completed_stage not in ("waiting", "battle"):
            return False
        with self._lock:
            state = self._states.get(client_key)
            if state is None or state["generation"] != generation:
                return False
            if completed_stage == "waiting":
                state["stage"] = "battle"
                return True
            state["stage"] = "complete"
            return True
