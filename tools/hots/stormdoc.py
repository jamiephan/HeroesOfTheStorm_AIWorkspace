"""Read and write the binary `documentheader` and `<component>.version` files of a .stormmod/.stormmap.

    python -I tools/hots/stormdoc.py dump <documentheader | x.version> ...
    python -I tools/hots/stormdoc.py create <Name.stormmod> --name "Twilight Hero mod" [--desc "..."]
                                            [--dep DEP ...] [--version 2.57.1] [--build 98771]
    python -I tools/hots/stormdoc.py selftest [mods_dir]     # parse + rebuild every file, expect byte-identical

`create` reads the mod's componentlist.stormcomponents and documentinfo (dependencies), writes
documentheader plus one .version per component that has one, and refuses paths under mods/.

documentheader (little-endian; all fields decoded, verified by selftest on every extracted file):
  0x00 4s   'oreH'        magic ('Hero' stored as a reversed fourCC)
  0x04 u32  8             header format version
  0x08 4s   'oreH'        game fourCC
  0x0C u8   flags         4, 8 or 0x10 seen; meaning unknown (8 is the most common, Alarak uses it)
  0x0D u8   major         } game version last saved with, e.g. 02 37 0a = 2.55.10;
  0x0E u8   minor         } all zero (with build 0) in many official mods, which still load
  0x0F u8   patch         }
  0x10 u32  build         e.g. 93961
  0x14 u32  base build    always equal to build in the extracted data
  0x18 u32  doc type      2 = mod, 0 = map
  0x1C 8s   doc id        no checksum of the mod's files; treated as a random id
  0x24 u32  map field     0 for mods, 4 or 10 for maps (unknown)
  0x28 u32  0
  0x2C u32  dependency count, then that many NUL-terminated strings (same text as documentinfo)
  ...  u32  string count, then per string: u16 len + key, 4s locale (reversed, 'SUne' = enUS),
            u16 len + UTF-8 value. Keys: DocInfo/Name, DocInfo/DescShort, DocInfo/DescLong, ...

<component>.version, 44 bytes, one per component type info/gada/text/plob/trig
(documentinfo/gamedata/gametext/objects/triggers.version; locales share gametext.version):
  0x00 4s 'cdes'   0x04 4s component Type reversed ('ofni','adag','txet','bolp','girt')
  0x08 u32 2       0x0C u32 build   0x10 u32 major   0x14 u32 minor   0x18 u32 patch
  0x1C u32 base build   0x20 u32 counter (unknown, not an entry count)
  0x24 u32 unix time of last save   0x28 u32 flag (1 or 0)
"""
import os
import re
import struct
import sys
import time
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
MODS = os.path.normcase(os.path.abspath(os.path.join(HERE, "..", "..", "mods")))
VERSION_FILES = {"info": "documentinfo", "gada": "gamedata", "text": "gametext", "plob": "objects", "trig": "triggers"}
DEFAULT_DEP = "bnet:Heroes of the Storm (Data Mod)/0.0/999,file:Mods/HeroesData.StormMod"


def parse_header(b):
    h = dict(flags=b[0x0C], version=tuple(b[0x0D:0x10]), build=struct.unpack_from("<I", b, 0x10)[0],
             base=struct.unpack_from("<I", b, 0x14)[0], type=struct.unpack_from("<I", b, 0x18)[0],
             docid=b[0x1C:0x24], mapfield=struct.unpack_from("<II", b, 0x24))
    assert b[0:4] == b"oreH" and b[8:12] == b"oreH" and struct.unpack_from("<I", b, 4)[0] == 8, "not a Heroes documentheader"
    o = 0x2C
    n, = struct.unpack_from("<I", b, o); o += 4
    deps = []
    for _ in range(n):
        e = b.index(b"\0", o); deps.append(b[o:e].decode("utf-8")); o = e + 1
    n, = struct.unpack_from("<I", b, o); o += 4
    strings = []
    for _ in range(n):
        kl, = struct.unpack_from("<H", b, o); o += 2
        k = b[o:o + kl].decode("utf-8"); o += kl
        loc = b[o:o + 4][::-1].decode("ascii"); o += 4
        vl, = struct.unpack_from("<H", b, o); o += 2
        strings.append((k, loc, b[o:o + vl].decode("utf-8"))); o += vl
    assert o == len(b), f"{len(b) - o} trailing bytes"
    h.update(deps=deps, strings=strings)
    return h


def build_header(h):
    out = bytearray(b"oreH" + struct.pack("<I", 8) + b"oreH")
    out += bytes([h["flags"], *h["version"]])
    out += struct.pack("<III", h["build"], h["base"], h["type"]) + h["docid"] + struct.pack("<II", *h["mapfield"])
    out += struct.pack("<I", len(h["deps"]))
    for d in h["deps"]:
        out += d.encode("utf-8") + b"\0"
    out += struct.pack("<I", len(h["strings"]))
    for k, loc, v in h["strings"]:
        kb, vb = k.encode("utf-8"), v.encode("utf-8")
        out += struct.pack("<H", len(kb)) + kb + loc.encode("ascii")[::-1] + struct.pack("<H", len(vb)) + vb
    return bytes(out)


VFIELDS = ("build", "major", "minor", "patch", "base", "counter", "time", "flag")


def parse_version(b):
    assert len(b) == 44 and b[0:4] == b"cdes", "not a .version file"
    kind = b[4:8][::-1].decode("ascii")
    fmt, *vals = struct.unpack_from("<9I", b, 8)
    assert fmt == 2
    return dict(kind=kind, **dict(zip(VFIELDS, vals)))


def build_version(v):
    return b"cdes" + v["kind"].encode("ascii")[::-1] + struct.pack("<9I", 2, *(v[f] for f in VFIELDS))


def guard(path):
    p = os.path.normcase(os.path.abspath(path))
    if p == MODS or p.startswith(MODS + os.sep):
        sys.exit(f"refusing to write under mods/ (read-only): {path}")


def create(moddir, name, desc=None, deps=None, version=(2, 57, 1), build=98771):
    guard(moddir)
    comps = ET.parse(os.path.join(moddir, "componentlist.stormcomponents")).getroot()
    kinds = []
    for c in comps.iter("DataComponent"):
        if c.get("Type") in VERSION_FILES and c.get("Type") not in kinds:
            kinds.append(c.get("Type"))
    if deps is None:
        info = os.path.join(moddir, "documentinfo")
        deps = (documentinfo_deps(info) if os.path.isfile(info) else []) or [DEFAULT_DEP]
    strings = [("DocInfo/Name", "enUS", name)] + ([("DocInfo/DescShort", "enUS", desc)] if desc else [])
    hdr = dict(flags=8, version=tuple(version), build=build, base=build, type=2, docid=os.urandom(8),
               mapfield=(0, 0), deps=deps, strings=strings)
    with open(os.path.join(moddir, "documentheader"), "wb") as f:
        f.write(build_header(hdr))
    now = int(time.time())
    written = ["documentheader"]
    for k in kinds:
        v = dict(kind=k, build=build, major=version[0], minor=version[1], patch=version[2], base=build,
                 counter=1, time=now, flag=1)
        fn = VERSION_FILES[k] + ".version"
        with open(os.path.join(moddir, fn), "wb") as f:
            f.write(build_version(v))
        written.append(fn)
    print("wrote", ", ".join(written), "deps:", deps)


def documentinfo_deps(path):
    root = ET.parse(path).getroot()
    dep = root.find("Dependencies")
    return [v.text.strip() for v in dep.iter("Value") if v.text] if dep is not None else []


def selftest(mods):
    n = bad = 0
    for dp, _, fns in os.walk(mods):
        for fn in fns:
            p = os.path.join(dp, fn)
            if fn == "documentheader":
                b = open(p, "rb").read(); ok = build_header(parse_header(b)) == b
            elif fn.endswith(".version") and os.path.getsize(p) == 44:
                b = open(p, "rb").read(); ok = build_version(parse_version(b)) == b
            else:
                continue
            n += 1
            if not ok:
                bad += 1; print("MISMATCH", p)
        if re.search(r"\.storm(assets|data)$", dp):
            _[:] = []   # don't descend into data/asset trees
    print(f"{n} files, {bad} mismatches")
    return bad == 0


def main(a):
    if not a or a[0] not in ("dump", "create", "selftest"):
        sys.exit(__doc__)
    if a[0] == "dump":
        for p in a[1:]:
            b = open(p, "rb").read()
            d = parse_header(b) if os.path.basename(p).lower() == "documentheader" else parse_version(b)
            if "docid" in d:
                d["docid"] = d["docid"].hex()
            if "time" in d:
                d["time_utc"] = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(d["time"]))
            print(p); [print(f"  {k}: {v}") for k, v in d.items()]
    elif a[0] == "selftest":
        sys.exit(0 if selftest(a[1] if len(a) > 1 else MODS) else 1)
    else:
        import argparse
        ap = argparse.ArgumentParser(prog="stormdoc.py create")
        ap.add_argument("moddir"); ap.add_argument("--name", required=True); ap.add_argument("--desc")
        ap.add_argument("--dep", action="append"); ap.add_argument("--version", default="2.57.1")
        ap.add_argument("--build", type=int, default=98771)
        o = ap.parse_args(a[1:])
        create(o.moddir, o.name, o.desc, o.dep, tuple(int(x) for x in o.version.split(".")), o.build)


if __name__ == "__main__":
    main(sys.argv[1:])
