import unittest

from analyze_139_aux_tcp import parse_aux_frames


class AuxTcpCaptureTests(unittest.TestCase):
    def test_client_keepalive_and_initial_hello_are_separated(self):
        hello = b"\\x01\\x01" + (553).to_bytes(4, "big") + b"x" * 553
        stream = b"\\x02\\x01" + hello
        events = parse_aux_frames(stream, lambda offset: offset / 1000.0, "client")
        self.assertEqual([x["kind"] for x in events], ["keepalive_request", "frame"])
        self.assertEqual(events[1]["cmd"], 1)
        self.assertEqual(events[1]["body_bytes"], 553)

    def test_server_single_byte_ack_and_empty_ack_frame_are_distinct(self):
        stream = b"\\x02" + b"\\x02\\x01\\x00\\x00\\x00\\x00"
        events = parse_aux_frames(stream, lambda offset: offset / 1000.0, "server")
        self.assertEqual([x["kind"] for x in events], ["keepalive_ack", "empty_ack_frame"])
        self.assertEqual(events[1]["frame_bytes"], 6)


if __name__ == "__main__":
    unittest.main()
