"""Builds a signed APK with no Android SDK: writes the manifest, resources and DEX directly."""
import hashlib, io, os, secrets, struct, subprocess, sys, tempfile, zipfile, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG, START, HOST = "net.thegamingcrib.panel", "https://panel.thegamingcrib.net", "panel.thegamingcrib.net"
u16 = lambda v: struct.pack("<H", v)
u32 = lambda v: struct.pack("<I", v & 0xFFFFFFFF)
pad4 = lambda b: b + b"\0" * (-len(b) % 4)

def chunk(kind, header_extra, body):
    hs = 8 + len(header_extra)
    return struct.pack("<HHI", kind, hs, hs + len(body)) + header_extra + body

def string_pool(strings):
    offs, data = b"", b""
    for s in strings:
        e = s.encode()
        assert len(e) < 128
        offs += u32(len(data)); data += bytes([len(s), len(e)]) + e + b"\0"
    data = pad4(data)
    return chunk(1, struct.pack("<IIIII", len(strings), 0, 0x100, 28 + len(offs), 0), offs + data)

# ---------------------------------------------------------------- manifest
ATTR = {"theme": 0x01010000, "label": 0x01010001, "icon": 0x01010002, "name": 0x01010003,
        "exported": 0x01010010, "configChanges": 0x0101001f, "minSdkVersion": 0x0101020c, "maxSdkVersion": 0x01010271,
        "versionCode": 0x0101021b, "versionName": 0x0101021c, "windowSoftInputMode": 0x0101022b,
        "targetSdkVersion": 0x01010270, "enableOnBackInvokedCallback": 0x0101066c, "allowBackup": 0x01010280, "usesCleartextTraffic": 0x010104ec}
NS = "http://schemas.android.com/apk/res/android"
REF, STR, INT, HEX, BOOL = 1, 3, 0x10, 0x11, 0x12

def manifest_tree():
    return ("manifest", {"versionCode": (INT, 7), "versionName": (STR, "1.3.0"), "package": (STR, PKG)}, [
        ("uses-sdk", {"minSdkVersion": (INT, 24), "targetSdkVersion": (INT, 36)}, []),
        ("uses-permission", {"name": (STR, "android.permission.INTERNET")}, []),
        ("uses-permission", {"name": (STR, "android.permission.USE_BIOMETRIC")}, []),
        ("uses-permission", {"name": (STR, "android.permission.WRITE_EXTERNAL_STORAGE"), "maxSdkVersion": (INT, 28)}, []),
        ("application", {"theme": (REF, 0x01030129), "label": (STR, "The Gaming Crib Hosting"), "icon": (REF, 0x7f010000),
                         "allowBackup": (BOOL, 0), "enableOnBackInvokedCallback": (BOOL, 0), "usesCleartextTraffic": (BOOL, 0)}, [
            ("activity", {"name": (STR, PKG + ".MainActivity"), "exported": (BOOL, -1),
                          "configChanges": (HEX, 0x0FA0), "windowSoftInputMode": (HEX, 0x10)}, [
                ("intent-filter", {}, [
                    ("action", {"name": (STR, "android.intent.action.MAIN")}, []),
                    ("category", {"name": (STR, "android.intent.category.LAUNCHER")}, [])])])])])

def manifest():
    tree = manifest_tree()
    strings = sorted(ATTR, key=ATTR.get)
    resmap = chunk(0x180, b"", b"".join(u32(ATTR[n]) for n in strings))
    def s(v):
        if v not in strings: strings.append(v)
        return strings.index(v)
    node = struct.pack("<II", 1, 0xFFFFFFFF)
    def element(tag, attrs, kids):
        items = sorted(attrs.items(), key=lambda kv: ATTR.get(kv[0], 1 << 32))
        body = b""
        for name, (typ, val) in items:
            raw = s(val) if typ == STR else 0xFFFFFFFF
            data = raw if typ == STR else val
            body += u32(s(NS) if name in ATTR else 0xFFFFFFFF) + u32(s(name)) + u32(raw) + struct.pack("<HBB", 8, 0, typ) + u32(data)
        start = chunk(0x102, node, struct.pack("<IIHHHHHH", 0xFFFFFFFF, s(tag), 20, 20, len(items), 0, 0, 0) + body)
        return start + b"".join(element(*k) for k in kids) + chunk(0x103, node, struct.pack("<II", 0xFFFFFFFF, s(tag)))
    ns = struct.pack("<II", s("android"), s(NS))
    xml = chunk(0x100, node, ns) + element(*tree) + chunk(0x101, node, ns)
    return chunk(3, b"", string_pool(strings) + resmap + xml)

def resources():
    config = struct.pack("<I", 64) + b"\0" * 60
    spec = chunk(0x202, struct.pack("<BBHI", 1, 0, 0, 1), u32(0))
    entry = struct.pack("<HHI", 8, 0, 0) + struct.pack("<HBBI", 8, 0, STR, 0)
    hs = 20 + len(config)
    rtype = chunk(0x201, struct.pack("<BBHII", 1, 0, 0, 1, hs + 4) + config, u32(0) + entry)
    types, keys = string_pool(["drawable"]), string_pool(["icon"])
    name = PKG.encode("utf-16-le").ljust(256, b"\0")
    head = u32(0x7F) + name + struct.pack("<IIIII", 288, 1, 288 + len(types), 1, 0)
    package = chunk(0x200, head, types + keys + spec + rtype)
    return chunk(2, u32(1), string_pool(["res/icon.png"]) + package)

def dex():
    import dexer
    return dexer.build()

# ---------------------------------------------------------------- packaging and signing
def run(*cmd, **kw): return subprocess.run(cmd, check=True, capture_output=True, **kw).stdout

def aligned_zip(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, blob, stored in entries:
            info = zipfile.ZipInfo(name, (2026, 12, 11, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED
            if stored:
                info.extra = b"\0" * (-(buf.tell() + 30 + len(name)) % 4)
            z.writestr(info, blob)
    return buf.getvalue()

def lp(b): return u32(len(b)) + b

def v2_sign(apk, key_pem, cert_der, pub_der, work):
    eocd = apk.rfind(b"PK\x05\x06")
    cd = struct.unpack_from("<I", apk, eocd + 16)[0]
    parts = [apk[:cd], apk[cd:eocd], apk[eocd:]]
    digests = [hashlib.sha256(b"\xa5" + u32(len(p[i:i + 1 << 20])) + p[i:i + 1 << 20]).digest()
               for p in parts for i in range(0, len(p), 1 << 20)]
    top = hashlib.sha256(b"\x5a" + u32(len(digests)) + b"".join(digests)).digest()
    alg = u32(0x0103)
    signed = lp(lp(alg + lp(top))) + lp(lp(cert_der)) + lp(b"")
    (work / "signed").write_bytes(signed)
    sig = run("openssl", "dgst", "-sha256", "-sign", str(key_pem), str(work / "signed"))
    (work / "sig").write_bytes(sig); (work / "pub.der").write_bytes(pub_der)
    run("openssl", "dgst", "-sha256", "-keyform", "DER", "-verify", str(work / "pub.der"), "-signature", str(work / "sig"), str(work / "signed"))
    signer = lp(signed) + lp(lp(alg + lp(sig))) + lp(pub_der)
    value = lp(lp(signer))
    pair = struct.pack("<QI", 4 + len(value), 0x7109871A) + value
    size = len(pair) + 8 + 16
    block = struct.pack("<Q", size) + pair + struct.pack("<Q", size) + b"APK Sig Block 42"
    end = bytearray(parts[2]); struct.pack_into("<I", end, 16, cd + len(block))
    return parts[0] + block + parts[1] + bytes(end)

def build():
    sys.path.insert(0, str(ROOT / "tools"))
    keys = ROOT / "signing"; keys.mkdir(exist_ok=True)
    store, pw_file = keys / "upload.jks", keys / "password.txt"
    if not store.exists():
        if os.environ.get("CI"):  # never mint a throwaway key in CI: the Play upload key must be the real one
            sys.exit("signing/upload.jks is missing: add the KEYSTORE_BASE64 and KEYSTORE_PASSWORD secrets")
        pw_file.write_text(secrets.token_urlsafe(18))
        run("keytool", "-genkeypair", "-keystore", str(store), "-storetype", "PKCS12", "-alias", "upload",
            "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000", "-dname", "CN=The Gaming Crib",
            "-storepass:file", str(pw_file), "-keypass:file", str(pw_file))
    icon = (ROOT / "android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png").read_bytes()
    entries = [("AndroidManifest.xml", manifest(), False), ("classes.dex", dex(), False),
               ("resources.arsc", resources(), True), ("res/icon.png", icon, True)]
    with tempfile.TemporaryDirectory() as t:
        work = Path(t)
        (work / "a.apk").write_bytes(aligned_zip(entries))
        run("jarsigner", "-keystore", str(store), "-storepass:file", str(pw_file), "-sigalg", "SHA256withRSA",
            "-digestalg", "SHA-256", str(work / "a.apk"), "upload")
        z = zipfile.ZipFile(work / "a.apk")
        stored = {n for n, _, s in entries if s}
        apk = aligned_zip([(n, z.read(n), n in stored) for n in z.namelist()])
        key, cert, pub = work / "key.pem", work / "cert.der", work / "pub.pem"
        run("openssl", "pkcs12", "-in", str(store), "-passin", f"file:{pw_file}", "-nocerts", "-nodes", "-out", str(key))
        pem = run("openssl", "pkcs12", "-in", str(store), "-passin", f"file:{pw_file}", "-nokeys")
        cert.write_bytes(run("openssl", "x509", "-outform", "DER", input=pem))
        pub_der = run("openssl", "pkey", "-in", str(key), "-pubout", "-outform", "DER")
        out = ROOT / "dist/The-Gaming-Crib-Hosting.apk"
        out.write_bytes(v2_sign(apk, key, cert.read_bytes(), pub_der, work))
    return out

if __name__ == "__main__":
    print(build())
