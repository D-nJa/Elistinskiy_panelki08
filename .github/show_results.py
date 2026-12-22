"""TEMPORARY: put the test log and the screenshots on the run page as annotations (10 per level and step)."""
import base64
import glob
import io
import os
import sys

from PIL import Image

esc = lambda s: s.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
KINDS = ["notice", "warning", "error"]
out = []
if sys.argv[1] == "log":
    text = open("test.log", encoding="utf-8", errors="replace").read() if os.path.exists("test.log") else "no log"
    size = int(sys.argv[2])
    text = text[size * 30 * 3800:]
    out = [(f"log{size}.{k // 3800:02}", text[k:k + 3800]) for k in range(0, len(text), 3800)]
else:
    for f in sorted(glob.glob("shots/*.png")):
        im = Image.open(f).convert("RGB")
        im = im.resize((300, round(im.height * 300 / im.width)), Image.LANCZOS)
        b = io.BytesIO()
        im.save(b, "WEBP", quality=40, method=6)
        d = base64.b64encode(b.getvalue()).decode()
        out += [(f"img {os.path.basename(f)[:-4]}.{k // 4000}", d[k:k + 4000]) for k in range(0, len(d), 4000)]
for i, (name, data) in enumerate(out[:30]):
    print(f"::{KINDS[i // 10]} title={name}::{esc(data)}")
print("pieces", len(out))
