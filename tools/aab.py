"""Builds a signed Android App Bundle: the same app as apk.py, with protobuf manifest and resources."""
import io, subprocess, zipfile
import apk
from dexer import uleb
from apk import ATTR, NS, REF, STR, INT, HEX, BOOL, ROOT, PKG

def varint(v):
    return uleb(v & 0xFFFFFFFFFFFFFFFF)
def num(field, v):
    return varint(field << 3) + varint(v)
def msg(field, data):
    if isinstance(data, str): data = data.encode()
    return varint(field << 3 | 2) + varint(len(data)) + data

REFS = {0x01030129: "android:style/Theme.DeviceDefault.NoActionBar", 0x7f010000: "drawable/icon"}

def attribute(name, typ, val):
    out = msg(1, NS) if name in ATTR else b""
    out += msg(2, name)
    if typ == STR:
        text, item = val, None
    elif typ == REF:
        text, item = "@" + REFS[val], msg(1, num(2, val) + msg(3, REFS[val]))
    elif typ == BOOL:
        text, item = "true" if val else "false", msg(7, num(8, 1 if val else 0))
    else:
        text, item = (hex(val), msg(7, num(7, val))) if typ == HEX else (str(val), msg(7, num(6, val)))
    out += msg(3, text)
    if name in ATTR: out += num(5, ATTR[name])
    if item: out += msg(6, item)
    return out

def element(node, root=False):
    tag, attrs, kids = node
    out = msg(1, msg(1, "android") + msg(2, NS)) if root else b""
    out += msg(3, tag)
    for name, (typ, val) in sorted(attrs.items(), key=lambda kv: ATTR.get(kv[0], 1 << 32)):
        out += msg(4, attribute(name, typ, val))
    for kid in kids:
        out += msg(5, element(kid))
    return msg(1, out)   # XmlNode.element

def resources_pb():
    file_ref = msg(5, msg(1, "res/drawable/icon.png") + num(2, 1))
    config_value = msg(1, b"") + msg(2, msg(4, file_ref))
    entry = msg(1, b"") + msg(2, "icon") + msg(6, config_value)
    rtype = msg(1, num(1, 1)) + msg(2, "drawable") + msg(3, entry)
    return msg(2, msg(1, num(1, 0x7F)) + msg(2, PKG) + msg(3, rtype))

def build():
    icon = (ROOT / "android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png").read_bytes()
    out = ROOT / "dist/The-Gaming-Crib-Hosting.aab"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in [("BundleConfig.pb", msg(1, msg(2, "1.18.1"))),
                           ("base/manifest/AndroidManifest.xml", element(apk.manifest_tree(), root=True)),
                           ("base/dex/classes.dex", apk.dex()),
                           ("base/res/drawable/icon.png", icon),
                           ("base/resources.pb", resources_pb())]:
            z.writestr(zipfile.ZipInfo(name, (2026, 12, 11, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
    keys = ROOT / "signing"
    subprocess.run(["jarsigner", "-keystore", str(keys / "upload.jks"), "-storepass:file", str(keys / "password.txt"),
                    "-sigalg", "SHA256withRSA", "-digestalg", "SHA-256", str(out), "upload"], check=True, capture_output=True)
    return out

if __name__ == "__main__":
    print(build())
