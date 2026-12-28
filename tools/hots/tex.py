#!/usr/bin/env python3
"""tex.py - HotS texture helper around Microsoft texconv (DirectXTex). Never writes inside mods/.

  info  <file.dds|.lvl0> ...                      format, size, mips, whether a .lvl0 sibling exists
  topng <file.dds> <out-dir>                      decode to PNG (top mip)
  build <in.png> <out.dds> --like <ref.dds>       encode with the reference's format + mip setting (+ .lvl0 if ref has one)
  build <in.png> <out.dds> --format DXT1|DXT5|BGRA [--nomips] [--lvl0]
  lvl0  <file.dds> [--max 64]                     write <file>.lvl0: same texture with top mips removed

Game conventions (measured on the extracted data): legacy DX9 headers only (no DX10); DXT5 most common, then
DXT1, then uncompressed 32-bit BGRA; mipmapped textures are power-of-two; UI images usually have no mips;
.lvl0 exists only for mipmapped power-of-two textures and is the .dds tail cut to 64 px (87% of cases).
texconv: $TEXCONV, PATH, or the WinGet install location.
"""
import glob, os, shutil, struct, subprocess, sys, tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MODS = os.path.join(ROOT, "mods")
FMT = {"DXT1": "BC1_UNORM", "DXT5": "BC3_UNORM", "DXT3": "BC2_UNORM", "BGRA": "B8G8R8A8_UNORM"}


def texconv():
    for c in (os.environ.get("TEXCONV"), shutil.which("texconv"),
              *glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Microsoft.DirectXTex.Texconv_*\texconv.exe"))):
        if c and os.path.isfile(c):
            return c
    sys.exit("texconv not found: install it (winget install Microsoft.DirectXTex.Texconv) or set TEXCONV")


def guard(path):
    p = os.path.abspath(path)
    try:
        if os.path.commonpath([p, MODS]) == MODS:
            sys.exit(f"refusing to write inside mods/ (read-only): {path}")
    except ValueError:
        pass
    return p


def header(path):
    b = open(path, "rb").read(148)
    if b[:4] != b"DDS ":
        raise ValueError(f"{path}: not a DDS file")
    h, w = struct.unpack("<II", b[12:20])
    mips = struct.unpack("<I", b[28:32])[0]
    fcc = b[84:88]
    if fcc == b"DX10":
        fmt = "DX10"
    elif fcc == b"\0\0\0\0":
        bits = struct.unpack("<I", b[88:92])[0]
        fmt = "BGRA" if bits == 32 else f"RGB{bits}"
    else:
        fmt = fcc.decode("latin1")
    return {"w": w, "h": h, "mips": max(mips, 1), "fmt": fmt}


def block_bytes(fmt):
    return {"DXT1": 8, "DXT3": 16, "DXT5": 16}.get(fmt)


def level_size(fmt, w, h):
    bb = block_bytes(fmt)
    if bb:
        return max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * bb
    if fmt == "BGRA":
        return w * h * 4
    raise ValueError(f"unsupported format {fmt}")


def make_lvl0(dds, max_dim=64):
    data = open(dds, "rb").read()
    hd = header(dds)
    if hd["mips"] <= 1:
        sys.exit(f"{dds}: no mips - the game only has .lvl0 for mipmapped textures")
    w, h, off, mips = hd["w"], hd["h"], 128, hd["mips"]
    while max(w, h) > max_dim and mips > 1:
        off += level_size(hd["fmt"], w, h)
        w, h, mips = max(1, w // 2), max(1, h // 2), mips - 1
    hdr = bytearray(data[:128])
    struct.pack_into("<II", hdr, 12, h, w)
    struct.pack_into("<I", hdr, 28, mips)
    # pitch/linear-size: the game's .lvl0 files use 16 bytes per 4x4 block even for DXT1 (measured)
    struct.pack_into("<I", hdr, 20, (max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * 16) if block_bytes(hd["fmt"]) else w * 4)
    out = guard(os.path.splitext(dds)[0] + ".lvl0")
    open(out, "wb").write(bytes(hdr) + data[off:])
    return out


def run_texconv(args):
    r = subprocess.run([texconv(), "-nologo", "-y", *args], capture_output=True, text=True)
    if r.returncode != 0 or "FAILED" in r.stdout:
        sys.exit(r.stdout + r.stderr)


def build(src, out, fmt, mips, lvl0):
    out = guard(out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        run_texconv(["-f", FMT[fmt], "-m", "0" if mips else "1", "-dx9", "-o", td, src])
        produced = os.path.join(td, os.path.splitext(os.path.basename(src))[0] + ".dds")
        shutil.move(produced, out)
    hd = header(out)
    if mips and (hd["w"] & (hd["w"] - 1) or hd["h"] & (hd["h"] - 1)):
        print(f"warning: {hd['w']}x{hd['h']} is not power-of-two; game mipmapped textures always are")
    print(f"{out}: {hd['fmt']} {hd['w']}x{hd['h']} mips={hd['mips']}")
    if lvl0:
        print("lvl0:", make_lvl0(out))


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    cmd = a[0]
    if cmd == "info":
        for p in a[1:]:
            hd = header(p)
            sib = os.path.isfile(os.path.splitext(p)[0] + ".lvl0")
            print(f"{p}: {hd['fmt']} {hd['w']}x{hd['h']} mips={hd['mips']} lvl0={'yes' if sib else 'no'}")
    elif cmd == "topng":
        d = guard(a[2]); os.makedirs(d, exist_ok=True)
        run_texconv(["-ft", "png", "-m", "1", "-o", d, a[1]])
        print(os.path.join(d, os.path.splitext(os.path.basename(a[1]))[0] + ".png"))
    elif cmd == "build":
        src, out, rest = a[1], a[2], a[3:]
        if "--like" in rest:
            ref = rest[rest.index("--like") + 1]
            hd = header(ref)
            if hd["fmt"] not in FMT:
                sys.exit(f"reference format {hd['fmt']} not supported")
            build(src, out, hd["fmt"], hd["mips"] > 1, os.path.isfile(os.path.splitext(ref)[0] + ".lvl0"))
        else:
            fmt = rest[rest.index("--format") + 1].upper()
            build(src, out, fmt, "--nomips" not in rest, "--lvl0" in rest)
    elif cmd == "lvl0":
        m = int(a[a.index("--max") + 1]) if "--max" in a else 64
        print(make_lvl0(a[1], m))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
