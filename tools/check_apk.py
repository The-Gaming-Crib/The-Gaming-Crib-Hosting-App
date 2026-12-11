"""Reads a built APK back from its bytes: dumps the manifest and type-checks every DEX method."""
import hashlib, struct, sys, tempfile, zipfile, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import dexer

def u(fmt, d, o): return struct.unpack_from("<" + fmt, d, o)
def uleb(d, o):
    r = s = 0
    while True:
        b = d[o]; o += 1; r |= (b & 127) << s; s += 7
        if b < 128: return r, o

def pool(d, o):
    n, _, flags, start = u("IIII", d, o + 8)
    out = []
    for i in range(n):
        p = o + start + u("I", d, o + 28 + 4 * i)[0]
        _, p = uleb(d, p); ln, p = uleb(d, p); out.append(d[p:p + ln].decode())
    return out

def axml(d):
    o, strings, out = 8, [], []
    while o < len(d):
        t, hs, size = u("HHI", d, o)
        if t == 1: strings = pool(d, o)
        if t == 0x102:
            name, count = u("I", d, o + 20)[0], u("H", d, o + 28)[0]
            attrs = []
            for i in range(count):
                _, an, raw, _, _, typ, val = u("IIIHBBI", d, o + 36 + 20 * i)
                attrs.append(f"{strings[an]}={strings[raw] if typ == 3 else hex(val)}")
            out.append(strings[name] + " " + " ".join(attrs))
        o += size
    return out

def dex_check(d):
    assert d[:8] == b"dex\n035\0" and u("I", d, 8)[0] == zlib.adler32(d[12:]) and d[12:32] == hashlib.sha1(d[32:]).digest()
    sec = [u("II", d, 0x38 + 8 * i) for i in range(6)]
    S = []
    for i in range(sec[0][0]):
        _, p = uleb(d, u("I", d, sec[0][1] + 4 * i)[0]); S.append(d[p:d.index(0, p)].decode())
    T = [S[u("I", d, sec[1][1] + 4 * i)[0]] for i in range(sec[1][0])]
    tl = lambda o: [T[u("H", d, o + 4 + 2 * i)[0]] for i in range(u("I", d, o)[0])] if o else []
    P = []
    for i in range(sec[2][0]):
        _, r, o = u("III", d, sec[2][1] + 12 * i); P.append((T[r], tl(o)))
    Fd = [(T[c], S[n], T[t]) for c, t, n in (u("HHI", d, sec[3][1] + 8 * i) for i in range(sec[3][0]))]
    Md = [(T[c], S[n], P[p]) for c, p, n in (u("HHI", d, sec[4][1] + 8 * i) for i in range(sec[4][0]))]

    supers = {"Ljava/lang/String;": ["Ljava/lang/CharSequence;"], "Ljavax/crypto/SecretKey;": ["Ljava/security/Key;"],
              "Ljavax/crypto/spec/GCMParameterSpec;": ["Ljava/security/spec/AlgorithmParameterSpec;"]}
    with tempfile.TemporaryDirectory() as t:
        stubs, _ = dexer.compile_java(Path(t))
        for f in stubs.rglob("*.class"):
            c = dexer.parse_class(f.read_bytes()); supers[c["name"]] = [c["super"], *c["ifaces"]]
    methods = []
    for i in range(sec[5][0]):
        c, _, sup, ifs, _, _, cd, _ = u("8I", d, sec[5][1] + 32 * i)
        supers[T[c]] = [T[sup], *tl(ifs)]
        counts, o = [], cd
        for _ in range(4): v, o = uleb(d, o); counts.append(v)
        for _ in range(counts[0] + counts[1]):
            _, o = uleb(d, o); _, o = uleb(d, o)
        for n in counts[2:]:
            idx = 0
            for _ in range(n):
                diff, o = uleb(d, o); idx += diff; acc, o = uleb(d, o); code, o = uleb(d, o)
                methods.append((T[c], Md[idx], code, acc))

    SMALL = ("I", "Z", "F", "B", "C", "S")
    def is_a(have, want):
        if have == "zero": return want[0] in "L[" or want in SMALL
        if have == "int": return want in SMALL
        if want == "Ljava/lang/Object;": return have[0] in "L["
        return have == want or any(is_a(s, want) for s in supers.get(have, []) if s)
    def merge(a, b):
        if a == b: return a
        for x, y in ((a, b), (b, a)):
            if x == "zero" and (y == "int" or y[0] in "L[" or y in SMALL): return y
            if x == "int" and y in SMALL: return y
        if a[0] == "L" and b[0] == "L": return "Ljava/lang/Object;"
        return "?"
    s16 = lambda v: v - 0x10000 if v & 0x8000 else v

    for cls, (_, name, (ret, params)), code, acc in methods:
        regs, ins, outs, ntries, _, n = u("HHHHII", d, code)
        w = list(u(f"{n}H", d, code + 16))
        start = ["?"] * (regs - ins) + ([] if acc & 8 else [cls])
        for p in params: start += [p] + (["hi"] if p in "JD" else [])
        assert len(start) == regs, (cls, name)
        tries, o = [], code + 16 + 2 * n + (2 if n % 2 else 0)
        if ntries:
            hl = o + 8 * ntries
            for i in range(ntries):
                a, count, off = u("IHH", d, o + 8 * i)
                size, q = uleb(d, hl + off); assert size == 1
                ti, q = uleb(d, q); addr, q = uleb(d, q)
                tries.append((a, a + count, T[ti], addr))
        caught = {addr: t for _, _, t, addr in tries}
        states, todo = {0: start}, [0]
        def flow(target, r):
            assert 0 <= target < n, (cls, name, "jump out of method")
            new = r if target not in states else [merge(a, b) for a, b in zip(states[target], r)]
            if states.get(target) != new: states[target] = list(new); todo.append(target)
        while todo:
            pc = todo.pop(); r = list(states[pc]); x = w[pc]; op, a = x & 255, x >> 8
            lo, hi = a & 15, a >> 4
            for first, end, _, addr in tries:
                if first <= pc < end: flow(addr, r)
            def need(reg, t):
                assert reg < regs and is_a(r[reg], t), f"{cls}{name} @{pc}: v{reg} is {r[reg]}, needs {t}"
            def put(reg, t):
                r[reg] = t
                if t in ("J", "D"): r[reg + 1] = "hi"
            ln, jumps, falls = 1, [], True
            if op in (0x02, 0x08): assert r[w[pc + 1]] not in ("?", "hi"); put(a, r[w[pc + 1]]); ln = 2
            elif op == 0x05: need(w[pc + 1], "J"); put(a, "J"); ln = 2
            elif op == 0x0d: put(a, caught[pc])
            elif op == 0x0e: assert ret == "V"; falls = False
            elif op in (0x0f, 0x10, 0x11): need(a, ret); falls = False
            elif op == 0x12: put(lo, "zero" if hi == 0 else "int")
            elif op == 0x13: put(a, "zero" if w[pc + 1] == 0 else "int"); ln = 2
            elif op == 0x14: put(a, "int"); ln = 3
            elif op == 0x17: put(a, "J"); ln = 3
            elif op == 0x1a: put(a, "Ljava/lang/String;"); ln = 2
            elif op == 0x1f: need(a, "Ljava/lang/Object;"); put(a, T[w[pc + 1]]); ln = 2
            elif op == 0x21: assert r[hi][0] == "["; put(lo, "I"); ln = 1
            elif op == 0x22: put(a, T[w[pc + 1]]); ln = 2
            elif op == 0x23: need(hi, "I"); put(lo, T[w[pc + 1]]); ln = 2
            elif op == 0x29: jumps = [pc + s16(w[pc + 1])]; falls = False; ln = 2
            elif 0x32 <= op <= 0x37:
                if op >= 0x34: need(lo, "I"); need(hi, "I")
                else: assert "?" not in (r[lo], r[hi])
                jumps = [pc + s16(w[pc + 1])]; ln = 2
            elif 0x38 <= op <= 0x3d: assert r[a] not in ("?", "hi"); jumps = [pc + s16(w[pc + 1])]; ln = 2
            elif 0x44 <= op <= 0x51:
                arr, idx = w[pc + 1] & 255, w[pc + 1] >> 8; need(idx, "I"); assert r[arr][0] == "[", (cls, name)
                elem = r[arr][1:]
                if op <= 0x4a: put(a, elem)
                else: need(a, elem)
                ln = 2
            elif 0x52 <= op <= 0x5f:
                c, _, t = Fd[w[pc + 1]]; need(hi, c); ln = 2
                if op <= 0x58: put(lo, t)
                else: need(lo, t)
            elif 0x60 <= op <= 0x6d:
                _, _, t = Fd[w[pc + 1]]; ln = 2
                if op <= 0x66: put(a, t)
                else: need(a, t)
            elif 0x74 <= op <= 0x78:
                c, mn, (rt, ps) = Md[w[pc + 1]]; reg = w[pc + 2]; ln = 3
                want = ([] if op == 0x77 else [c]) + [q for p in ps for q in ([p, None] if p in "JD" else [p])]
                assert a == len(want) <= outs, (cls, name, mn)
                for j, t in enumerate(want):
                    if t: need(reg + j, t)
                if rt != "V" and w[pc + 3] & 255 in (0x0a, 0x0b, 0x0c): put(w[pc + 3] >> 8, rt); ln = 4
            elif 0x90 <= op <= 0x96: need(w[pc + 1] & 255, "I"); need(w[pc + 1] >> 8, "I"); put(a, "I"); ln = 2
            elif op == 0xd8: need(w[pc + 1] & 255, "I"); put(a, "I"); ln = 2
            else: raise AssertionError(f"unknown opcode {op:#x} in {cls}{name}")
            if falls: flow(pc + ln, r)
            for t in jumps: flow(t, r)
    print(f"type check passed: {len(methods)} methods in {sec[5][0]} classes")

z = zipfile.ZipFile(sys.argv[1])
print("\n".join(axml(z.read("AndroidManifest.xml"))))
dex_check(z.read("classes.dex"))
data = open(sys.argv[1], "rb").read()
for i in z.infolist():
    if i.compress_type == 0:
        a, b = u("HH", data, i.header_offset + 26)
        print("stored", i.filename, "aligned" if (i.header_offset + 30 + a + b) % 4 == 0 else "MISALIGNED")
