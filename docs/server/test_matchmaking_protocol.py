#!/usr/bin/env python3
import unittest

from matchmaking_protocol import (
    parse_client_match_start, parse_matchmaking_success,
)


CLASSIC = bytes.fromhex(
    "0301000000630801125f0a010110012001324130393836383034333030413738444641303130313030303030303030303034373030344330303035303030303030303046344336343346313030303030303030003a110a044944433110ffffffffffffffffff014001"
)
CLASH_SQUAD = CLASSIC.replace(bytes.fromhex("1001"), bytes.fromhex("100f"), 1)
