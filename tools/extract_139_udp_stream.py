#!/usr/bin/env python3
"""Extract the two captured 1.39 UDP match stages into a compact Python module."""
from __future__ import annotations

import argparse
import base64
import collections
import hashlib
import json
import socket
import struct
import zipfile
import zlib
from pathlib import Path


SERVER_PORT = 10112
DEFAULT_PCAP = "SENT 1.39 waitin island and modes fix.pcap"


def read_udp_packets(pcap_data: bytes):
    magic = pcap_data[:4]
    if magic == bytes.fromhex("d4c3b2a1"):
        endian = "<"
    elif magic == bytes.fromhex("a1b2c3d4"):
        endian = ">"
    elif magic == bytes.fromhex("4d3cb2a1"):
        endian = "<"
    elif magic == bytes.fromhex("a1b23c4d"):
        endian = ">"
    else:
        raise ValueError("unsupported PCAP magic")
    _, _, _, _, _, linktype = struct.unpack(endian + "HHIIII", pcap_data[4:24])
    if linktype not in (1, 101):
        raise ValueError("unsupported PCAP link type %d" % linktype)

    packets = []
    pos = 24
    while pos + 16 <= len(pcap_data):
        sec, usec, included, _ = struct.unpack(endian + "IIII", pcap_data[pos:pos + 16])
        pos += 16
        frame = pcap_data[pos:pos + included]
        pos += included
        if len(frame) != included:
            raise ValueError("truncated PCAP packet")
        if linktype == 1:
            if len(frame) < 14 or int.from_bytes(frame[12:14], "big") != 0x0800:
                continue
            frame = frame[14:]
        if len(frame) < 20 or frame[0] >> 4 != 4:
            continue
        ihl = (frame[0] & 0x0f) * 4
        if frame[9] != 17 or len(frame) < ihl + 8:
            continue
        if int.from_bytes(frame[6:8], "big") & 0x1fff:
            continue
        src = socket.inet_ntoa(frame[12:16])
        dst = socket.inet_ntoa(frame[16:20])
        sport, dport, udp_len, _ = struct.unpack("!HHHH", frame[ihl:ihl + 8])
        payload = frame[ihl + 8:ihl + udp_len]
        if len(payload) != udp_len - 8:
            continue
        packets.append((sec + usec / 1_000_000.0, src, sport, dst, dport, payload))
    return packets


def parse_header(packet: bytes):
    if len(packet) < 8 or packet[0] != 0x6c:
        return None
    send_option = packet[2]
    header_size = 12 if send_option in (1, 2, 5) else 8
    if len(packet) < header_size:
        return None
    cmd = int.from_bytes(packet[3:5], "little")
    flags = packet[9] if header_size == 12 else packet[5]
    payload_len = (
        int.from_bytes(packet[10:12], "little")
        if header_size == 12
        else int.from_bytes(packet[6:8], "little")
    )
    if header_size + payload_len != len(packet):
        return None
    return send_option, cmd, flags, payload_len, header_size


def crc7(data: bytes) -> int:
    crc = 0
    for byte in data:
        for bit_position in range(7, -1, -1):
            bit = (byte >> bit_position) & 1
            top = (crc >> 6) & 1
            crc = (crc << 1) & 0x7f
            if top ^ bit:
                crc ^= 0x09
    return crc


def encode_stream(items):
    raw = bytearray()
    for delta_ms, packet in items:
        if len(packet) > 65535:
            raise ValueError("UDP packet too large for stream record")
        raw.extend(struct.pack("<IH", max(0, delta_ms), len(packet)))
        raw.extend(packet)
    return base64.b64encode(zlib.compress(bytes(raw), 9)).decode("ascii")


def extract(pcap_data: bytes):
    packets = read_udp_packets(pcap_data)
    requests = []
    for ts, src, sport, dst, dport, payload in packets:
        if dport != SERVER_PORT:
            continue
        header = parse_header(payload)
        if header and header[1] == 100 and len(payload) in (780, 868):
            requests.append((ts, src, sport, dst, dport, payload, header))
    waiting = next((r for r in requests if len(r[5]) == 780), None)
    battle = next((r for r in requests if len(r[5]) == 868), None)
    if not waiting or not battle:
        raise ValueError("could not locate both 780-byte and 868-byte cmd=100 requests")
    if waiting[1] != battle[1] or waiting[3] != battle[3]:
        raise ValueError("waiting and battle sessions do not belong to the same client")

    client_ip = waiting[1]
    server_ip = waiting[3]
    wait_port = waiting[2]
    battle_port = battle[2]

    def find_hello_welcome(port, request_time):
        hellos = [
            p for p in packets
            if p[1] == client_ip and p[2] == port and p[4] == SERVER_PORT
            and p[0] < request_time and len(p[5]) == 28
            and parse_header(p[5]) and parse_header(p[5])[1] == 1
        ]
        welcomes = [
            p for p in packets
            if p[1] == server_ip and p[2] == SERVER_PORT and p[3] == client_ip
            and p[4] == port and p[0] < request_time and len(p[5]) == 40
            and parse_header(p[5]) and parse_header(p[5])[1] == 1
        ]
        if not hellos or not welcomes:
            raise ValueError("missing HELLO/WELCOME for client UDP port %d" % port)
        welcome = welcomes[-1][5]
        if crc7(welcome[2:]) != welcome[1]:
            raise ValueError("captured WELCOME CRC7 mismatch")
        return hellos[-1][0], welcome

    wait_hello_time, wait_welcome = find_hello_welcome(wait_port, waiting[0])
    battle_hello_time, battle_welcome = find_hello_welcome(battle_port, battle[0])
    if battle_hello_time <= wait_hello_time:
        raise ValueError("battle connection did not follow waiting connection")

    def capture_stream(port, start, end):
        items = []
        for ts, src, sport, dst, dport, payload in packets:
            if not (src == server_ip and sport == SERVER_PORT and dst == client_ip and dport == port):
                continue
            if not (start <= ts < end):
                continue
            header = parse_header(payload)
            if not header:
                continue
            _, cmd, _, payload_len, _ = header
            # Heartbeat echoes are generated dynamically by the embedded server.
            if cmd == 2 and payload_len == 4:
                continue
            if crc7(payload[2:]) != payload[1]:
                raise ValueError("captured UDP CRC7 mismatch in stream")
            items.append((round((ts - start) * 1000), payload))
        return items

    wait_stream = capture_stream(wait_port, waiting[0], battle_hello_time)
    end_time = max(p[0] for p in packets) + 0.001
    battle_stream = capture_stream(battle_port, battle[0], end_time)
    if not wait_stream or not battle_stream:
        raise ValueError("one of the captured match streams is empty")

    wait_commands = [parse_header(p)[1] for _, p in wait_stream]
    battle_commands = [parse_header(p)[1] for _, p in battle_stream]
    required_wait = {100, 101, 110, 118, 130, 500, 501}
    required_battle = {100, 101, 118, 130, 500, 501}
    if not required_wait.issubset(set(wait_commands)):
        raise ValueError("waiting stream is missing required match commands")
    if not required_battle.issubset(set(battle_commands)):
        raise ValueError("battle stream is missing required match commands")

    module = "\n".join([
        '"""Generated from the private 1.39 match capture by extract_139_udp_stream.py."""',
        "WAIT_WELCOME_HEX = %r" % wait_welcome.hex(),
        "BATTLE_WELCOME_HEX = %r" % battle_welcome.hex(),
        "WAIT_STREAM_B64 = %r" % encode_stream(wait_stream),
        "BATTLE_STREAM_B64 = %r" % encode_stream(battle_stream),
        "WAIT_STREAM_COUNT = %d" % len(wait_stream),
        "BATTLE_STREAM_COUNT = %d" % len(battle_stream),
        "WAIT_STREAM_DURATION_MS = %d" % max(x[0] for x in wait_stream),
        "BATTLE_STREAM_DURATION_MS = %d" % max(x[0] for x in battle_stream),
        "",
    ])
    def command_summary(stream):
        counts = collections.Counter(parse_header(packet)[1] for _, packet in stream)
        times = collections.defaultdict(list)
        for delta_ms, packet in stream:
            times[parse_header(packet)[1]].append(delta_ms)
        return {
            "command_counts": dict(sorted(counts.items())),
            "first_commands": [parse_header(packet)[1] for _, packet in stream[:40]],
            "last_commands": [parse_header(packet)[1] for _, packet in stream[-40:]],
            "sparse_command_events": {
                str(command): [round(value / 1000.0, 2) for value in values]
                for command, values in sorted(times.items())
                if command not in (2, 3, 100) and counts[command] <= 50
            },
        }

    return module, {
        "waiting_packets": len(wait_stream),
        "battle_packets": len(battle_stream),
        "waiting_duration_ms": max(x[0] for x in wait_stream),
        "battle_duration_ms": max(x[0] for x in battle_stream),
        "waiting_welcome_crc": wait_welcome[1],
        "battle_welcome_crc": battle_welcome[1],
        "waiting": command_summary(wait_stream),
        "battle": command_summary(battle_stream),
        "module_bytes": len(module.encode()),
    }



def extract_direct_pve(pcap_data: bytes):
    """Extract a single direct-start PvE session (no Waiting Island PvP stage)."""
    packets = read_udp_packets(pcap_data)
    requests = []
    for ts, src, sport, dst, dport, payload in packets:
        if dport != SERVER_PORT:
            continue
        header = parse_header(payload)
        if header and header[1] == 100 and len(payload) == 868:
            requests.append((ts, src, sport, dst, dport, payload, header))
    if not requests:
        raise ValueError("could not locate 868-byte direct PvE cmd=100 request")
    request = requests[0]
    request_time, client_ip, client_port, server_ip = request[:4]

    hellos = [
        p for p in packets
        if p[1] == client_ip and p[2] == client_port and p[4] == SERVER_PORT
        and p[0] < request_time and len(p[5]) == 28
        and parse_header(p[5]) and parse_header(p[5])[1] == 1
    ]
    welcomes = [
        p for p in packets
        if p[1] == server_ip and p[2] == SERVER_PORT and p[3] == client_ip
        and p[4] == client_port and p[0] < request_time and len(p[5]) == 40
        and parse_header(p[5]) and parse_header(p[5])[1] == 1
    ]
    if not hellos or not welcomes:
        raise ValueError("missing direct PvE HELLO/WELCOME handshake")
    welcome = welcomes[-1][5]
    if crc7(welcome[2:]) != welcome[1]:
        raise ValueError("direct PvE WELCOME CRC7 mismatch")

    stream = []
    for ts, src, sport, dst, dport, payload in packets:
        if not (src == server_ip and sport == SERVER_PORT and dst == client_ip and dport == client_port):
            continue
        if ts < request_time:
            continue
        header = parse_header(payload)
        if not header:
            continue
        _, cmd, _, payload_len, _ = header
        if cmd == 2 and payload_len == 4:
            continue
        if crc7(payload[2:]) != payload[1]:
            raise ValueError("direct PvE UDP stream CRC7 mismatch")
        stream.append((round((ts - request_time) * 1000), payload))
    if not stream:
        raise ValueError("direct PvE server stream is empty")

    commands = {parse_header(packet)[1] for _, packet in stream}
    required = {100, 101, 118, 130, 500, 501}
    if not required.issubset(commands):
        raise ValueError("direct PvE stream missing required commands: %s" %
                         sorted(required - commands))
    special_timeline = collections.defaultdict(collections.Counter)
    command_times = collections.defaultdict(list)
    command_counts = collections.Counter()
    for delta_ms, packet in stream:
        command = parse_header(packet)[1]
        command_counts[command] += 1
        command_times[command].append(delta_ms)
        if command >= 1000:
            special_timeline[delta_ms // 60000][command] += 1

    module = "\n".join([
        '"""Generated from the private 1.39 direct-start Zombie PvE capture."""',
        "DIRECT_WELCOME_HEX = %r" % welcome.hex(),
        "DIRECT_JOIN_REQUEST_HEX = %r" % request[5].hex(),
        "DIRECT_STREAM_B64 = %r" % encode_stream(stream),
        "DIRECT_STREAM_COUNT = %d" % len(stream),
        "DIRECT_STREAM_DURATION_MS = %d" % max(x[0] for x in stream),
        "",
    ])
    return module, {
        "direct_packets": len(stream),
        "direct_duration_ms": max(x[0] for x in stream),
        "direct_welcome_crc": welcome[1],
        "join_request_bytes": len(request[5]),
        "join_request_sha256": hashlib.sha256(request[5]).hexdigest(),
        "module_bytes": len(module.encode()),
        "commands": sorted(commands),
        "command_counts": dict(sorted(collections.Counter(
            parse_header(packet)[1] for _, packet in stream
        ).items())),
        "first_commands": [parse_header(packet)[1] for _, packet in stream[:20]],
        "last_commands": [parse_header(packet)[1] for _, packet in stream[-40:]],
        "special_command_timeline": [
            {"minute": minute, "counts": dict(sorted(counts.items()))}
            for minute, counts in sorted(special_timeline.items())
        ],
        "sparse_command_events": {
            str(command): [round(value / 1000.0, 2)
                           for value in times]
            for command, times in sorted(command_times.items())
            if command not in (2, 3, 100) and command_counts[command] <= 50
        },
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pcap-zip", required=True, type=Path)
    parser.add_argument("--pcap-name", default=DEFAULT_PCAP)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    with zipfile.ZipFile(args.pcap_zip) as archive:
        pcap_name = next((n for n in archive.namelist() if n.endswith(args.pcap_name)), None)
        if not pcap_name:
            raise SystemExit("required 1.39 PCAP not found in archive")
        module, summary = extract(archive.read(pcap_name))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(module)
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
