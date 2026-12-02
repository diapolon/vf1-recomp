#!/usr/bin/env python3
"""Convert Virtua Fighter Remix (PC) fighter parts into Model 1 polygon streams, keyed by the
arcade model's polygon address, so the renderer can swap them in (VF_REMIX=file).

usage: remix_pack.py VirtuaFighterRemix.iso vf-maincpu.bin vf-polygons.bin out.m1

Remix part vertices are 16.16 integers stored as floats (x/65536 = arcade units; same axes, same
origin). Each Remix polygon (3 or 4 indices) becomes two Model 1 records (a strip start with no
quad, then the record that emits it), so quads are independent. Flat colour: the part's tex_adr.
File: 'M1RX' | u32 n | n * { u32 arcade_poly_adr | u32 nwords | u32 words[nwords] }
"""
import sys, io, struct, math
import pycdlib

# arcade record offsets of a fighter's models
OFFS = [0x0e,0x12,0x16,0x1a,0x1e,0x26,0x2a,0x32,0x36,0x3a,0x3e,0x42,0x46,0x4a]
# Akira (matched by bounding box, see NOTES): record offset -> Remix part indices
AKIRA = {0x0e:[0], 0x12:[1], 0x16:[2,3], 0x1a:[5], 0x1e:[6], 0x26:[10], 0x2a:[11],
         0x32:[15], 0x36:[18], 0x3a:[19], 0x3e:[20], 0x42:[21], 0x46:[22], 0x4a:[23]}
AKIRA_RECORDS = (0xfd4f99, 0xfd3f6f)

def valid(d, o):
    try:
        nv = struct.unpack_from('>f', d, o)[0]
        if not (3 <= nv <= 300 and nv == int(nv)): return None
        nv = int(nv); p = o + 4 + 12 * nv
        npoly = struct.unpack_from('>f', d, p)[0]
        if not (1 <= npoly <= 600 and npoly == int(npoly)): return None
        npoly = int(npoly); p += 4
        if p + 24 * npoly > len(d): return None
        for i in range(npoly):
            q = p + 24 * i
            m = math.sqrt(sum(x * x for x in struct.unpack_from('>3f', d, q)))
            if not 50000 < m < 80000: return None
            if any(b != 0xff and b >= nv for b in d[q + 20:q + 24]): return None
        return nv, npoly, p + 24 * npoly
    except struct.error:
        return None

def parse_p(d):
    parts = []; o = 0
    while o < len(d) - 8:
        v = valid(d, o)
        if not v: o += 4; continue
        nv, npoly, end = v
        verts = [struct.unpack_from('>3f', d, o + 4 + 12 * i) for i in range(nv)]
        p = o + 8 + 12 * nv; polys = []
        for i in range(npoly):
            q = p + 24 * i; h = d[q + 12:q + 24]
            polys.append(dict(n=struct.unpack_from('>3f', d, q), tex=int.from_bytes(h[4:6], 'big'),
                              idx=[b for b in h[8:12] if b != 0xff]))
        parts.append(dict(verts=verts, polys=polys)); o = end
    return parts

def fw(f): return struct.unpack('<I', struct.pack('<f', f))[0]

def build_model(parts):
    w = [0] * 6          # the two initial points: unused here
    for part in parts:
        S = 1.0 / 65536
        for pl in part['polys']:
            idx = pl['idx']
            if len(idx) < 3: continue
            v = [tuple(c * S for c in part['verts'][i]) for i in idx]
            n = pl['n']; l = math.sqrt(sum(c * c for c in n)) or 1
            n = tuple(c / l for c in n)
            # quad (v0 v1 v2 v3) drawn as (old_p1, old_p0, p0, p1): b=v0 a=v1 c=v2 d=v3
            tri = len(v) == 3
            d = v[2] if tri else v[3]
            base = 0x4000                       # both sides: winding not checked yet
            r1 = [base | 1, *map(fw, n), *map(fw, v[1]), *map(fw, v[0])]
            r2 = [base | (2 if tri else 1) | (1 << 10) | (2 << 8), *map(fw, n), *map(fw, v[2]), *map(fw, d)]
            w += r1 + r2
    w.append(0)          # terminator (flags & 3 == 0)
    return w

def main(iso_path, maincpu, polys, out):
    iso = pycdlib.PyCdlib(); iso.open(iso_path)
    b = io.BytesIO(); iso.get_file_from_iso_fp(b, iso_path='/COM/P_AKI0.BIN;1')
    parts = parse_p(b.getvalue())
    mc = open(maincpu, 'rb').read()
    rd = lambda a: struct.unpack_from('<I', mc, a)[0]
    ents = {}
    for rec in AKIRA_RECORDS:
        for off, idxs in AKIRA.items():
            m = rd(rec + off)
            if (m >> 16) != 0x2d: continue
            pa = rd(m + 8) & 0x7fffff
            ents[pa] = build_model([parts[i] for i in idxs])
    o = bytearray(b'M1RX' + struct.pack('<I', len(ents)))
    for pa, w in sorted(ents.items()):
        o += struct.pack('<II', pa, len(w)) + struct.pack('<%dI' % len(w), *w)
    open(out, 'wb').write(o)
    print(len(ents), 'models,', len(o), 'bytes')

if __name__ == '__main__':
    main(*sys.argv[1:5])
