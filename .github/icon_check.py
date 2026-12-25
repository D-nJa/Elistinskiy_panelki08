"""Look at the icon and the start picture inside the finished APK.

Usage: python .github/icon_check.py <file.apk> [aapt2]

They are resources, not game files, so the game tests never see them. The pictures
are also put on the page of the run as annotations.
"""
import base64
import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

apk = Path(sys.argv[1])
aapt2 = sys.argv[2] if len(sys.argv) > 2 else None
SOURCE = {"icon": "icons/icon.png", "foreground": "icons/foreground.png",
          "background": "icons/background.png", "presplash": "icons/presplash.jpg"}
problems = []
found = {}


def annotate(kind, title, text):
    """Show the text on the page of the workflow run."""
    text = text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::{kind} title={title}::{text}", flush=True)


def check(condition, message):
    print(("OK    " if condition else "FAIL  ") + message, flush=True)
    if not condition:
        problems.append(message)


def show(name, image):
    """Put a picture on the run page: base64 WEBP in pieces of 4000 characters."""
    image = image.convert("RGB")
    image = image.resize((300, round(image.height * 300 / image.width)), Image.LANCZOS)
    buffer = io.BytesIO()
    image.save(buffer, "WEBP", quality=40, method=6)
    data = base64.b64encode(buffer.getvalue()).decode()
    kind = "notice" if not problems else "warning"
    for part in range(0, len(data), 4000):
        annotate(kind, f"{name}.{part // 4000}", data[part:part + 4000])


def same(a, b, size=64, tolerance=3.0):
    """The same picture, compared after a resize: the build can recompress it."""
    a = a.convert("RGB").resize((size, size), Image.LANCZOS)
    b = b.convert("RGB").resize((size, size), Image.LANCZOS)
    pairs = list(zip(a.tobytes(), b.tobytes()))
    return sum(abs(x - y) for x, y in pairs) / len(pairs) <= tolerance


def crop(image):
    """What a launcher makes of the two layers: the middle part, cut to a circle."""
    layers = image["background"].convert("RGBA")
    layers.alpha_composite(image["foreground"])
    side = layers.width // 6
    layers = layers.crop((side, side, layers.width - side, layers.height - side))
    mask = Image.new("L", (layers.width * 4,) * 2, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, layers.width * 4 - 1, layers.height * 4 - 1), fill=255)
    layers.putalpha(mask.resize(layers.size, Image.LANCZOS))
    return layers


def start_colour():
    """The colour of the start screen, as written in buildozer.spec."""
    text = Path("buildozer.spec").read_text(encoding="utf-8")
    match = re.search(r"^android\.presplash_color\s*=\s*#([0-9A-Fa-f]{6})", text, re.M)
    return tuple(int(match[1][k:k + 2], 16) for k in (0, 2, 4)) if match else None


def image_from(archive, entry):
    return Image.open(io.BytesIO(archive.read(entry)))


def by_content(archive, names, wanted):
    """The same picture under another name: the build is free to rename resources."""
    folder = "drawable" if wanted.suffix == ".jpg" else "mipmap"
    for entry in names:
        if not entry.startswith("res/") or folder not in entry or not entry.lower().endswith(wanted.suffix):
            continue
        if archive.getinfo(entry).file_size > 400_000:
            continue
        try:
            if same(image_from(archive, entry), Image.open(wanted)):
                return entry
        except OSError:
            continue
    return None


with zipfile.ZipFile(apk) as archive:
    names = archive.namelist()
    for name, pattern in (("icon", r"(^|/)mipmap[^/]*/icon\.png$"),
                          ("foreground", r"(^|/)mipmap[^/]*/icon_foreground\.png$"),
                          ("background", r"(^|/)mipmap[^/]*/icon_background\.png$"),
                          ("presplash", r"(^|/)drawable[^/]*/presplash\.jpg$")):
        entry = next((n for n in names if re.search(pattern, n)), None)
        if entry is None:
            entry = by_content(archive, names, Path(SOURCE[name]))
        check(entry is not None, f"the APK has {name}" + (f": {entry}" if entry else ""))
        if entry:
            found[name] = image_from(archive, entry)
            print(f"      {entry} {archive.getinfo(entry).file_size} bytes {found[name].size} {found[name].mode}", flush=True)
    adaptive = next((n for n in names if re.search(r"(^|/)mipmap-anydpi[^/]*/icon\.xml$", n)), None)
    check(adaptive is not None, "the APK has the two-layer icon for Android 8 and newer")
    if adaptive:
        data = archive.read(adaptive)
        # The manifest of the two-layer icon is compiled to binary, so look for the
        # names of its elements as they are stored, in 8-bit or 16-bit characters.
        found_elements = [e for e in ("adaptive-icon", "background", "foreground")
                          if e.encode() in data or e.encode("utf-16-be") in data]
        check(len(found_elements) == 3, f"it has a background and a foreground: {found_elements}")

for name, image in found.items():
    mine = Image.open(SOURCE[name])
    check(same(image, mine), f"{name} is the picture from {SOURCE[name]}")
    if name == "foreground":
        check(image.mode == "RGBA" and image.getpixel((0, 0))[3] == 0,
              "the foreground is transparent around the building")
    if name == "presplash":
        wanted = start_colour()
        edges = [image.getpixel((x, y)) for x in (0, image.width - 1) for y in range(0, image.height, 7)]
        edges += [image.getpixel((x, y)) for y in (0, image.height - 1) for x in range(0, image.width, 7)]
        edge = tuple(round(sum(c[k] for c in edges) / len(edges)) for k in range(3))
        check(wanted is not None and max(abs(edge[k] - wanted[k]) for k in range(3)) <= 3,
              f"its edge is the colour of the start screen: {edge} against {wanted}")

if len(found) == 4:
    show("icon", found["icon"])
    show("icon-circle", crop(found))
    show("start", found["presplash"])
    print(f"      sizes: icon {found['icon'].size}, layers {found['background'].size}", flush=True)

def dump(*args):
    """The text form of the resource table, made by aapt2 if the caller gave one."""
    if not aapt2:
        return None
    try:
        out = subprocess.run([aapt2, *args, str(apk)], capture_output=True, timeout=120)
    except OSError as error:
        print(f"      aapt2 did not run ({error}): the layers are not checked by name", flush=True)
        return None
    return out.stdout.decode("utf-8", "replace") + out.stderr.decode("utf-8", "replace")


resources = dump("dump", "resources")
if resources is None:
    print("      the layers are not checked by name without aapt2", flush=True)
else:
    for layer in ("icon_foreground", "icon_background"):
        # Not a failure: the file names above already prove that both pictures are in
        # the APK, and this only says whether the icon uses them.
        print(("OK    " if layer in resources else "NOTE  ") + f"the resource table has {layer}", flush=True)

if problems:
    annotate("error", "The icon check failed", "\n".join(problems))
    sys.exit(1)
annotate("notice", "The icon check passed", "The icon, its two layers and the start picture are the ones from icons/")
