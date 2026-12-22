"""TEMPORARY: is every native library in the APK ready for 16 KB memory pages?"""
import collections
import io
import struct
import sys
import tarfile
import zipfile


def align(data):
    wide = data[4] == 2
    phoff, = struct.unpack_from("<Q" if wide else "<I", data, 32 if wide else 28)
    size, count = struct.unpack_from("<HH", data, 54 if wide else 42)
    found = []
    for i in range(count):
        at = phoff + i * size
        if struct.unpack_from("<I", data, at)[0] == 1:
            found.append(struct.unpack_from("<Q" if wide else "<I", data, at + (48 if wide else 28))[0])
    return min(found)


result = collections.defaultdict(lambda: collections.defaultdict(list))
with zipfile.ZipFile(sys.argv[1]) as apk:
    for name in apk.namelist():
        if not name.startswith("lib/"):
            continue
        abi, data = name.split("/")[1], apk.read(name)
        if data[:4] == b"\x7fELF":
            result[abi][align(data)].append(name.split("/")[-1])
        else:
            with tarfile.open(fileobj=io.BytesIO(data)) as tar:
                for item in tar:
                    if item.isfile() and item.name.endswith(".so"):
                        inner = tar.extractfile(item).read()
                        if inner[:4] == b"\x7fELF":
                            result[abi][align(inner)].append(item.name.split("/")[-1])
text = "%0A".join(f"{abi} {a}: {len(n)} files, {' '.join(n[:12])}" for abi, r in result.items() for a, n in sorted(r.items()))
print("::notice title=alignment::" + text)
