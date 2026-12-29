#!/usr/bin/env python3
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory_139_pcap_modes import header, read_pcap


class CaptureInventoryTests(unittest.TestCase):
    def test_udp_command_header_and_length_validation(self):
        # send_option 0 uses the 8-byte non-reliable header.
        packet = bytearray(b"\\x6c\\x00\\x00\\x64\\x00\\x00\\x00\\x00")
        self.assertEqual(header(bytes(packet)), 100)
        self.assertIsNone(header(bytes(packet) + b"x"))

    def test_reads_raw_ipv4_udp_pcap(self):
        payload = b"sample"
        udp = struct.pack("!HHHH", 1234, 10112, 8 + len(payload), 0) + payload
        ip = bytearray(20)
        ip[0] = 0x45
        ip[2:4] = struct.pack("!H", 20 + len(udp))
        ip[8] = 64
        ip[9] = 17
        ip[12:16] = bytes([10, 0, 0, 1])
        ip[16:20] = bytes([10, 0, 0, 2])
        frame = bytes(ip) + udp
        global_header = bytes.fromhex("d4c3b2a1") + struct.pack("<HHIIII", 2, 4, 0, 0, 65535, 101)
        record = struct.pack("<IIII", 1, 0, len(frame), len(frame)) + frame
        packets = read_pcap(global_header + record)
        self.assertEqual(len(packets), 1)
        self.assertEqual(packets[0][1], 1234)
        self.assertEqual(packets[0][3], 10112)
        self.assertEqual(packets[0][4], payload)


if __name__ == "__main__":
    unittest.main()
