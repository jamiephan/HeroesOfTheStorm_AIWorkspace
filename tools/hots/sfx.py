"""Synthesize sound effects (stdlib only) and encode them the way HotS ships its own SFX.

    import sys; sys.path.insert(0, 'D:/heroes-assets/tools/hots'); import sfx     # -I drops the script dir from sys.path
    sfx.seed(7)                                                  # noise generators share one seeded RNG: same calls -> same bytes
    hit = sfx.mix(sfx.slice_hit(0.3, 1500), sfx.sparkle(0.3, 5, seed=2))
    sfx.write({'MyHero_Hit01': hit}, out_dir)                     # -> out_dir/MyHero_Hit01.wav
    sfx.write(sfx.hero_kit('MyHero'), out_dir)                    # the 17-sound kit made for Twilight, renamed

Samples are float lists at SR (44.1 kHz) in -1..1; write() normalises + soft-limits (norm) to ~-10 dB mean like Blizzard's
SFX, then encodes IMA-ADPCM 48 kHz mono, 256-byte blocks, no LIST chunk (needs ffmpeg on PATH or $FFMPEG).
Primitives: whoosh (swing), chime (bell chord), boom (low impact), charge (rising buzz), sparkle (bell grains),
slice_hit (blade impact), glass_fall (falling tone); combine with mix / offset / reversed(...).
How a .wav becomes audible in game (CSound location, actors): hots-assets AUDIO.md.
"""
import os, sys, math, random, struct, wave, subprocess, shutil

SR = 44100
rnd = random.Random(7)


def seed(n):
    global rnd
    rnd = random.Random(n)


def env(t, dur, a=0.01, r=None):
    r = dur * 0.6 if r is None else r
    if t < a: return t / a
    return max(0.0, 1 - (t - a) / max(1e-6, dur - a)) ** (dur / max(r, 1e-6) * 0.5)

class LP:          # one-pole low-pass
    def __init__(s): s.y = 0.0
    def __call__(s, x, a): s.y += a * (x - s.y); return s.y

def whoosh(dur, f0, f1, ring=None, gain=0.9):
    lp1, lp2, out = LP(), LP(), []
    for i in range(int(dur * SR)):
        t = i / SR; k = t / dur
        fc = f0 + (f1 - f0) * math.sin(math.pi * k)          # sweep up then down
        a = 1 - math.exp(-2 * math.pi * fc / SR)
        n = rnd.uniform(-1, 1)
        b = lp1(n, a) - lp2(lp1.y, a * 0.25)                  # crude band-pass
        e = math.sin(math.pi * min(1, k * 1.4)) ** 2
        s = b * e * 3.0
        if ring:
            s += 0.25 * math.sin(2 * math.pi * ring * t) * math.exp(-t * 9) * (1 if t > dur * 0.25 else t / (dur * 0.25))
        out.append(s * gain)
    return out

def chime(dur, freqs, decay=4.0, trem=0.0, gain=0.5):
    out = []
    for i in range(int(dur * SR)):
        t = i / SR
        s = sum(math.sin(2 * math.pi * f * t + j) / (j + 1) for j, f in enumerate(freqs))
        s *= math.exp(-t * decay) * min(1, t / 0.01) * (1 + trem * math.sin(2 * math.pi * 9 * t))
        out.append(s * gain / len(freqs) * 2)
    return out

def boom(dur):
    lp, out = LP(), []
    for i in range(int(dur * SR)):
        t = i / SR
        f = 90 * math.exp(-t * 3) + 38
        s = math.sin(2 * math.pi * f * t) * math.exp(-t * 3.2) * 1.2
        s += lp(rnd.uniform(-1, 1), 0.08) * math.exp(-t * 7) * 2.5
        s += lp.y * 0  # keep filter state
        out.append(s * min(1, t / 0.004))
    return out

def charge(dur):
    out, ph = [], 0.0
    lp = LP()
    for i in range(int(dur * SR)):
        t = i / SR; k = t / dur
        f = 70 + 110 * k
        ph += 2 * math.pi * f / SR
        saw = (ph / math.pi) % 2 - 1
        s = lp(saw, 0.05 + 0.1 * k) * 0.9 + 0.15 * math.sin(ph * 4.01) * k
        s += 0.06 * rnd.uniform(-1, 1) * k
        out.append(s * min(1, t / 0.15) * (0.6 + 0.4 * k))
    return out

def mix(*parts):
    n = max(len(p) for p in parts)
    return [sum(p[i] for p in parts if i < len(p)) for i in range(n)]

def norm(x, peak=0.97, drive=2.2):
    """normalise, then soft-limit (tanh) so the average loudness sits near Blizzard's SFX (~-10 dB mean)"""
    m = max(abs(v) for v in x) or 1
    y = [math.tanh(v / m * drive) for v in x]
    m = max(abs(v) for v in y) or 1
    return [v / m * peak for v in y]

def sparkle(dur, n, f_lo=2600, f_hi=6200, start=0.0, gain=0.22, seed=1):
    """scattered tiny bell grains: the 'starlight' layer of her kit"""
    r = random.Random(seed)
    out = [0.0] * int(dur * SR)
    for _ in range(n):
        t0 = r.uniform(start, dur * 0.8); f = r.uniform(f_lo, f_hi); a = r.uniform(0.4, 1.0)
        for i in range(int(t0 * SR), min(len(out), int((t0 + 0.12) * SR))):
            t = i / SR - t0
            out[i] += a * math.sin(2 * math.pi * f * t) * math.exp(-t * 38) * min(1, t / 0.002) * gain
    return out

def slice_hit(dur, ring, gain=1.0, seed=3):
    """blade impact: bright noise snap + inharmonic metal ring"""
    r = random.Random(seed); lp1, lp2, out = LP(), LP(), []
    for i in range(int(dur * SR)):
        t = i / SR
        n = r.uniform(-1, 1)
        hp = n - lp1(n, 0.35)
        snap = hp * math.exp(-t * 60) * 1.6
        body = lp2(n, 0.06) * math.exp(-t * 22) * 2.2
        rg = sum(math.sin(2 * math.pi * ring * k * t) / k for k in (1, 2.76, 5.4)) * math.exp(-t * 11) * 0.35
        out.append((snap + body + rg) * min(1, t / 0.001) * gain)
    return out

def offset(x, t):
    return [0.0] * int(t * SR) + x

def glass_fall(dur, f0, f1, gain=0.6):
    out, ph = [], 0.0
    for i in range(int(dur * SR)):
        t = i / SR; k = t / dur
        f = f0 * (f1 / f0) ** k
        ph += 2 * math.pi * f / SR
        s = (math.sin(ph) + 0.5 * math.sin(ph * 2.01) + 0.25 * math.sin(ph * 3.03)) * math.exp(-t * 3.5) * min(1, t / 0.005)
        out.append(s * gain)
    return out


ENCODE = ['-ar', '48000', '-ac', '1', '-c:a', 'adpcm_ima_wav', '-block_size', '256',
          '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact']


def write(sounds, out_dir, raw_dir=None):
    """sounds: {name: samples}. Writes <out_dir>/<name>.wav in game format; the 16-bit PCM intermediates go to
    raw_dir (default: a temp dir that is removed)."""
    ff = shutil.which('ffmpeg') or os.environ.get('FFMPEG')
    if not ff:
        sys.exit('ffmpeg not found on PATH (or set FFMPEG)')
    import tempfile
    tmp = None if raw_dir else tempfile.mkdtemp()
    raw = raw_dir or tmp
    os.makedirs(out_dir, exist_ok=True); os.makedirs(raw, exist_ok=True)
    try:
        for name, data in sounds.items():
            pcm = os.path.join(raw, name + '.wav')
            with wave.open(pcm, 'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
                w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, v)) * 32767)) for v in norm(data)))
            r = subprocess.run([ff, '-y', '-loglevel', 'error', '-i', pcm] + ENCODE + [os.path.join(out_dir, name + '.wav')])
            if r.returncode:
                sys.exit('ffmpeg failed on ' + name)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    print('SOUNDS', len(sounds), out_dir)


def hero_kit(P):
    """Twilight's kit (starlight blade fighter) with Alarak-style names <P>_<Ability>_<Event>NN (put them in Assets/Sounds/Heroes/<P>_Base/): basic attack swings + impacts, a cone swipe,
    shield on/off, dash, debuff mark, a 3 s tiered charge, two slam sizes, vanish and strike. Reseeds the RNG."""
    seed(7)
    s = {
        P + '_Swipe_Launch01': mix(whoosh(0.34, 700, 4200, ring=2300), sparkle(0.34, 6, start=0.08, seed=11)),
        P + '_Swipe_Launch02': mix(whoosh(0.32, 600, 3800, ring=2050), sparkle(0.32, 6, start=0.08, seed=12)),
        P + '_Attack_Launch01': whoosh(0.20, 900, 3000, gain=0.8),
        P + '_Attack_Launch02': whoosh(0.22, 800, 2600, gain=0.8),
        P + '_Attack_Impact01': slice_hit(0.22, 1450, seed=21),
        P + '_Attack_Impact02': slice_hit(0.22, 1320, seed=22),
        P + '_Swipe_Impact01': mix(slice_hit(0.35, 1720, seed=31), sparkle(0.35, 5, start=0.02, seed=32)),
        P + '_Swipe_Impact02': mix(slice_hit(0.35, 1610, seed=33), sparkle(0.35, 5, start=0.02, seed=34)),
        P + '_Veil_Launch01': mix(chime(0.9, [523.3, 659.3, 784.0, 1046.5], decay=2.5, trem=0.4), whoosh(0.4, 300, 1500, gain=0.4), sparkle(0.9, 10, seed=41)),
        P + '_Veil_End01': mix(glass_fall(0.7, 1568, 784, gain=0.5), sparkle(0.7, 8, seed=42), whoosh(0.3, 1200, 3000, gain=0.25)),
        P + '_DuskStep_Launch01': mix(whoosh(0.38, 350, 2400, gain=1.0), chime(0.38, [1318.5, 1975.5], decay=8, gain=0.3), sparkle(0.38, 5, seed=51)),
        P + '_DuskMarks_Impact01': chime(0.3, [1760, 2637], decay=12, gain=0.45),
        # 3 s charge with a rising chime at each tier step (1 s, 2 s) to match the growing sigil
        P + '_EclipseSlam_Loop01': mix(charge(3.0),
            offset(chime(0.9, [659.3, 987.8, 1318.5], decay=4, gain=0.5), 1.0),
            offset(chime(0.9, [784.0, 1174.7, 1568.0, 2349.3], decay=3.5, gain=0.6), 2.0),
            sparkle(3.0, 18, start=0.3, seed=61)),
        P + '_EclipseSlam_Impact01': mix(boom(1.1), whoosh(0.25, 400, 2000, gain=0.5), sparkle(1.1, 8, seed=62)),
        P + '_EclipseSlam_ImpactBig01': mix(boom(1.5), offset(boom(1.2), 0.04), whoosh(0.3, 300, 2400, gain=0.6),
            chime(1.5, [261.6, 392.0, 523.3, 784.0], decay=1.8, trem=0.3, gain=0.45), sparkle(1.5, 16, seed=63)),
        P + '_Nightfall_Launch01': mix(list(reversed(whoosh(0.7, 300, 2500, gain=0.8))), chime(1.2, [220, 330, 440.5], decay=2, gain=0.4)),
        P + '_Nightfall_Impact01': mix(slice_hit(0.4, 1900, seed=71), offset(slice_hit(0.4, 1500, seed=72), 0.1), offset(boom(0.8), 0.1),
            chime(0.9, [233.1, 349.2, 466.2], decay=3, gain=0.35), sparkle(0.9, 8, seed=73)),
    }
    return s
