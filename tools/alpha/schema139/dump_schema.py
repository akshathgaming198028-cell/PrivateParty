"""Decode the official 1.39 protobuf replies from a relay capture into field-number schemas.

Usage: dump_schema.py <capture_dir> <out.json>
Reads srv_capture.log (request path per index) and alpha_resp_NNN.bin (official reply bytes).
Output: {path: {"replies": N, "fields": {field: {"wire": ..., "examples": [...]}}}}
"""
import json, os, re, sys

def varint(b, p):
    r = s = 0
    while True:
        c = b[p]; p += 1
        r |= (c & 0x7f) << s; s += 7
        if c < 0x80:
            return r, p

def fields(b):
    out = []
    p = 0
    while p < len(b):
        k, p = varint(b, p)
        f, t = k >> 3, k & 7
        if t == 0:
            v, p = varint(b, p); out.append((f, 'varint', v))
        elif t == 2:
            l, p = varint(b, p); v = b[p:p + l]; p += l
            if l and all(32 <= c < 127 for c in v):
                out.append((f, 'string', v.decode('ascii')))
            else:
                out.append((f, 'bytes', v))
        elif t == 5:
            out.append((f, 'fixed32', b[p:p + 4].hex())); p += 4
        elif t == 1:
            out.append((f, 'fixed64', b[p:p + 8].hex())); p += 8
        else:
            break
    return out

cap, outp = sys.argv[1:3]
log = open(os.path.join(cap, 'srv_capture.log'), encoding='utf-8', errors='replace').read()
reqpath = {}
for m in re.finditer(r'#(\d+) (GET|POST) (\S+) body_len=', log):
    reqpath[m.group(1)] = m.group(3).split('?', 1)[0]
schema = {}
for m in re.finditer(r'#(\d+) -> (\d+) (\S+) len=(\d+)', log):
    idx, status, ctype, length = m.group(1), int(m.group(2)), m.group(3), int(m.group(4))
    path = reqpath.get(idx)
    f = os.path.join(cap, 'alpha_resp_%03d.bin' % int(idx))
    if path is None or status != 200 or length == 0 or not os.path.exists(f):
        continue
    body = open(f, 'rb').read()
    if 'protobuf' not in ctype and 'octet' not in ctype:
        continue
    ent = schema.setdefault(path, {'replies': 0, 'fields': {}})
    ent['replies'] += 1
    for num, wire, val in fields(body):
        slot = ent['fields'].setdefault(str(num), {'wire': wire, 'examples': []})
        if len(slot['examples']) < 2:
            slot['examples'].append(val if not isinstance(val, bytes) else '<%d bytes>' % len(val))
json.dump(schema, open(outp, 'w'), indent=1, ensure_ascii=False)
print('paths with protobuf replies:', len(schema))
