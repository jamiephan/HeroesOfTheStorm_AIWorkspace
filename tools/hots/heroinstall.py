"""Stage a custom hero as a lintable .stormmod and/or install it into the Try Mode 2.0 map, from a JSON config.

  python -I tools/hots/heroinstall.py <hero.json> stage       -> <stage_dir> (lint: hots.py lint <stage_dir>)
  python -I tools/hots/heroinstall.py <hero.json> trymode     -> copy XML / sounds / assets / strings into the map
  python -I tools/hots/heroinstall.py <hero.json> uninstall   -> remove exactly what trymode added

Config (paths relative to the JSON file):
  {"id": "MyHero",                          # folder under Mods/GameData/, marker name in SoundData.xml
   "data_dir": "data",                      # holds the XMLs and strings below
   "xmls": ["MyHeroData.xml", "MyHeroArtData.xml"],   # -> Mods/GameData/<id>/, listed in the map's GameData.xml
   "map_sounds": "MyHeroMapSoundData.xml",  # optional: CSounds, merged into BSD/GameData/SoundData.xml (a CSound in an
                                            #   included Mods/GameData catalog is never registered: trymode-modding §1)
   "strings": "GameStrings.txt",            # merged by key into enus GameStrings.txt
   "assets_dir": "build/assets",            # tree copied into base.stormassets (Assets/Textures, Assets/Effects, ...)
   "files": {"Assets/Units/Heroes/Storm_Hero_MyHero/Storm_Hero_MyHero.m3": "build/model/Storm_Hero_MyHero.m3"},
   "stage_dir": "build/MyHero.stormmod",
   "map": "<optional, default the Try Mode 2.0 clone>"}
Re-runnable: strings merge by key, GameData.xml lines are added once, the sound block is replaced between markers.
Never writes under mods/.
"""
import os, sys, shutil, re, json

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')).replace('\\', '/')   # repo root
DEFAULT_MAP = ROOT + '/HeroesOfTheStorm_TryMode2.0/(10)trymemode.stormmap'


def guard(p):
    if os.path.abspath(p).replace('\\', '/').lower().startswith(ROOT.lower() + '/mods'):
        sys.exit('refusing to write inside mods/: ' + p)
    return p


class Hero:
    def __init__(self, cfg_path):
        base = os.path.dirname(os.path.abspath(cfg_path))
        c = json.load(open(cfg_path, encoding='utf-8'))
        rel = lambda p: os.path.normpath(os.path.join(base, p)) if p else None
        self.id = c['id']
        self.data = rel(c['data_dir'])
        self.xmls = c['xmls']
        self.map_sounds = rel(os.path.join(c['data_dir'], c['map_sounds'])) if c.get('map_sounds') else None
        self.strings = os.path.join(self.data, c.get('strings', 'GameStrings.txt'))
        self.assets = rel(c.get('assets_dir'))
        self.files = {dst: rel(src) for dst, src in c.get('files', {}).items()}
        self.stage_dir = rel(c.get('stage_dir', 'build/%s.stormmod' % self.id))
        self.map = c.get('map', DEFAULT_MAP)
        self.mark0 = '<!-- %s BEGIN (heroinstall.py) -->' % self.id
        self.mark1 = '<!-- %s END -->' % self.id
        self.mark_re = re.compile(r'[ \t]*<!-- %s BEGIN[^>]*-->.*?<!-- %s END -->[ \t]*\n?' % ((re.escape(self.id),) * 2), re.S)

    # ------------------------------------------------------------ pieces
    def sound_entries(self):
        if not self.map_sounds:
            return ''
        t = open(self.map_sounds, encoding='utf-8').read()
        return t[t.index('<Catalog>') + len('<Catalog>'):t.rindex('</Catalog>')].strip('\n')

    def merge_map_sounds(self, sd, remove=False):
        s = open(sd, encoding='utf-8').read()
        s = self.mark_re.sub('', s)
        body = '' if remove else self.sound_entries()
        if body:
            i = s.rindex('</Catalog>')
            s = s[:i].rstrip() + '\n    ' + self.mark0 + '\n' + body + '\n    ' + self.mark1 + '\n' + s[i:]
        with open(guard(sd), 'w', encoding='utf-8', newline='') as f:
            f.write(s)

    def asset_files(self):
        """(relative dst, src) for everything copied into base.stormassets"""
        out = []
        if self.assets:
            for d, _, fs in os.walk(self.assets):
                for f in fs:
                    src = os.path.join(d, f)
                    out.append((os.path.relpath(src, self.assets).replace('\\', '/'), src))
        out += list(self.files.items())
        return out

    def assets_into(self, base):
        for rel, src in self.asset_files():
            dst = os.path.join(base, rel)
            os.makedirs(guard(os.path.dirname(dst)), exist_ok=True)
            shutil.copy2(src, guard(dst))

    def our_strings(self):
        with open(self.strings, encoding='utf-8-sig') as f:
            return [l.rstrip('\r\n') for l in f if l.strip()]

    def merge_strings(self, gs, remove=False):
        ours = self.our_strings()
        keys = {l.split('=', 1)[0] for l in ours}
        with open(gs, encoding='utf-8-sig') as f:
            theirs = [l.rstrip('\r\n') for l in f]
        kept = [l for l in theirs if l.split('=', 1)[0] not in keys]
        while kept and not kept[-1].strip():
            kept.pop()
        with open(guard(gs), 'w', encoding='utf-8-sig', newline='') as f:
            f.write('\r\n'.join(kept + ([] if remove else ours)) + '\r\n')
        return len(ours)

    def edit_gamedata(self, gd, remove=False):
        s = open(gd, encoding='utf-8').read()
        lines = [l for l in s.splitlines() if l.strip().startswith('<Catalog path=')]
        ours = ['<Catalog path="Mods/GameData/%s/%s"/>' % (self.id, x) for x in self.xmls]
        lines = [l for l in lines if l.strip() not in ours]
        if not remove:
            lines += ['  ' + e for e in ours]
        lines.sort(key=lambda l: l.strip().lower())        # build:xml writes them sorted
        head = s[:s.index('<Includes>') + len('<Includes>')]
        with open(guard(gd), 'w', encoding='utf-8', newline='') as f:
            f.write(head + '\n' + '\n'.join(lines) + '\n</Includes>')

    # ------------------------------------------------------------ commands
    def stage(self):
        mod = self.stage_dir
        if os.path.isdir(mod):
            shutil.rmtree(guard(mod))
        bsd = mod + '/base.stormdata'
        os.makedirs(guard(bsd + '/GameData')); os.makedirs(mod + '/enus.stormdata/LocalizedData')
        xmls = list(self.xmls) + ([os.path.basename(self.map_sounds)] if self.map_sounds else [])
        for x in xmls:
            os.makedirs(os.path.dirname(bsd + '/GameData/' + x), exist_ok=True)
            shutil.copy2(os.path.join(self.data, x), bsd + '/GameData/' + x)
        with open(bsd + '/GameData.xml', 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="us-ascii"?>\n<Includes>\n' + ''.join('    <Catalog path="GameData/%s" />\n' % x for x in xmls) + '</Includes>\n')
        shutil.copy2(self.strings, mod + '/enus.stormdata/LocalizedData/GameStrings.txt')
        with open(mod + '/DocumentInfo', 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="utf-8"?>\n<DocInfo>\n    <Dependencies>\n        <Value>bnet:Heroes of the Storm (Data Mod)/0.0/999,file:Mods/HeroesData.StormMod</Value>\n    </Dependencies>\n</DocInfo>\n')
        with open(mod + '/ComponentList.StormComponents', 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="us-ascii"?>\n<Components>\n    <DataComponent Type="gada">GameData</DataComponent>\n    <DataComponent Type="text" Locale="enUS">GameText</DataComponent>\n    <DataComponent Type="info">DocumentInfo</DataComponent>\n</Components>\n')
        self.assets_into(mod + '/base.stormassets')
        print('STAGED', mod)

    def trymode(self):
        bsd = self.map + '/base.stormdata'
        dst = bsd + '/Mods/GameData/' + self.id
        os.makedirs(guard(dst), exist_ok=True)
        for x in self.xmls:
            os.makedirs(guard(os.path.dirname(dst + '/' + x)), exist_ok=True)
            shutil.copy2(os.path.join(self.data, x), guard(dst + '/' + x))
        self.edit_gamedata(bsd + '/GameData.xml')
        self.merge_map_sounds(bsd + '/GameData/SoundData.xml')
        self.assets_into(self.map + '/base.stormassets')
        n = self.merge_strings(self.map + '/enus.stormdata/LocalizedData/GameStrings.txt')
        print('INSTALLED into', self.map, '(%d strings, %d asset files)' % (n, len(self.asset_files())))

    def uninstall(self):
        bsd = self.map + '/base.stormdata'
        d = bsd + '/Mods/GameData/' + self.id
        for x in self.xmls:
            p = os.path.join(d, x)
            if os.path.isfile(p):
                os.remove(guard(p))
        if os.path.isdir(d) and not os.listdir(d):
            os.rmdir(guard(d))
        self.edit_gamedata(bsd + '/GameData.xml', remove=True)
        self.merge_map_sounds(bsd + '/GameData/SoundData.xml', remove=True)
        n = 0
        for rel, _ in self.asset_files():
            p = os.path.join(self.map, 'base.stormassets', rel)
            if os.path.isfile(p):
                os.remove(guard(p)); n += 1
        self.merge_strings(self.map + '/enus.stormdata/LocalizedData/GameStrings.txt', remove=True)
        print('UNINSTALLED from', self.map, '(%d asset files removed)' % n)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    h = Hero(sys.argv[1])
    for cmd in sys.argv[2:] or ['stage']:
        {'stage': h.stage, 'trymode': h.trymode, 'uninstall': h.uninstall}[cmd]()
