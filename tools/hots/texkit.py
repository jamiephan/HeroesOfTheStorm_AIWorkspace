"""Pillow texture toolkit for custom HotS content. Run scripts that import it with the venv:
    tools/.venv/Scripts/python -I my_textures.py      (and sys.path.insert(0, 'tools/hots'))

    import texkit as T
    b = T.Batch(png_dir, dds_dir)                     # collects PNG previews, encodes them with tex.py at the end
    T.fx_texture_set(b, 'MyHero', palette={'pink': (255, 160, 60)})   # 10 Storm_FX_MyHero_*.dds effect textures
    T.hero_ui_set(b, 'MyHero', Image.open('bust.png'))                # 6 portrait/party/loading-screen images
    b.save(T.icon([(T.ICON_SHAPES['shield'], T.CYAN)], (40, 60, 150)), 'storm_ui_icon_myhero_shield.dds', *T.ICON_ARGS)
    b.encode()

FX textures: RGB = colour, A = mask (the m3fx materials read diffuse/emissive from RGB, alpha from A), DXT5 with mips.
Keys and uses: ArcTrail (swipe ribbon, u tail->head, v inner->outer), Star (sparkle), Mote (soft dot), Ring (shockwave
disc), Sigil (ground circle / mark), Shell (tiling bubble), Smoke (alpha-blended puff), Slash (crescent lens),
Crescent (moon glyph), Streak (tail particles). Body textures from PBR maps: pbr_to_storm(). Formats/sizes the game
expects for UI images: UI_IMAGES. Encoding details: hots-assets SKILL.md (tex.py).
"""
import os, sys, math, random, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageChops

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex.py')
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'mods', 'heroes.stormmod/base.stormassets/assets/textures/')


class Batch:
    """save() writes a PNG preview and queues its DDS conversion; encode() runs tex.py build on each (venv python)"""
    def __init__(self, png_dir, dds_dir):
        self.png_dir, self.dds_dir, self.jobs = png_dir, dds_dir, []
        os.makedirs(png_dir, exist_ok=True); os.makedirs(dds_dir, exist_ok=True)

    def save(self, im, dds_name, *build_args, png=None):
        p = os.path.join(self.png_dir, (png or dds_name[:-4]) + '.png')
        im.save(p)
        self.jobs.append((p, dds_name, list(build_args)))

    def encode(self):
        for p, name, args in self.jobs:
            r = subprocess.run([sys.executable, '-I', TEX, 'build', p, os.path.join(self.dds_dir, name)] + args,
                               capture_output=True, text=True)
            if r.returncode:
                sys.exit('tex.py failed on %s\n%s%s' % (name, r.stdout, r.stderr))
        print('TEXTURES', len(self.jobs), self.dds_dir)
        n, self.jobs = len(self.jobs), []
        return n


# ================================================================== helpers
def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def ramp(t, stops):
    """t in 0..1 over [(pos, colour)...]"""
    t = max(0.0, min(1.0, t))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if t <= p1:
            return lerp(c0, c1, (t - p0) / max(p1 - p0, 1e-6))
    return stops[-1][1]


def field(size, fn):
    """fn(u, v) -> (r, g, b, a) floats 0..1 ; u, v in -1..1 (v up)"""
    im = Image.new('RGBA', (size, size))
    px = im.load()
    for y in range(size):
        v = 1 - 2 * (y + 0.5) / size
        for x in range(size):
            u = 2 * (x + 0.5) / size - 1
            px[x, y] = tuple(max(0, min(255, int(c * 255))) for c in fn(u, v))
    return im


def mask_to_rgba(mask, stops):
    """grey mask (L) -> RGBA, colour picked from the ramp by intensity"""
    im = Image.new('RGBA', mask.size)
    src, dst = mask.load(), im.load()
    for y in range(mask.size[1]):
        for x in range(mask.size[0]):
            m = src[x, y] / 255.0
            dst[x, y] = ramp(m, stops) + (int(255 * min(1, m * 1.15)),)
    return im


def value_noise(size, cells, seed):
    rnd = random.Random(seed)
    g = [[rnd.random() for _ in range(cells + 1)] for _ in range(cells + 1)]
    for i in range(cells + 1):
        g[i][cells] = g[i][0]; g[cells][i] = g[0][i]
    im = Image.new('L', (size, size)); px = im.load()
    for y in range(size):
        fy = y / size * cells; iy = int(fy); ty = fy - iy; ty = ty * ty * (3 - 2 * ty)
        for x in range(size):
            fx = x / size * cells; ix = int(fx); tx = fx - ix; tx = tx * tx * (3 - 2 * tx)
            a = g[iy][ix] + (g[iy][ix + 1] - g[iy][ix]) * tx
            b = g[iy + 1][ix] + (g[iy + 1][ix + 1] - g[iy + 1][ix]) * tx
            px[x, y] = int(255 * (a + (b - a) * ty))
    return im


def fbm(size, seed):
    out = Image.new('L', (size, size), 0)
    w = 0.5
    for i, c in enumerate((4, 8, 16, 32)):
        out = ImageChops.add(out, value_noise(size, c, seed + i).point(lambda p, w=w: int(p * w)))
        w *= 0.5
    return out.point(lambda p: min(255, int(p * 1.07)))


def glow(mask, radius, gain=1.0):
    """mask plus a soft bloom around it"""
    b = mask.filter(ImageFilter.GaussianBlur(radius)).point(lambda p: min(255, int(p * gain)))
    return ImageChops.lighter(mask, b)


def star_shape(d, cx, cy, r_out, r_in, points, rot=0.0, fill=255):
    pts = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + math.pi * i / points
        pts.append((cx + r * math.cos(a), cy - r * math.sin(a)))
    d.polygon(pts, fill=fill)


def crescent_mask(size, r, cut, off, rot=0.0, ss=4):
    S = size * ss
    m = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m)
    c = S / 2
    d.ellipse([c - r * S, c - r * S, c + r * S, c + r * S], fill=255)
    ox, oy = math.cos(rot) * off * S, -math.sin(rot) * off * S
    d.ellipse([c + ox - cut * S, c + oy - cut * S, c + ox + cut * S, c + oy + cut * S], fill=0)
    return m.resize((size, size), Image.LANCZOS)


# ================================================================== effect textures
FX_PALETTE = dict(white=(255, 246, 255), pink=(255, 120, 225), violet=(165, 90, 255), indigo=(70, 35, 160), night=(28, 14, 64))


def fx_texture_set(batch, hero, palette=None, seed=1729):
    """the 10 effect textures made for Twilight -> Storm_FX_<hero>_<Key>.dds (PNG previews named <Key>.png).
    palette keys (RGB 0-255, hot -> cool): white, pink, violet, indigo, night"""
    pal = dict(FX_PALETTE, **(palette or {}))
    WHITE, PINK, VIOLET, INDIGO, NIGHT = (pal[k] for k in ('white', 'pink', 'violet', 'indigo', 'night'))
    HOT = [(0, NIGHT), (0.35, INDIGO), (0.6, VIOLET), (0.82, PINK), (1, WHITE)]
    rng = random.Random(seed)

    def _save(im, key):
        batch.save(im, 'Storm_FX_%s_%s.dds' % (hero, key), '--format', 'DXT5', png=key)

    # ---------------------------------------------------------------- 1. sweep trail (u: tail->head, v: inner->outer)
    def arc_trail(u, v):
        t = (u + 1) / 2                     # 0 tail .. 1 leading edge
        r = (v + 1) / 2                     # 0 inner .. 1 outer
        head = math.exp(-((1 - t) / 0.05) ** 2)
        body = t ** 1.5
        edge = math.exp(-((r - 0.84) / 0.09) ** 2)          # bright blade edge near the outer rim
        fill = max(0.0, min(1.0, (r - 0.05) / 0.8)) ** 1.3 * 0.7
        i = (edge * 0.9 + fill) * (body * 0.9 + head * 0.6)
        i *= 1 - max(0, (r - 0.97) / 0.03)
        c = ramp(min(1, i * 1.1 + head * edge * 0.4), HOT)
        return (c[0] / 255, c[1] / 255, c[2] / 255, min(1, i * 1.3))
    trail = field(256, arc_trail)
    # scatter small stars inside the trail
    tp = trail.load()
    for _ in range(45):
        x = rng.uniform(0.3, 0.97) * 256; y = rng.uniform(0.08, 0.6) * 256
        k = tp[int(x), int(y)][3] / 255.0
        rr = rng.uniform(1.0, 2.4)
        for yy in range(int(y - 3), int(y + 4)):
            for xx in range(int(x - 3), int(x + 4)):
                q = max(0, 1 - math.hypot(xx - x, yy - y) / rr) * k
                if q > 0 and 0 <= xx < 256 and 0 <= yy < 256:
                    o = tp[xx, yy]; tp[xx, yy] = tuple(int(o[i] + (WHITE[i] - o[i]) * q) for i in range(3)) + (int(o[3] + (255 - o[3]) * q),)
    _save(trail, 'ArcTrail')

    # ---------------------------------------------------------------- 2. four-point sparkle star
    S = 1024
    m = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m)
    star_shape(d, S / 2, S / 2, S * 0.48, S * 0.045, 4, rot=math.pi / 2)
    star_shape(d, S / 2, S / 2, S * 0.22, S * 0.03, 4, rot=math.pi / 4, fill=170)
    m = m.resize((256, 256), Image.LANCZOS)
    core = field(256, lambda u, v: (1, 1, 1, math.exp(-(u * u + v * v) / 0.02)))
    m = ImageChops.lighter(glow(m, 6, 1.3), core.getchannel('A'))
    halo = field(256, lambda u, v: (1, 1, 1, 0.35 * math.exp(-(u * u + v * v) / 0.12)))
    m = ImageChops.lighter(m, halo.getchannel('A'))
    _save(mask_to_rgba(m, [(0, INDIGO), (0.3, VIOLET), (0.6, PINK), (0.9, WHITE), (1, WHITE)]), 'Star')

    # ---------------------------------------------------------------- 3. soft mote
    _save(field(128, lambda u, v: (lambda q: (1, 0.75 + 0.25 * q, 1, q))(max(0, 1 - math.sqrt(u * u + v * v)) ** 2.2)), 'Mote')

    # ---------------------------------------------------------------- 4. shockwave ring (planar disc)
    def ring(u, v):
        r = math.sqrt(u * u + v * v)
        a = math.atan2(v, u)
        band = math.exp(-((r - 0.84) / 0.06) ** 2)
        inner = max(0, 1 - abs(r - 0.6) / 0.3) * 0.18 * (0.6 + 0.4 * math.cos(a * 12))
        teeth = math.exp(-((r - 0.93) / 0.025) ** 2) * (0.5 + 0.5 * math.cos(a * 24)) ** 4
        i = min(1, band + inner + teeth * 0.8) * (1 if r < 0.99 else 0)
        c = ramp(i, HOT)
        return (c[0] / 255, c[1] / 255, c[2] / 255, i)
    _save(field(512, ring), 'Ring')

    # ---------------------------------------------------------------- 5. sigil (marks + slam ground circle)
    S = 2048
    m = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m)
    c = S / 2
    def circ(r, w, f=255): d.ellipse([c - r, c - r, c + r, c + r], outline=f, width=int(w))
    circ(S * 0.48, S * 0.012); circ(S * 0.44, S * 0.006); circ(S * 0.27, S * 0.008, 220)
    # six-point star polygram
    for k in range(2):
        pts = [(c + S * 0.44 * math.cos(a), c - S * 0.44 * math.sin(a)) for a in (math.pi / 2 + k * math.pi / 3 + i * 2 * math.pi / 3 for i in range(3))]
        d.line(pts + [pts[0]], fill=200, width=int(S * 0.007))
    # tick marks between the outer rings
    for i in range(72):
        a = i * 2 * math.pi / 72
        r0, r1 = S * (0.445 if i % 6 else 0.40), S * 0.478
        d.line([(c + r0 * math.cos(a), c - r0 * math.sin(a)), (c + r1 * math.cos(a), c - r1 * math.sin(a))], fill=230, width=int(S * 0.004))
    # six crescent moons on the inner ring
    cm = crescent_mask(256, 0.42, 0.36, 0.16, rot=math.pi / 4, ss=2)
    for i in range(6):
        a = math.pi / 2 + i * math.pi / 3
        x, y = c + S * 0.355 * math.cos(a), c - S * 0.355 * math.sin(a)
        sz = int(S * 0.07)
        piece = cm.rotate(math.degrees(a), resample=Image.BICUBIC).resize((sz, sz), Image.LANCZOS)
        m.paste(255, (int(x - sz / 2), int(y - sz / 2)), piece)
    # centre star
    star_shape(d, c, c, S * 0.16, S * 0.035, 6, rot=math.pi / 2, fill=255)
    m = m.resize((512, 512), Image.LANCZOS)
    _save(mask_to_rgba(glow(m, 5, 1.2), [(0, INDIGO), (0.4, VIOLET), (0.75, PINK), (1, WHITE)]), 'Sigil')

    # ---------------------------------------------------------------- 6. shield shell (tiles around a UV sphere)
    S = 1024
    m = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m)
    n = 6
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = i * S / n + (S / n / 2 if j % 2 else 0), j * S / n
            star_shape(d, x % S, y, S / n * 0.2, S / n * 0.05, 4, rot=math.pi / 4, fill=255)
            star_shape(d, (x % S) - S, y, S / n * 0.2, S / n * 0.05, 4, rot=math.pi / 4, fill=255)
    for k in range(-n, 2 * n):
        d.line([(k * S / n, 0), (k * S / n + S, S)], fill=110, width=5)
        d.line([(k * S / n, 0), (k * S / n - S, S)], fill=110, width=5)
    m = m.resize((512, 512), Image.LANCZOS)
    base = Image.new('L', (512, 512), 40)
    m = ImageChops.lighter(glow(m, 4, 1.3), base)
    _save(mask_to_rgba(m, [(0, INDIGO), (0.3, VIOLET), (0.7, PINK), (1, WHITE)]), 'Shell')

    # ---------------------------------------------------------------- 7. dusk smoke (alpha-blended dark puff)
    n = fbm(256, 77)
    rad = field(256, lambda u, v: (0, 0, 0, max(0, 1 - (u * u + v * v)) ** 1.5)).getchannel('A')
    a = ImageChops.multiply(n.point(lambda p: max(0, min(255, int((p - 85) * 2.6)))), rad)
    smoke = Image.merge('RGBA', [n.point(lambda p: int(25 + p * 0.25)), n.point(lambda p: int(10 + p * 0.12)), n.point(lambda p: int(55 + p * 0.45)), a])
    _save(smoke, 'Smoke')

    # ---------------------------------------------------------------- 8. slash (thin crescent lens, horizontal)
    def slash(u, v):
        y0 = 0.35 * (1 - u * u) - 0.12                # arc centreline
        w = 0.09 * (1 - u * u) ** 1.5 + 0.004         # tapering width
        dist = abs(v - y0)
        core = math.exp(-(dist / (w * 0.35)) ** 2)
        edge = math.exp(-(dist / (w * 1.4)) ** 2) * 0.6
        i = min(1, core + edge) * (1 if abs(u) < 0.995 else 0)
        c = ramp(core * 0.6 + edge * 0.6, [(0, INDIGO), (0.35, VIOLET), (0.6, PINK), (0.85, WHITE), (1, WHITE)])
        return (c[0] / 255, c[1] / 255, c[2] / 255, i)
    _save(field(256, slash), 'Slash')

    # ---------------------------------------------------------------- 9. crescent moon glyph
    cm = crescent_mask(256, 0.40, 0.34, 0.17, rot=math.pi / 5)
    cm = glow(cm, 8, 1.4)
    _save(mask_to_rgba(cm, [(0, INDIGO), (0.35, VIOLET), (0.7, PINK), (1, WHITE)]), 'Crescent')

    # ---------------------------------------------------------------- 10. streak for tail particles (vertical)
    _save(field(64, lambda u, v: (lambda q: (1, 0.8 + 0.2 * q, 1, q))(math.exp(-(u / 0.3) ** 2) * (1 - abs(v)) ** 0.8)), 'Streak')


# ================================================================== hero body textures (PBR -> Storm)
LIKE = {k: REF + 'storm_hero_alarak_base_%s.dds' % k for k in ('diff', 'norm', 'spec', 'emis')}   # tex.py --like refs


def pbr_to_storm(basecolor, normal, orm, size=1024):
    """BaseColor / Normal (OpenGL, RGB) / Occlusion-Roughness-Metallic images -> (diff, norm, spec) in Storm layout:
    norm packs X in A and Y in G (R=255, B=0); spec RGB = low grey specular, A = gloss from (1 - roughness).
    Save each with  batch.save(im, name + '_Diff.dds', '--like', LIKE['diff'])  etc."""
    diff = basecolor.convert('RGB').resize((size, size), Image.LANCZOS)
    nr, ng, nb = normal.convert('RGB').resize((size, size), Image.LANCZOS).split()
    full = Image.new('L', (size, size), 255); zero = Image.new('L', (size, size), 0)
    norm = Image.merge('RGBA', (full, ng, zero, nr))
    _, rough, metal = orm.convert('RGB').resize((size, size), Image.LANCZOS).split()
    smooth = rough.point(lambda v: 255 - v)
    spec_rgb = smooth.point(lambda v: int(8 + v * 0.18))
    gloss = smooth.point(lambda v: int(v * 0.75))
    return diff, norm, Image.merge('RGBA', (spec_rgb, spec_rgb, spec_rgb, gloss))


# ================================================================== hero UI images
# (name pattern, size, tex.py args). Hero-select button and loading screen are DXT5, party panel/portrait BGRA.
UI_IMAGES = [
    ('UI_targetportrait_Hero_%s', (92, 93), ['--format', 'BGRA', '--nomips']),
    ('storm_ui_ingame_heroselect_btn_%s', (128, 128), ['--format', 'DXT5', '--nomips']),
    ('storm_ui_ingame_partypanel_btn_%s', (178, 56), ['--format', 'BGRA', '--nomips']),
    ('storm_ui_ingame_partyframe_%s', (128, 56), ['--format', 'DXT5', '--nomips']),
    ('storm_ui_ingame_hero_loadingscreen_%s', (340, 124), ['--format', 'DXT5', '--nomips']),
    ('storm_ui_ingame_hero_leaderboard_%s', (100, 56), ['--format', 'DXT1', '--nomips']),
]


def bg(w, h, top=(70, 40, 120), bottom=(14, 10, 34)):
    im = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3)))
    glow = Image.new('L', (w, h), 0); ImageDraw.Draw(glow).ellipse([w * 0.15, h * 0.05, w * 0.85, h * 1.1], fill=110)
    glow = glow.filter(ImageFilter.GaussianBlur(max(w, h) / 8))
    return Image.composite(Image.new('RGB', (w, h), (190, 120, 255)), im, glow.point(lambda v: v // 2))


def framed(render, box, size, **bg_kw):
    """crop `box` out of a transparent render (PIL image), scale to `size`, composite over bg()"""
    r = render.convert('RGBA').crop(box).resize(size, Image.LANCZOS)
    out = bg(*size, **bg_kw).convert('RGBA'); out.alpha_composite(r); return out.convert('RGB')


def hero_ui_set(batch, hero, bust, face_box=(96, 40, 416, 360), wide_centre=(250, 215, 400), **bg_kw):
    """all UI_IMAGES from one transparent bust render (m3portrait.py's bust.png is 512x512):
    face_box = square crop for the portraits; wide_centre = (cx, cy, crop width) for the wide strips"""
    def wide(w, h):
        cx, cy, cw = wide_centre; ch = cw * h / w
        return framed(bust, (int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2)), (w, h), **bg_kw)
    portrait = framed(bust, face_box, (128, 128), **bg_kw)
    ims = [portrait.resize((92, 93), Image.LANCZOS).convert('RGBA'), portrait.convert('RGBA'),
           wide(176, 56).resize((178, 56)).convert('RGBA'), wide(128, 56).convert('RGBA'),
           wide(340, 124).convert('RGBA'), wide(100, 56)]
    for (pat, _, args), im in zip(UI_IMAGES, ims):
        batch.save(im, pat % hero + '.dds', *args)


# ================================================================== ability / talent icons (128, DXT1, no mips)
ICON_ARGS = ('--format', 'DXT1', '--nomips')


def icon_base(c1, c2):
    im = Image.new('RGB', (128, 128)); d = ImageDraw.Draw(im)
    for r in range(90, 0, -1):
        t = r / 90
        d.ellipse([64 - r, 64 - r, 64 + r, 64 + r], fill=tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)))
    return im

def glow_layer(draw_fn, color, blur=4):
    m = Image.new('L', (128, 128), 0); draw_fn(ImageDraw.Draw(m))
    g = m.filter(ImageFilter.GaussianBlur(blur))
    return m, g

def compose(base, shapes):
    im = base.convert('RGB')
    for fn, color in shapes:
        m, g = glow_layer(fn, color)
        im = Image.composite(Image.new('RGB', im.size, tuple(c // 2 for c in color)), im, g)
        im = Image.composite(Image.new('RGB', im.size, color), im, m)
    edge = Image.new('L', (128, 128), 0); ImageDraw.Draw(edge).rectangle([0, 0, 127, 127], outline=255, width=3)
    return Image.composite(Image.new('RGB', im.size, (24, 14, 40)), im, edge)

VIO, PINK, CYAN, GOLD, WHITE = (190, 130, 255), (255, 120, 220), (130, 220, 255), (255, 210, 120), (245, 240, 255)
def crescent(d, box=(18, 18, 110, 110), w=14):
    d.arc(box, 200, 340, fill=255, width=w)
def sword(d, ang=-45, cx=64, cy=64, L=92, w=8):
    a = math.radians(ang); dx, dy = math.cos(a), math.sin(a); px, py = -dy, dx
    tip = (cx + dx * L / 2, cy + dy * L / 2); b = (cx - dx * L / 4, cy - dy * L / 4)
    d.polygon([(b[0] + px * w / 2, b[1] + py * w / 2), (b[0] - px * w / 2, b[1] - py * w / 2), tip], fill=255)
    g = (cx - dx * L / 4, cy - dy * L / 4)
    d.line([(g[0] + px * 16, g[1] + py * 16), (g[0] - px * 16, g[1] - py * 16)], fill=255, width=6)
    d.line([g, (cx - dx * L / 2, cy - dy * L / 2)], fill=255, width=6)
def shield(d):
    d.polygon([(64, 18), (104, 32), (98, 78), (64, 112), (30, 78), (24, 32)], outline=255, width=8)
    d.ellipse([52, 46, 76, 70], fill=255)
def dash(d):
    for i, y in enumerate((44, 64, 84)):
        d.line([(14 + i * 6, y), (78, y)], fill=255, width=6 - i)
    d.polygon([(78, 40), (114, 64), (78, 88)], fill=255)
def mark(d):
    d.ellipse([30, 30, 98, 98], outline=255, width=7)
    d.ellipse([46, 24, 112, 90], fill=0)
    for a in range(0, 360, 72):
        r = math.radians(a - 90); d.ellipse([64 + 30 * math.cos(r) - 5, 64 + 30 * math.sin(r) - 5, 64 + 30 * math.cos(r) + 5, 64 + 30 * math.sin(r) + 5], fill=255)
def slam(d):
    sword(d, 90, 64, 52, 84, 10)
    d.arc([10, 70, 118, 126], 180, 360, fill=255, width=7)
def nightfall(d):
    d.ellipse([22, 22, 106, 106], fill=255); d.ellipse([36, 14, 118, 96], fill=0)
    for p in ((30, 30), (94, 100), (100, 24)):
        d.regular_polygon((p[0], p[1], 6), 4, fill=255)
def star(d):
    d.regular_polygon((64, 64, 40), 5, fill=255, rotation=0)
    d.regular_polygon((64, 64, 18), 5, fill=0, rotation=36)
def heart(d):
    d.ellipse([24, 30, 66, 72], fill=255); d.ellipse([62, 30, 104, 72], fill=255); d.polygon([(28, 60), (100, 60), (64, 104)], fill=255)
def hourglass(d):
    d.polygon([(36, 22), (92, 22), (64, 64)], fill=255); d.polygon([(36, 106), (92, 106), (64, 64)], outline=255, width=6)
def fist(d):
    sword(d, -60); sword(d, -120)


DARK = (8, 6, 24)
ICON_EXAMPLES = {   # Twilight's set: name -> (shapes, tint); build with icon(*ICON_EXAMPLES[name])
    'Swipe': ([(lambda d: crescent(d), VIO), (lambda d: sword(d, -40), WHITE)], (90, 50, 170)),
    'TwilightVeil': ([(shield, CYAN)], (40, 60, 150)),
    'DuskStep': ([(dash, PINK)], (110, 40, 130)),
    'DuskMarks': ([(mark, VIO)], (60, 30, 110)),
    'EclipseSlam': ([(slam, GOLD)], (120, 60, 110)),
    'Nightfall': ([(nightfall, VIO)], (30, 20, 80)),
    'TalentStar': ([(star, GOLD)], (80, 40, 130)),
    'TalentHeart': ([(heart, PINK)], (110, 30, 80)),
    'TalentHourglass': ([(hourglass, CYAN)], (40, 50, 120)),
    'TalentBlades': ([(fist, WHITE)], (90, 40, 120)),
}
ICON_SHAPES = dict(crescent=crescent, sword=sword, shield=shield, dash=dash, mark=mark, slam=slam, nightfall=nightfall,
                   star=star, heart=heart, hourglass=hourglass, crossed_swords=fist)


def icon(shapes, tint, dark=DARK):
    """shapes: [(draw_fn(ImageDraw), RGB)] drawn as glowing glyphs over a radial tint -> dark backdrop; or a single draw_fn"""
    if callable(shapes):
        shapes = [(shapes, WHITE)]
    return compose(icon_base(tint, dark), shapes)
