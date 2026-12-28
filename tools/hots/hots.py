#!/usr/bin/env python3
"""hots.py - read-only query and lint tool for the extracted Heroes of the Storm data in mods/.

Never writes inside mods/. The index cache lives in <root>/.cache/.

Commands:
  index [--rebuild]                 build or refresh the cached index
  find <regex> [--cat C]            list entry ids matching a regex
  show <Id> [--cat C] [--trace]     fully resolved entry (inheritance, merges, tokens, consts)
  field "<Cat>,<Id>,<Field>"        one resolved field value; arithmetic allowed, as in tooltips
  const <$Name>                     evaluated const value
  tooltip <ButtonId|String/Key>     raw and rendered strings, <d ref> values filled in
  refs <Id> [--galaxy]              every entry (and Galaxy line) that references Id
  lint <work-mod-dir>               reference/structure check of a mod built outside mods/

Common options: --mod DIR (repeatable) adds a mod after the default load order, e.g. a battleground
mod or a work mod; --locale enus.
"""
import argparse, ast, math, operator, os, pickle, re, sys, time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.environ.get("HOTS_ROOT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MODS = os.path.join(ROOT, "mods")
CACHE = os.path.join(ROOT, ".cache", "hots-index.pickle")
INDEX_VERSION = 4
REF_THRESHOLD = 0.95   # share of a field's values that must be existing ids for it to count as a reference
ASSET_EXT = (".dds", ".m3", ".m3a")
LINT_FREE_TEXT = {"Catalog", "Payload"}   # fields whose values look like ids but are free text

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


# ----------------------------------------------------------------------------- paths / parsing

def rel(p):
    try:
        r = os.path.relpath(p, ROOT)
    except ValueError:            # other drive
        return os.path.abspath(p).replace("\\", "/")
    return (os.path.abspath(p) if r.startswith("..") else r).replace("\\", "/")


def absp(r):
    return r if os.path.isabs(r) else os.path.join(ROOT, r)


def inside_mods(p):
    try:
        return os.path.commonpath([os.path.abspath(p), MODS]) == MODS
    except ValueError:
        return False


def is_el(n):
    return isinstance(n.tag, str)


def parse_xml(path):
    with open(path, "rb") as f:
        data = f.read()
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    try:
        return ET.fromstring(data, parser=ET.XMLParser(target=ET.TreeBuilder(insert_pis=True)))
    except ET.ParseError:
        text = re.sub(r"^\s*<\?xml[^>]*\?>", "", data.decode("utf-8", "replace"))
        return ET.fromstring(text, parser=ET.XMLParser(target=ET.TreeBuilder(insert_pis=True)))


def mod_ref_to_dir(value):
    """'Mods/HeroMods/Junkrat.StormMod' -> <mods>/heromods/junkrat.stormmod"""
    v = value.replace("\\", "/")
    if v.lower().startswith("mods/"):
        v = v[5:]
    return os.path.join(MODS, *v.lower().split("/"))


def default_mod_order():
    order, seen = [], set()

    def add(d):
        d = os.path.normpath(d)
        if d in seen or not os.path.isdir(d):
            return
        seen.add(d)
        order.append(d)
        inc = os.path.join(d, "base.stormdata", "includes.xml")
        if os.path.isfile(inc):
            for p in parse_xml(inc).iter("Path"):
                if p.get("value"):
                    add(mod_ref_to_dir(p.get("value")))

    add(os.path.join(MODS, "core.stormmod"))
    add(os.path.join(MODS, "heroesdata.stormmod"))
    return order


def all_mod_dirs():
    found = []
    for dp, dns, _ in os.walk(MODS):
        low = dp.lower()
        if low.endswith((".stormmod", ".stormmap")):
            found.append(os.path.normpath(dp))
            dns[:] = [d for d in dns if d.lower().endswith(".stormmaps")]
        else:
            dns[:] = [d for d in dns if not d.lower().endswith((".stormassets", ".stormdata"))]
    return found


def mod_catalog_files(moddir):
    """Standard <x>data.xml files are loaded implicitly; base.stormdata/gamedata.xml lists the rest."""
    sd = os.path.join(moddir, "base.stormdata")
    gd = os.path.join(sd, "gamedata")
    files, missing = [], []
    if os.path.isdir(gd):
        files = [os.path.join(gd, f) for f in sorted(os.listdir(gd))
                 if f.lower().endswith(".xml") and os.path.isfile(os.path.join(gd, f))]
    inc = os.path.join(sd, "gamedata.xml")
    if os.path.isfile(inc):
        try:
            for c in parse_xml(inc).iter("Catalog"):
                p = c.get("path")
                if not p:
                    continue
                f = os.path.normpath(os.path.join(sd, *p.replace("\\", "/").lower().split("/")))
                if not os.path.isfile(f):
                    missing.append(p)
                elif os.path.normcase(f) not in {os.path.normcase(os.path.normpath(x)) for x in files}:
                    files.append(f)   # case-insensitive: work mods may use mixed-case folder names
        except ET.ParseError:
            pass
    return files, missing


TOKEN_RE = re.compile(r'(\w+)="([^"]*)"')


def parse_token_pi(pi):
    text = pi.text or ""
    if not text.startswith("token"):
        return None
    a = dict(TOKEN_RE.findall(text))
    return a.get("id"), a.get("type"), a.get("value")


# ----------------------------------------------------------------------------- index

class Index:
    def __init__(self):
        self.version = INDEX_VERSION
        self.default_mods = []          # rel dirs
        self.extra_mods = []            # rel dirs
        self.mod_files = {}             # rel mod -> [rel file]
        self.mod_missing = {}           # rel mod -> [missing include paths]
        self.file_keys = {}             # rel file -> [(cat, id, cls)]
        self.key_files = defaultdict(set)
        self.consts = defaultdict(list)  # name -> [(rel file, value, expr)]
        self.class_cat = {}
        self.cats = set()
        self.array_tags = set()         # (cat, tag) and ("*", tag)
        self.sig_stats = {}             # sig -> (hits, total, {cat: hits})
        self.assets = set()
        self.galaxy_funcs = {}          # name -> rel file

    # -- class -> catalog
    def ref_rule(self, sig):
        """Catalogs a field refers to, or None when the field is not (reliably) a reference."""
        st = self.sig_stats.get(sig)
        if not st or st[0] / st[1] < REF_THRESHOLD:
            return None
        hits, _, catc = st
        return [c for c, k in sorted(catc.items(), key=lambda x: -x[1]) if k / hits >= 0.1]

    def cat_of(self, cls):
        c = self.class_cat.get(cls)
        if c:
            return c
        low = cls[1:].lower() if cls.startswith("C") else cls.lower()
        best = ""
        for cat in self.cats:
            if low.startswith(cat) and len(cat) > len(best):
                best = cat
        return best or low


def build_index(progress=True):
    t0 = time.time()
    ix = Index()
    default = default_mod_order()
    every = all_mod_dirs()
    ix.default_mods = [rel(d) for d in default]
    ix.extra_mods = sorted(rel(d) for d in every if os.path.normpath(d) not in set(default))

    # Pass A: class -> catalog votes from standard files of core and heroesdata.
    votes = defaultdict(Counter)
    for m in ("core.stormmod", "heroesdata.stormmod"):
        gd = os.path.join(MODS, m, "base.stormdata", "gamedata")
        for f in sorted(os.listdir(gd)):
            if not f.endswith("data.xml") or f == "gamedata.xml" and False:
                continue
            stem = f[:-8]
            if not stem:
                continue
            ix.cats.add(stem)
            try:
                root = parse_xml(os.path.join(gd, f))
            except ET.ParseError:
                continue
            for e in root:
                if is_el(e) and e.tag.startswith("C"):
                    votes[e.tag][stem] += 1
    ix.cats.add("game")
    for cls, c in votes.items():
        ix.class_cat[cls] = c.most_common(1)[0][0]

    # Pass B: every catalog file of every mod.
    sig_values = defaultdict(Counter)
    mods = default + [absp(m) for m in ix.extra_mods]
    nfiles = 0
    for md in mods:
        files, missing = mod_catalog_files(md)
        rm = rel(md)
        ix.mod_files[rm] = [rel(f) for f in files]
        ix.mod_missing[rm] = missing
        for f in files:
            rf = rel(f)
            try:
                root = parse_xml(f)
            except ET.ParseError as e:
                print(f"  parse error {rf}: {e}", file=sys.stderr)
                continue
            nfiles += 1
            keys = []
            for e in root:
                if not is_el(e):
                    continue
                if e.tag == "const":
                    if e.get("id"):
                        ix.consts[e.get("id")].append((rf, e.get("value", ""), e.get("evaluateAsExpression") == "1"))
                    continue
                if not e.tag.startswith("C"):
                    continue
                cat = ix.cat_of(e.tag)
                eid = e.get("id")
                if eid is None:
                    if e.get("default") != "1":
                        continue
                    eid = "__default__:" + e.tag
                keys.append((cat, eid, e.tag))
                ix.key_files[(cat, eid)].add(rf)
                learn(ix, cat, e, sig_values)
            ix.file_keys[rf] = keys
        if progress:
            print(f"  indexed {rm} ({len(files)} files)", file=sys.stderr)

    # Reference-field learning: a field is a reference when its values are mostly existing ids.
    ids_any = defaultdict(set)
    for (cat, eid) in ix.key_files:
        ids_any[eid].add(cat)
    for sig, cnt in sig_values.items():
        total = sum(cnt.values())
        if total < 10 or len(cnt) < 3:
            continue
        hits, catc = 0, Counter()
        for v, n in cnt.items():
            cs = set()
            for hint, cid in candidates(v):
                if hint and cid in ids_any and hint in ids_any[cid]:
                    cs = {hint}
                    break
                cs |= ids_any.get(cid, set())
            if cs:
                hits += n
                for c in cs:
                    catc[c] += n
        if hits:
            ix.sig_stats[sig] = (hits, total, dict(catc.most_common(3)))

    # Assets (models/textures), skipping audio folders.
    for top in os.listdir(MODS):
        tp = os.path.join(MODS, top)
        if not top.endswith(".stormmod") or not os.path.isdir(tp):
            continue
        for sub in os.listdir(tp):
            if not sub.endswith(".stormassets"):
                continue
            base = os.path.join(tp, sub)
            for dp, dns, fns in os.walk(base):
                dns[:] = [d for d in dns if d.lower() not in ("sounds", "music")]
                for fn in fns:
                    if fn.lower().endswith(ASSET_EXT):
                        ix.assets.add(os.path.relpath(os.path.join(dp, fn), base).replace("\\", "/").lower())

    # Galaxy function definitions.
    fdef = re.compile(r"^\s*(?:static\s+|native\s+)*[\w\[\]+ ]+?\s+(\w+)\s*\(", re.M)
    for md in mods:
        for dp, dns, fns in os.walk(os.path.join(md, "base.stormdata")):
            for fn in fns:
                if fn.endswith(".galaxy"):
                    p = os.path.join(dp, fn)
                    with open(p, encoding="utf-8", errors="replace") as fh:
                        for name in fdef.findall(fh.read()):
                            ix.galaxy_funcs.setdefault(name, rel(p))

    ix.key_files = dict(ix.key_files)
    ix.consts = dict(ix.consts)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE, "wb") as fh:
        pickle.dump(ix, fh, protocol=pickle.HIGHEST_PROTOCOL)
    if progress:
        print(f"index built: {nfiles} files, {len(ix.key_files)} entries, {sum(1 for g in ix.sig_stats if ix.ref_rule(g))} ref fields, "
              f"{len(ix.assets)} assets, {time.time() - t0:.0f}s -> {rel(CACHE)}", file=sys.stderr)
    return ix


ID_RE = re.compile(r"[A-Za-z_][\w@]*")


def candidates(v):
    """Possible (catalog-hint, id) readings of a field value."""
    v = v.strip()
    out = []
    if not v or len(v) > 150 or "##" in v:
        return out
    m = re.fullmatch(r"([A-Za-z]+)/([A-Za-z_][\w@]*)", v)
    if m:
        out.append((m.group(1).lower(), m.group(2)))
        return out
    first = v.split(",")[0].strip()
    if ID_RE.fullmatch(first):
        out.append((None, first))
    return out


def learn(ix, cat, entry, sig_values):
    def walk(el, parent_seen):
        tags = Counter(c.tag for c in el if is_el(c) and c.get("index") is None)
        for t, n in tags.items():
            if n > 1:
                ix.array_tags.add((cat, t))
                ix.array_tags.add(("*", t))
        for c in el:
            if not is_el(c):
                continue
            for k, v in c.attrib.items():
                if k in ("index", "removed"):
                    continue
                sig = f"{cat}:{c.tag}" if k == "value" else f"{cat}:{c.tag}@{k}"
                cnt = sig_values[sig]
                if len(cnt) < 4000 or v in cnt:
                    cnt[v] += 1
            walk(c, True)
    walk(entry, False)


def load_index(rebuild=False):
    if not rebuild and os.path.isfile(CACHE):
        try:
            with open(CACHE, "rb") as fh:
                ix = pickle.load(fh)
            if getattr(ix, "version", 0) == INDEX_VERSION:
                return ix
        except Exception:
            pass
    print("building index (one-time, a few minutes)...", file=sys.stderr)
    return build_index()


# ----------------------------------------------------------------------------- data access

class Data:
    def __init__(self, ix, extra_mods=(), locale="enus"):
        self.ix = ix
        self.locale = locale
        self.overlay_keys = defaultdict(set)
        self.overlay_consts = defaultdict(list)
        self.mods = list(ix.default_mods)
        self.overlay_mods = []
        for m in extra_mods:
            self.add_mod(m)
        self.file_order = {}
        self._reorder()
        self.fcache = {}
        self.rcache = {}
        self.src = {}        # id(element) -> rel file
        self.notes = {}      # id(element) -> {attr: original}
        self._strings = None

    def add_mod(self, path):
        d = os.path.normpath(os.path.abspath(path))
        r = rel(d)
        if r in self.mods:
            return
        if r not in self.ix.mod_files:          # not indexed (work mod outside mods/): scan live
            files, missing = mod_catalog_files(d)
            self.ix.mod_files[r] = [rel(f) for f in files]
            self.ix.mod_missing[r] = missing
            for f in files:
                rf = rel(f)
                try:
                    root = parse_xml(f)
                except ET.ParseError as e:
                    print(f"parse error {rf}: {e}", file=sys.stderr)
                    continue
                keys = []
                for e in root:
                    if not is_el(e):
                        continue
                    if e.tag == "const" and e.get("id"):
                        self.overlay_consts[e.get("id")].append((rf, e.get("value", ""), e.get("evaluateAsExpression") == "1"))
                    elif e.tag.startswith("C"):
                        eid = e.get("id") or ("__default__:" + e.tag if e.get("default") == "1" else None)
                        if eid:
                            cat = self.ix.cat_of(e.tag)
                            keys.append((cat, eid, e.tag))
                            self.overlay_keys[(cat, eid)].add(rf)
                self.ix.file_keys[rf] = keys
            self.overlay_mods.append(r)
        self.mods.append(r)
        if hasattr(self, "file_order"):
            self._reorder()

    def _reorder(self):
        self.file_order = {}
        for m in self.mods:
            for f in self.ix.mod_files.get(m, []):
                self.file_order.setdefault(f, len(self.file_order))

    def files_for(self, key):
        fs = set(self.ix.key_files.get(key, ())) | self.overlay_keys.get(key, set())
        return sorted((f for f in fs if f in self.file_order), key=self.file_order.get)

    def exists(self, cat, eid):
        return bool(self.files_for((cat, eid)))

    def cats_of(self, eid):
        out = set()
        for (c, i) in list(self.ix.key_files.keys()) if False else ():
            pass
        for c in self.ix.cats | {k[0] for k in self.overlay_keys}:
            if self.files_for((c, eid)):
                out.add(c)
        return out

    def file_entries(self, rf):
        if rf not in self.fcache:
            root = parse_xml(absp(rf))
            d = defaultdict(list)
            for e in root:
                if is_el(e) and e.tag.startswith("C"):
                    eid = e.get("id") or ("__default__:" + e.tag if e.get("default") == "1" else None)
                    if eid:
                        d[(self.ix.cat_of(e.tag), eid)].append(e)
            self.fcache[rf] = d
        return self.fcache[rf]

    def contribs(self, cat, eid):
        out = []
        for f in self.files_for((cat, eid)):
            for e in self.file_entries(f).get((cat, eid), []):
                out.append((e, f))
        return out

    # -- resolution
    def copy(self, el):
        n = ET.Element(el.tag, dict(el.attrib))
        n.text = el.text
        self.src[id(n)] = self.src.get(id(el))
        for c in el:
            if is_el(c):
                n.append(self.copy(c))
        return n

    def fresh(self, el, src):
        n = ET.Element(el.tag, {k: v for k, v in el.attrib.items() if k != "removed"})
        n.text = el.text
        self.src[id(n)] = src
        for c in el:
            if is_el(c):
                n.append(self.fresh(c, src))
        return n

    def is_array(self, cat, tag):
        return (cat, tag) in self.ix.array_tags or ((cat, tag) not in self.ix.array_tags and ("*", tag) in self.ix.array_tags and False)

    def merge(self, base, new, cat, src):
        for k, v in new.attrib.items():
            if k != "removed":
                base.set(k, v)
        if new.text and new.text.strip():
            base.text = new.text
        kids = list(base)
        removed = set()
        for n in new:
            if not is_el(n):
                continue
            tag, ix = n.tag, n.get("index")
            same = [c for c in kids if c.tag == tag]
            target = None
            if ix is not None:
                target = next((c for c in same if c.get("index") == ix and id(c) not in removed), None)
                if target is None and ix.isdigit() and all(c.get("index") is None for c in same):
                    k = int(ix)
                    target = same[k] if k < len(same) else None
            elif not self.is_array(cat, tag):
                live = [c for c in same if id(c) not in removed]
                target = live[0] if live else None
            if n.get("removed") == "1":
                if target is not None:
                    removed.add(id(target))
                continue
            if target is None:
                kids.append(self.fresh(n, src))
            else:
                self.merge(target, n, cat, src)
                self.src[id(target)] = src
        base[:] = [c for c in kids if id(c) not in removed]

    def resolve(self, cat, eid, _stack=()):
        key = (cat, eid)
        if key in self.rcache:
            return self.rcache[key]
        cs = self.contribs(cat, eid)
        if not cs or key in _stack:
            return None
        cls = cs[-1][0].tag
        parent = None
        for e, _ in cs:
            if e.get("parent"):
                parent = e.get("parent")
        base = None
        if parent:
            p = self.resolve(cat, parent, _stack + (key,))
            base = self.copy(p) if p is not None else None
        elif not eid.startswith("__default__:"):
            d = self.resolve(cat, "__default__:" + cls, _stack + (key,))
            base = self.copy(d) if d is not None else None
        if base is None:
            base = ET.Element(cls)
        base.tag = cls
        for k in ("default", "parent"):
            base.attrib.pop(k, None)
        toks = dict(getattr(self, "_tokdecl", {}).get(id(base), {}))
        for e, f in cs:
            for c in e:
                if not is_el(c) and c.tag is ET.ProcessingInstruction:
                    t = parse_token_pi(c)
                    if t and t[0]:
                        toks[t[0]] = (t[1], t[2])
            self.merge(base, e, cat, f)
        base.attrib.pop("default", None)
        base.set("id", eid)
        if parent:
            base.set("parent", parent)
        self.src[id(base)] = cs[-1][1]
        if not hasattr(self, "_tokdecl"):
            self._tokdecl = {}
        self._tokdecl[id(base)] = toks
        self.rcache[key] = base
        return base

    def tokdecl(self, cat, eid):
        """Token declarations along the whole chain (parent ones are copied lazily)."""
        decl, seen, cur = {}, set(), eid
        while cur and (cat, cur) not in seen:
            seen.add((cat, cur))
            cs = self.contribs(cat, cur)
            par = None
            for e, _ in cs:
                par = e.get("parent") or par
                for c in e:
                    if not is_el(c) and c.tag is ET.ProcessingInstruction:
                        t = parse_token_pi(c)
                        if t and t[0] and t[0] not in decl:
                            decl[t[0]] = (t[1], t[2])
            cur = par
        return decl

    def final(self, cat, eid):
        """Resolved copy with ##id##/##token## substituted and $consts evaluated."""
        r = self.resolve(cat, eid)
        if r is None:
            return None
        out = self.copy(r)
        toks = {k: (out.get(k) if out.get(k) is not None else (d or "")) for k, (_, d) in self.tokdecl(cat, eid).items()}
        toks["id"] = eid

        def sub(s):
            return re.sub(r"##(\w+)##", lambda m: toks.get(m.group(1), m.group(0)), s)

        def walk(el):
            for k, v in list(el.attrib.items()):
                nv = sub(v) if "##" in v else v
                if nv.startswith("$") and re.fullmatch(r"\$\w+", nv):
                    cv = self.const(nv)
                    if cv is not None:
                        self.notes.setdefault(id(el), {})[k] = nv
                        nv = cv
                if nv != v:
                    el.set(k, nv)
            for c in el:
                walk(c)
        walk(out)
        return out

    # -- consts
    def const_defs(self, name):
        defs = [d for d in self.ix.consts.get(name, []) if d[0] in self.file_order] + self.overlay_consts.get(name, [])
        return sorted(defs, key=lambda d: self.file_order.get(d[0], 1 << 30))

    def const(self, name, _stack=()):
        defs = self.const_defs(name)
        if not defs or name in _stack:
            return None
        _, v, expr = defs[-1]
        try:
            if expr:
                return fmt(eval_prefix(v, lambda n: self.const(n, _stack + (name,))))
            if v.startswith("$"):
                return self.const(v, _stack + (name,))
        except Exception:
            return None
        return v

    # -- fields
    def field(self, cat, eid, path):
        el = self.final(cat.lower(), eid)
        if el is None:
            raise LookupError(f"no entry {cat},{eid}")
        return get_field(el, path)

    # -- strings
    def strings(self):
        if self._strings is None:
            s = {}
            for m in self.mods:
                p = os.path.join(absp(m), f"{self.locale}.stormdata", "localizeddata", "gamestrings.txt")
                if os.path.isfile(p):
                    with open(p, encoding="utf-8-sig", errors="replace") as fh:
                        for line in fh:
                            line = line.rstrip("\r\n").lstrip("\ufeff")
                            if "=" in line:
                                k, v = line.split("=", 1)
                                s[k] = (v, rel(p))
            self._strings = s
        return self._strings


# ----------------------------------------------------------------------------- expressions

def fmt(x):
    if isinstance(x, float):
        if math.isfinite(x) and abs(x - round(x)) < 1e-9:
            return str(int(round(x)))
        return f"{x:.6f}".rstrip("0").rstrip(".")
    return str(x)


PREFIX_TOK = re.compile(r"\$\w+|[A-Za-z_]+(?=\s*\()|[*/+\-](?=\s*\()|-?\d+(?:\.\d+)?(?:[eE]-?\d+)?|-?\.\d+|\(|\)")
PREFIX_OPS = {
    "+": lambda a: sum(a), "*": lambda a: math.prod(a),
    "-": lambda a: a[0] - sum(a[1:]) if len(a) > 1 else -a[0],
    "/": lambda a: a[0] / math.prod(a[1:]),
    "negate": lambda a: -a[0], "floor": lambda a: math.floor(a[0]), "ceil": lambda a: math.ceil(a[0]),
    "round": lambda a: round(a[0]), "sqrt": lambda a: math.sqrt(a[0]), "abs": lambda a: abs(a[0]),
    "max": lambda a: max(a), "min": lambda a: min(a),
}


def eval_prefix(s, lookup):
    toks = PREFIX_TOK.findall(s)
    pos = [0]

    def expr():
        t = toks[pos[0]]
        pos[0] += 1
        if t.startswith("$"):
            v = lookup(t)
            if v is None:
                raise ValueError(f"unknown const {t}")
            return float(v)
        if t in PREFIX_OPS or t.lower() in PREFIX_OPS:
            assert toks[pos[0]] == "("
            pos[0] += 1
            args = []
            while toks[pos[0]] != ")":
                args.append(expr())
            pos[0] += 1
            return float(PREFIX_OPS.get(t, PREFIX_OPS.get(t.lower()))(args))
        return float(t)
    return expr()


SEG_RE = re.compile(r"([A-Za-z_]\w*)(?:\[([^\]]*)\])?")


def get_field(el, path):
    """Navigate a SC2 field path such as Cost[0].CooldownTimeUse or Modification.DamageDealtFraction[Ability]."""
    segs = [SEG_RE.fullmatch(s) for s in path.strip().lstrip(".").split(".") if s]
    if not segs or any(s is None for s in segs):
        return None
    cur = el
    for i, m in enumerate(segs):
        name, ix = m.group(1), m.group(2)
        last = i == len(segs) - 1
        kids = [c for c in cur if is_el(c) and c.tag == name]
        if kids:
            if not ix:
                nxt = next((c for c in kids if c.get("index") is None), kids[0])
            else:
                nxt = next((c for c in kids if c.get("index") == ix), None)
                if nxt is None and ix.isdigit() and all(c.get("index") is None for c in kids):
                    k = int(ix)
                    nxt = kids[k] if k < len(kids) else None
                if nxt is None:
                    return None
            cur = nxt
            continue
        if name in cur.attrib:
            return cur.attrib[name] if last else None
        for c in cur:
            if is_el(c) and name.startswith(c.tag) and name[len(c.tag):] in c.attrib:
                return c.attrib[name[len(c.tag):]] if last else None
        return None
    if cur.get("value") is not None:
        return cur.get("value")
    vals = [v for k, v in cur.attrib.items() if k != "index"]
    return vals[0] if len(vals) == 1 else None


TERM_RE = re.compile(r"([A-Za-z]+),([A-Za-z0-9_@]+),(\.?[A-Za-z_]\w*(?:\[[^\]]*\])?(?:\.[A-Za-z_]\w*(?:\[[^\]]*\])?)*)")
RUNTIME_RE = re.compile(r"\$[^$]+\$")
SAFE = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.USub: operator.neg, ast.UAdd: operator.pos}


def safe_eval(s):
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in SAFE:
            return SAFE[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in SAFE:
            return SAFE[type(n.op)](ev(n.operand))
        raise ValueError("unsupported expression")
    return ev(ast.parse(s, mode="eval"))


def eval_ref(data, expr):
    """Evaluate a tooltip/field expression. Returns (value or None, notes)."""
    notes = []
    if RUNTIME_RE.search(expr):
        return None, [f"runtime value {m}" for m in RUNTIME_RE.findall(expr)]

    def term(m):
        cat, eid, path = m.groups()
        try:
            v = data.field(cat, eid, path)
        except LookupError as e:
            notes.append(str(e))
            return "0"
        if v is None:
            notes.append(f"{cat},{eid},{path} not set (engine default, usually 0)")
            return "0"
        try:
            return repr(float(v))
        except ValueError:
            notes.append(f"{cat},{eid},{path} = {v!r} (not numeric)")
            return "0"
    s = TERM_RE.sub(term, expr)
    try:
        return safe_eval(s), notes
    except Exception as e:
        return None, notes + [f"cannot evaluate {s!r}: {e}"]


D_RE = re.compile(r"<d\s+([^>]*?)/?>")


def render(data, text):
    notes = []

    def d(m):
        attrs = dict(re.findall(r'(\w+)\s*=\s*"([^"]*)"', m.group(1)))
        if "ref" in attrs:
            v, n = eval_ref(data, attrs["ref"])
            notes.extend(n)
            if v is None:
                return "[" + attrs["ref"] + "]"
            p = int(attrs.get("precision", "2") or 2)
            return fmt(round(v, p))
        if "const" in attrs:
            v = data.const(attrs["const"])
            return v if v is not None else "[" + attrs["const"] + "]"
        return "[" + " ".join(f"{k}={v}" for k, v in attrs.items()) + "]"
    out = D_RE.sub(d, text)
    out = re.sub(r"<n\s*/>", "\n", out)
    out = re.sub(r"<img[^>]*/>", "", out)
    out = re.sub(r"</?(c|s)\b[^>]*>", "", out)
    return out, notes


# ----------------------------------------------------------------------------- output

def dump(data, el, trace=False, ind=0, out=None):
    out = out if out is not None else []
    attrs = " ".join(f'{k}="{v}"' for k, v in el.attrib.items())
    note = ""
    n = data.notes.get(id(el))
    if n:
        note += " <!-- " + ", ".join(f"{k}={v}" for k, v in n.items()) + " -->"
    if trace and (ind <= 1) and data.src.get(id(el)):
        note += f" <!-- {data.src[id(el)]} -->"
    kids = [c for c in el if is_el(c)]
    head = "  " * ind + f"<{el.tag}" + (" " + attrs if attrs else "")
    if kids:
        out.append(head + ">" + note)
        for c in kids:
            dump(data, c, trace, ind + 1, out)
        out.append("  " * ind + f"</{el.tag}>")
    else:
        out.append(head + " />" + note)
    return out


# ----------------------------------------------------------------------------- commands

def cmd_find(data, a):
    rx = re.compile(a.pattern, re.I)
    keys = set(data.ix.key_files) | set(data.overlay_keys)
    hits = sorted(k for k in keys if rx.search(k[1]) and (not a.cat or k[0] == a.cat.lower()) and data.files_for(k))
    for cat, eid in hits[: a.limit]:
        cls = next((c for (ct, i, c) in data.ix.file_keys.get(data.files_for((cat, eid))[-1], []) if ct == cat and i == eid), "?")
        print(f"{cat:14} {cls:34} {eid}")
    if len(hits) > a.limit:
        print(f"... {len(hits) - a.limit} more (use --limit)")


def find_cats(data, eid, cat=None):
    if cat:
        return [cat.lower()] if data.exists(cat.lower(), eid) else []
    return sorted(c for c in data.ix.cats | {k[0] for k in data.overlay_keys} if data.exists(c, eid))


def cmd_show(data, a):
    cats = find_cats(data, a.id, a.cat)
    if not cats:
        print(f"no entry with id {a.id!r}" + (f" in {a.cat}" if a.cat else ""))
        return 1
    for c in cats:
        files = data.files_for((c, a.id))
        print(f"=== {c}/{a.id}   defined in: " + ", ".join(files))
        el = data.final(c, a.id)
        print("\n".join(dump(data, el, a.trace)))


def cmd_field(data, a):
    v, notes = eval_ref(data, a.expr)
    if v is None and not notes and TERM_RE.fullmatch(a.expr.strip()):
        pass
    m = TERM_RE.fullmatch(a.expr.strip())
    if m:
        try:
            raw = data.field(*m.groups())
        except LookupError as e:
            print(e)
            return 1
        print(raw if raw is not None else "(not set - engine default)")
        return
    print(fmt(v) if v is not None else "(unresolved)")
    for n in notes:
        print("  note:", n)


def cmd_const(data, a):
    name = a.name if a.name.startswith("$") else "$" + a.name
    defs = data.const_defs(name)
    if not defs:
        print("unknown const", name)
        return 1
    for f, v, e in defs:
        print(f"{f}: {v}" + ("  (expression)" if e else ""))
    print("=", data.const(name))


def cmd_tooltip(data, a):
    s = data.strings()
    if "/" in a.key:
        keys = [a.key]
    else:
        keys = []
        btn = data.final("button", a.key) if data.exists("button", a.key) else None
        for f in ("Name", "SimpleDisplayText", "Tooltip"):
            k = (btn.find(f).get("value") if btn is not None and btn.find(f) is not None else None) or f"Button/{f}/{a.key}"
            keys.append(k)
        for pre in ("Abil/Name/", "Hero/Name/", "Hero/Title/", "Hero/Description/", "Unit/Name/"):
            if pre + a.key in s:
                keys.append(pre + a.key)
    found = False
    for k in keys:
        if k not in s:
            continue
        found = True
        raw, f = s[k]
        text, notes = render(data, raw)
        print(f"--- {k}   ({f})")
        if a.raw:
            print("raw:", raw)
        print(text)
        for n in dict.fromkeys(notes):
            print("  note:", n)
    if not found:
        print("no strings found for", a.key, "(tried: " + ", ".join(keys) + ")")
        return 1


def cmd_refs(data, a):
    pat = re.compile(r"(?<![\w@])" + re.escape(a.id) + r"(?![\w@])")
    files = sorted(data.file_order, key=data.file_order.get)
    n = 0
    for rf in files:
        try:
            with open(absp(rf), encoding="utf-8", errors="replace") as fh:
                txt = fh.read()
        except OSError:
            continue
        if not pat.search(txt):
            continue
        for (cat, eid), els in data.file_entries(rf).items():
            for e in els:
                paths = []

                def walk(el, path):
                    for k, v in el.attrib.items():
                        if k == "id" and el is e:
                            continue
                        if pat.search(v):
                            paths.append(f"{path}@{k}={v}")
                    for c in el:
                        if is_el(c):
                            walk(c, path + "/" + c.tag + (f"[{c.get('index')}]" if c.get("index") else ""))
                walk(e, "")
                if paths:
                    n += 1
                    print(f"{cat}/{eid}  ({e.tag})  {rf}")
                    for p in paths[:8]:
                        print("    " + p)
                    if len(paths) > 8:
                        print(f"    ... {len(paths) - 8} more")
    if a.galaxy:
        for m in data.mods:
            for dp, _, fns in os.walk(os.path.join(absp(m), "base.stormdata")):
                for fn in fns:
                    if fn.endswith(".galaxy"):
                        p = os.path.join(dp, fn)
                        with open(p, encoding="utf-8", errors="replace") as fh:
                            for i, line in enumerate(fh, 1):
                                if pat.search(line):
                                    print(f"{rel(p)}:{i}: {line.strip()[:160]}")
    if not n:
        print("no catalog references found")


_LINES = {}


def line_of(rf, eid):
    if rf not in _LINES:
        m = {}
        try:
            with open(absp(rf), encoding="utf-8", errors="replace") as fh:
                for i, l in enumerate(fh, 1):
                    for x in re.findall(r'\bid="([^"]+)"', l):
                        m.setdefault(x, i)
        except OSError:
            pass
        _LINES[rf] = m
    return _LINES[rf].get(eid, 0)


def cmd_lint(data, a):
    work = os.path.normpath(os.path.abspath(a.mod))
    if inside_mods(work):
        print("note: linting a mod inside mods/ (read-only reference data)")
    if not os.path.isdir(os.path.join(work, "base.stormdata")):
        print(f"{a.mod}: no base.stormdata/ - not a mod folder")
        return 2
    data.add_mod(work)
    wr = rel(work)
    issues = []

    def add(level, where, msg):
        issues.append((level, where, msg))

    # structure
    for need in ("documentinfo", "componentlist.stormcomponents"):
        if not os.path.isfile(os.path.join(work, need)):
            add("WARN", wr, f"missing {need}")
    for p in data.ix.mod_missing.get(wr, []):
        add("ERROR", wr + "/base.stormdata/gamedata.xml", f"listed catalog does not exist: {p}")
    files = data.ix.mod_files.get(wr, [])
    listed = {os.path.normcase(os.path.normpath(f)) for f in files}   # paths in gamedata.xml are lowercased
    gd = os.path.join(work, "base.stormdata", "gamedata")
    for dp, _, fns in os.walk(gd):
        for fn in fns:
            if fn.lower().endswith(".xml") and os.path.normcase(os.path.normpath(rel(os.path.join(dp, fn)))) not in listed:
                add("WARN", rel(os.path.join(dp, fn)), "catalog file is not listed in base.stormdata/gamedata.xml (will not load)")
    for rf in files:
        try:
            parse_xml(absp(rf))
        except ET.ParseError as e:
            add("ERROR", rf, f"XML parse error: {e}")

    # entries
    work_keys = defaultdict(list)
    for rf in files:
        for cat, eid, cls in data.ix.file_keys.get(rf, []):
            work_keys[(cat, eid)].append((rf, cls))
    base_data = Data(data.ix, [], data.locale)
    for (cat, eid), defs in sorted(work_keys.items()):
        if len(defs) > 1:
            add("INFO", defs[0][0], f"{cat}/{eid} defined {len(defs)} times in this mod")
        if not eid.startswith("__default__") and base_data.exists(cat, eid):
            add("INFO", f"{defs[0][0]}:{line_of(defs[0][0], eid)}", f"{cat}/{eid} also exists in the game data - this merges into/overrides it")

    strings = data.strings()
    galaxy_text = ""
    for fn in os.listdir(work):
        if fn.lower().endswith(".galaxy"):
            with open(os.path.join(work, fn), encoding="utf-8", errors="replace") as fh:
                galaxy_text += fh.read() + "\n"
    for dp, _, fns in os.walk(os.path.join(work, "base.stormdata")):
        for fn in fns:
            if fn.endswith(".galaxy"):
                with open(os.path.join(dp, fn), encoding="utf-8", errors="replace") as fh:
                    galaxy_text += fh.read() + "\n"
    work_funcs = set(re.findall(r"^\s*[\w\[\]+ ]+?\s+(\w+)\s*\(", galaxy_text, re.M))

    def ref_check(where, sig_cat, ctxcat, value):
        rule = [ctxcat] if ctxcat else data.ix.ref_rule(sig_cat)
        if not rule:
            return
        for hint, cid in candidates(value):
            cats = [hint] if hint else list(rule)
            if any(data.exists(c, cid) for c in cats):
                return
            elsewhere = sorted({f.split("/base.stormdata")[0] for c in cats for f in data.ix.key_files.get((c, cid), ())})
            others = find_cats(data, cid)
            if elsewhere:
                add("WARN", where, f"{sig_cat.split(':', 1)[1]}={value!r}: defined only in mod(s) not loaded here: "
                                   + ", ".join(e.split("/")[-1] for e in elsewhere[:3]))
            elif others:
                add("INFO", where, f"{sig_cat.split(':', 1)[1]}={value!r}: exists only as {', '.join(others)}, expected {'/'.join(cats)}")
            else:
                add("ERROR", where, f"{sig_cat.split(':', 1)[1]}={value!r}: no {'/'.join(cats)} entry with id {cid!r}")
            return

    asset_roots = []
    for sub in os.listdir(work):
        if sub.endswith(".stormassets"):
            asset_roots.append(os.path.join(work, sub))

    def asset_ok(v):
        p = v.replace("\\", "/").lower().lstrip("./")
        if p in data.ix.assets:
            return True
        return any(os.path.isfile(os.path.join(r, *p.split("/"))) for r in asset_roots)

    for rf in files:
        try:
            entries = data.file_entries(rf)
        except ET.ParseError:
            continue
        for (cat, eid), els in entries.items():
            where = f"{rf}:{line_of(rf, eid)} {cat}/{eid}"
            for e in els:
                par = e.get("parent")
                if par and not data.exists(cat, par):
                    add("ERROR", where, f"parent {par!r} not found in catalog {cat}")
                decl = data.tokdecl(cat, eid)
                for k, v in e.attrib.items():
                    if k in decl and decl[k][0] and decl[k][0].endswith("Link"):
                        tcat = data.ix.cat_of(decl[k][0][:-4])
                        if not data.exists(tcat, v):
                            add("ERROR", where, f"token {k}={v!r}: no {tcat} entry")

                def walk(el):
                    sib = el.find("Catalog")
                    sibcat = sib.get("value").lower() if sib is not None and sib.get("value") else None
                    for c in el:
                        if not is_el(c):
                            continue
                        own = c.get("Catalog", "").lower() or None
                        for k, v in c.attrib.items():
                            if k in ("index", "removed", "Catalog") or c.tag in LINT_FREE_TEXT:
                                continue
                            v2 = v.replace("##id##", eid)
                            sig = f"{cat}:{c.tag}" if k == "value" else f"{cat}:{c.tag}@{k}"
                            ctx = own if own and k in ("Entry", "From", "To", "Link", "value") else None
                            if ctx is None and sibcat and c.tag in ("Entry", "From", "To") and k == "value":
                                ctx = sibcat
                            ref_check(where, sig, ctx, v2)
                            if v2.lower().endswith(ASSET_EXT) and not asset_ok(v2):
                                add("WARN", where, f"{c.tag}@{k}: asset not found: {v2}")
                            if c.tag in ("InitializerFunction", "DestructionFunction") and v2 not in work_funcs and v2 not in data.ix.galaxy_funcs:
                                add("ERROR", where, f"{c.tag}={v2!r}: no Galaxy function with that name")
                        walk(c)
                walk(e)
            # strings and resolved checks
            if eid.startswith("__default__"):
                continue
            if cat == "button":
                fe = data.final(cat, eid)
                nm = fe.find("Name")
                key = nm.get("value") if nm is not None and nm.get("value") else f"Button/Name/{eid}"
                if key not in strings:
                    add("WARN", where, f"no string {key}")
            if cat == "hero":
                fe = data.final(cat, eid)
                for f in ("Name",):
                    n = fe.find(f)
                    key = n.get("value") if n is not None else f"Hero/{f}/{eid}"
                    if key not in strings:
                        add("WARN", where, f"no string {key}")
                u = fe.find("Unit")
                if u is not None and not data.exists("unit", u.get("value", "")):
                    add("ERROR", where, f"hero unit {u.get('value')!r} (Unit field, default Hero##id##) does not exist")

                if u is not None and data.exists("unit", u.get("value", "")) and not data.exists("actor", u.get("value")):
                    add("WARN", where, f"hero unit {u.get('value')!r} has no CActorUnit with the same id (no model in game)")
                miss = []

                def walk2(el):
                    for c in el:
                        if is_el(c):
                            for k, v in c.attrib.items():
                                if v.lower().endswith(ASSET_EXT) and not asset_ok(v):
                                    miss.append(f"{c.tag}={v}")
                            walk2(c)
                walk2(fe)
                if miss:
                    add("WARN", where, f"{len(miss)} UI image(s) of the resolved hero (mostly ##id## defaults) not found; "
                                       "ship them or override the fields:\n        " + "\n        ".join(miss))

    # Galaxy <-> data
    libs = set()
    for (cat, eid), defs in work_keys.items():
        if cat == "game":
            for e, _ in data.contribs(cat, eid):
                for t in e.iter("TriggerLibs"):
                    libs.add(t.get("Id"))
    if galaxy_text.strip():
        prefixes = set(re.findall(r"\blib(\w{4})_InitLib\s*\(\s*\)\s*\{", galaxy_text))
        called = set(re.findall(r"\blib(\w{4})_InitLib\s*\(\s*\)\s*;", galaxy_text))
        for p in sorted(prefixes - libs - called):
            add("ERROR", wr, f"Galaxy library {p} is never initialised: add <CGame id=\"Dflt\"><TriggerLibs Id=\"{p}\"/></CGame> "
                            f"to gamedata/gamedata.xml, or call lib{p}_InitLib(); from a loader (maps: MapScript.galaxy / LibModuleLoader)")
        for fn, cat in (("TriggerAddEventPlayerEffectUsed", "effect"), ("TriggerAddEventUnitBehaviorChange", "behavior")):
            for name in set(re.findall(fn + r'\([^;]*?"(\w+)"', galaxy_text)):
                if not data.exists(cat, name):
                    add("ERROR", wr, f"Galaxy {fn} uses {name!r}: no {cat} entry")

    # tooltip refs in the work mod's strings
    sp = os.path.join(work, f"{data.locale}.stormdata", "localizeddata", "gamestrings.txt")
    if os.path.isfile(sp):
        with open(sp, encoding="utf-8-sig", errors="replace") as fh:
            for i, line in enumerate(fh, 1):
                for m in re.finditer(r'<d\s[^>]*ref="([^"]*)"', line):
                    for t in TERM_RE.finditer(m.group(1)):
                        cat, eid, path = t.groups()
                        if not data.exists(cat.lower(), eid):
                            add("WARN", f"{rel(sp)}:{i}", f"<d ref>: no {cat} entry {eid!r} (renders as 0)")
                        elif get_field(data.final(cat.lower(), eid), path) is None:
                            add("WARN", f"{rel(sp)}:{i}", f"<d ref>: {cat},{eid},{path} is not set (renders as 0)")

    order = {"ERROR": 0, "WARN": 1, "INFO": 2}
    issues = list(dict.fromkeys(issues))
    issues.sort(key=lambda x: (order[x[0]], x[1]))
    import fnmatch
    pats = [x.lower() for x in a.ignore]
    issues = [i for i in issues if not any(fnmatch.fnmatch(i[1].split(":")[0].lower(), "*" + q) for q in pats)]
    for lvl, where, msg in issues:
        if lvl == "INFO" and not a.verbose:
            continue
        print(f"{lvl:5} {where}: {msg}")
    c = Counter(i[0] for i in issues)
    print(f"\n{c['ERROR']} error(s), {c['WARN']} warning(s), {c['INFO']} info" + ("" if a.verbose else " (-v to show info)"))
    return 1 if c["ERROR"] else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", action="append", default=[], help="extra mod dir loaded after the default order")
    ap.add_argument("--locale", default="enus")
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("index"); p.add_argument("--rebuild", action="store_true")
    p = sp.add_parser("find"); p.add_argument("pattern"); p.add_argument("--cat"); p.add_argument("--limit", type=int, default=60)
    p = sp.add_parser("show"); p.add_argument("id"); p.add_argument("--cat"); p.add_argument("--trace", action="store_true")
    p = sp.add_parser("field"); p.add_argument("expr")
    p = sp.add_parser("const"); p.add_argument("name")
    p = sp.add_parser("tooltip"); p.add_argument("key"); p.add_argument("--raw", action="store_true")
    p = sp.add_parser("refs"); p.add_argument("id"); p.add_argument("--galaxy", action="store_true")
    p = sp.add_parser("lint"); p.add_argument("mod"); p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--ignore", action="append", default=[], help="skip issues in files matching this glob (e.g. '*mimic.xml')")
    a = ap.parse_args(argv)
    if a.cmd == "index":
        load_index(rebuild=a.rebuild)
        return 0
    data = Data(load_index(), a.mod, a.locale)
    return {"find": cmd_find, "show": cmd_show, "field": cmd_field, "const": cmd_const, "tooltip": cmd_tooltip,
            "refs": cmd_refs, "lint": cmd_lint}[a.cmd](data, a) or 0


if __name__ == "__main__":
    sys.exit(main())
