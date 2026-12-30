import unittest

from tools.unet_139_wire import (
    decode_owner_message_body,
    decode_packed_uint32,
    encode_owner_message_body,
    encode_packed_uint32,
)


class PackedUInt32Tests(unittest.TestCase):
    def test_known_wire_vectors(self):
        vectors = {
            0x00: "00",
            0xF0: "f0",
            0xF1: "f101",
            0x8EF: "f8ff",
            0x8F0: "f90000",
            0x18EF: "f9ff0f",
            0x18F0: "faf01800",
            0xFFFFFF: "faffffff",
            0x1000000: "fb00000001",
            0xFFFFFFFF: "fbffffffff",
        }
        for value, expected_hex in vectors.items():
            with self.subTest(value=hex(value)):
                encoded = encode_packed_uint32(value)
                self.assertEqual(encoded.hex(), expected_hex)
                decoded, end = decode_packed_uint32(encoded)
                self.assertEqual(decoded, value)
                self.assertEqual(end, len(encoded))

    def test_owner_message_body_known_vector(self):
        self.assertEqual(encode_owner_message_body(1, 0).hex(), "0100")
        self.assertEqual(decode_owner_message_body(bytes.fromhex("0100")), (1, 0))

    def test_owner_message_negative_controller_id(self):
        body = encode_owner_message_body(0x8F0, -1)
        self.assertEqual(body.hex(), "f90000fbffffffff")
        self.assertEqual(decode_owner_message_body(body), (0x8F0, -1))

    def test_truncated_packed_value_rejected(self):
        for payload in (b"\xf1", b"\xf9\x00", b"\xfa\x00\x00", b"\xfb\x00\x00\x00"):
            with self.subTest(payload=payload.hex()):
                with self.assertRaises(ValueError):
                    decode_packed_uint32(payload)

    def test_trailing_owner_bytes_rejected(self):
        with self.assertRaises(ValueError):
            decode_owner_message_body(bytes.fromhex("010000"))


if __name__ == "__main__":
    unittest.main()
