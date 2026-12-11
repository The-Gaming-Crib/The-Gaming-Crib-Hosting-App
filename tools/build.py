"""Builds the icons and the Windows, macOS and Linux packages into dist/."""
import io, os, shutil, struct, subprocess, tempfile, zipfile
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
DIST, DESK = ROOT / "dist", ROOT / "desktop"
NAME, VERSION = "The Gaming Crib Hosting", "1.1.0"

def icon(size=1024, rounded=False):
    im = Image.open(ROOT / "assets/logo.jpg").convert("RGBA").resize((1024, 1024), Image.LANCZOS)
    if rounded:  # desktop icons get rounded corners; Android and Play want a full square
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, 1023, 1023), 200, fill=255)
        im.putalpha(mask)
    return im.resize((size, size), Image.LANCZOS)

def windows_resource(path):
    """Writes a COFF .syso holding the exe icon, which the Go linker picks up."""
    sizes = [16, 32, 48, 256]
    images = []
    for s in sizes:
        b = io.BytesIO(); icon(s, True).save(b, "PNG"); images.append(b.getvalue())
    group = struct.pack("<HHH", 0, 1, len(sizes))
    for i, (s, data) in enumerate(zip(sizes, images)):
        group += struct.pack("<BBBBHHIH", s % 256, s % 256, 0, 0, 1, 32, len(data), i + 1)
    types = [(3, [(i + 1, d) for i, d in enumerate(images)]), (14, [(1, group)])]
    dir_size = lambda n: 16 + 8 * n
    n_leaves = sum(len(v) for _, v in types)
    names_at = dir_size(len(types))
    langs_at = names_at + sum(dir_size(len(v)) for _, v in types)
    entries_at = langs_at + n_leaves * dir_size(1)
    data_at = entries_at + n_leaves * 16
    header = lambda n: struct.pack("<IIHHHH", 0, 0, 0, 0, 0, n)
    SUB = 0x80000000
    root, names, langs, entries, blob, relocs = header(len(types)), b"", b"", b"", b"", []
    name_off, leaf = names_at, 0
    for type_id, items in types:
        root += struct.pack("<II", type_id, SUB | name_off)
        names += header(len(items))
        for item_id, data in items:
            names += struct.pack("<II", item_id, SUB | (langs_at + leaf * dir_size(1)))
            langs += header(1) + struct.pack("<II", 0x409, entries_at + leaf * 16)
            relocs.append(entries_at + leaf * 16)
            entries += struct.pack("<IIII", data_at + len(blob), len(data), 0, 0)
            blob += data + b"\0" * (-len(data) % 8)
            leaf += 1
        name_off += dir_size(len(items))
    section = root + names + langs + entries + blob
    raw_at = 20 + 40
    reloc_at = raw_at + len(section)
    sym_at = reloc_at + 10 * len(relocs)
    coff = struct.pack("<HHIIIHH", 0x8664, 1, 0, sym_at, 1, 0, 0)
    coff += struct.pack("<8sIIIIIIHHI", b".rsrc", 0, 0, len(section), raw_at, reloc_at, 0, len(relocs), 0, 0x40000040)
    coff += section
    for r in relocs:
        coff += struct.pack("<IIH", r, 0, 3)  # IMAGE_REL_AMD64_ADDR32NB
    coff += struct.pack("<8sIhHBB", b".rsrc", 0, 1, 0, 3, 0) + struct.pack("<I", 4)
    path.write_bytes(coff)

def go_build(goos, arch, out, flags="-s -w"):
    env = dict(os.environ, GOOS=goos, GOARCH=arch, CGO_ENABLED="0", GOTOOLCHAIN="local")
    subprocess.run(["go", "build", "-trimpath", "-ldflags", flags, "-o", str(out), "."], cwd=DESK, env=env, check=True)

def universal(parts, out):
    cpus = {"amd64": (0x01000007, 3), "arm64": (0x0100000C, 0)}
    head, body, off = struct.pack(">II", 0xCAFEBABE, len(parts)), b"", 0x4000
    for arch, p in parts:
        data = p.read_bytes()
        head += struct.pack(">IIIII", *cpus[arch], off, len(data), 14)
        data += b"\0" * (-len(data) % 0x4000)
        body += data; off += len(data)
    out.write_bytes(head + b"\0" * (0x4000 - len(head)) + body)

def mac(tmp):
    parts = []
    for arch in ("amd64", "arm64"):
        p = tmp / arch; go_build("darwin", arch, p); parts.append((arch, p))
    universal(parts, tmp / "tgc-panel")
    icns = io.BytesIO(); icon(rounded=True).save(icns, "ICNS")
    plist = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>{NAME}</string>
<key>CFBundleIdentifier</key><string>net.thegamingcrib.panel</string>
<key>CFBundleExecutable</key><string>tgc-panel</string>
<key>CFBundleIconFile</key><string>icon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>{VERSION}</string>
<key>CFBundleVersion</key><string>{VERSION}</string>
</dict></plist>
"""
    with zipfile.ZipFile(DIST / "The-Gaming-Crib-Hosting-macOS.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for rel, data, mode in [("MacOS/tgc-panel", (tmp / "tgc-panel").read_bytes(), 0o755),
                                ("Info.plist", plist.encode(), 0o644),
                                ("Resources/icon.icns", icns.getvalue(), 0o644)]:
            info = zipfile.ZipInfo(f"{NAME}.app/Contents/{rel}", (2026, 12, 11, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100000 | mode) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)

def linux(tmp):
    pkg = tmp / "deb"
    for d in ("DEBIAN", "usr/bin", "usr/share/applications", "usr/share/icons/hicolor/256x256/apps"):
        (pkg / d).mkdir(parents=True)
    go_build("linux", "amd64", pkg / "usr/bin/tgc-panel")
    (pkg / "DEBIAN/control").write_text(f"Package: tgc-panel\nVersion: {VERSION}\nArchitecture: amd64\nMaintainer: The Gaming Crib\nRecommends: xdg-utils\nDescription: The Gaming Crib Hosting desktop app\n")
    (pkg / "usr/share/applications/tgc-panel.desktop").write_text(
        f"[Desktop Entry]\nType=Application\nName={NAME}\nExec=tgc-panel\nIcon=tgc-panel\nCategories=Network;\n"
        "Actions=menu;games;web;billing;\n"
        "[Desktop Action menu]\nName=Show menu\nExec=tgc-panel --menu\n"
        "[Desktop Action games]\nName=Game servers\nExec=tgc-panel --panel=games\n"
        "[Desktop Action web]\nName=Web hosting\nExec=tgc-panel --panel=web\n"
        "[Desktop Action billing]\nName=Billing\nExec=tgc-panel --panel=billing\n")
    icon(256, True).save(pkg / "usr/share/icons/hicolor/256x256/apps/tgc-panel.png")
    for p in [pkg, *pkg.rglob("*")]:
        p.chmod(0o755 if p.is_dir() or p.name == "tgc-panel" and p.parent.name == "bin" else 0o644)
    subprocess.run(["dpkg-deb", "--root-owner-group", "--build", str(pkg), str(DIST / "The-Gaming-Crib-Hosting-Linux.deb")], check=True)

DIST.mkdir(exist_ok=True)
for density, px in {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}.items():
    d = ROOT / f"android/app/src/main/res/mipmap-{density}"; d.mkdir(parents=True, exist_ok=True)
    icon(px).save(d / "ic_launcher.png")
icon(512).save(ROOT / "android/play-store-icon-512.png")
icon(256, True).save(DESK / "logo.png")
syso = DESK / "icon_windows_amd64.syso"
windows_resource(syso)
go_build("windows", "amd64", DIST / "The-Gaming-Crib-Hosting-Windows.exe", "-s -w -H=windowsgui")
with tempfile.TemporaryDirectory() as t:
    mac(Path(t)); linux(Path(t))
shutil.make_archive(str(DIST / "The-Gaming-Crib-Hosting-Android-project"), "zip", ROOT / "android")
