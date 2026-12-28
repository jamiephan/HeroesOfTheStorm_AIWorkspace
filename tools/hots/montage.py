"""Contact sheet of every PNG in a folder: tools/.venv/Scripts/python -I tools/hots/montage.py <png_dir> <out.png> [cols]"""
import sys, glob, os
from PIL import Image, ImageDraw
files = sorted(glob.glob(os.path.join(sys.argv[1], '*.png'))); out = sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 4; S = 256
if not files:
    sys.exit('no PNGs in ' + sys.argv[1])
rows = (len(files) + cols - 1) // cols
m = Image.new('RGB', (cols * S, rows * S), 'white'); d = ImageDraw.Draw(m)
for i, f in enumerate(files):
    im = Image.open(f).convert('RGB').resize((S, S)); x, y = (i % cols) * S, (i // cols) * S
    m.paste(im, (x, y)); d.text((x + 4, y + 4), os.path.basename(f)[:-4], fill='black')
m.save(out)
