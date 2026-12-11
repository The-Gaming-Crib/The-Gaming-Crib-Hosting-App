"""Compiles the app's Java with javac and converts the class files to classes.dex (no Android SDK needed)."""
import hashlib, struct, subprocess, sys, tempfile, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
u16 = lambda v: struct.pack("<H", v)
u32 = lambda v: struct.pack("<I", v & 0xFFFFFFFF)
words = lambda t: 2 if t in ("J", "D") else 1

def uleb(v):
    out = bytearray()
    while True:
        b = v & 0x7F; v >>= 7
        out.append(b | (0x80 if v else 0))
        if not v: return bytes(out)

def sleb(v):
    assert 0 <= v < 64
    return bytes([v])

def desc(name): return name if name.startswith("[") else f"L{name};"

def signature(d):
    i, params = 1, []
    def one(i):
        j = i
        while d[j] == "[": j += 1
        j = d.index(";", j) + 1 if d[j] == "L" else j + 1
        return d[i:j], j
    while d[i] != ")":
        t, i = one(i); params.append(t)
    return one(i + 1)[0], tuple(params)

# ------------------------------------------------------------ class files
def parse_class(data):
    p = [8]
    def read(fmt):
        v = struct.unpack_from(">" + fmt, data, p[0]); p[0] += struct.calcsize(">" + fmt)
        return v if len(v) > 1 else v[0]
    pool, i, n = {}, 1, read("H")
    while i < n:
        tag = read("B")
        if tag == 1:
            ln = read("H"); pool[i] = data[p[0]:p[0] + ln].decode("utf-8", "replace"); p[0] += ln
        elif tag in (3, 4): pool[i] = ("int" if tag == 3 else "float", read("I"))
        elif tag in (5, 6): pool[i] = ("long", read("q")); i += 1
        elif tag in (7, 8, 16, 19, 20): pool[i] = (tag, read("H"))
        elif tag in (9, 10, 11, 12, 17, 18): pool[i] = (tag, *read("HH"))
        elif tag == 15: read("BH")
        i += 1
    cname = lambda i: desc(pool[pool[i][1]])
    def ref(i):
        _, c, nt = pool[i]; _, nm, ty = pool[nt]
        return cname(c), pool[nm], pool[ty]
    def attributes():
        out = {}
        for _ in range(read("H")):
            name, ln = read("HI"); out[pool[name]] = data[p[0]:p[0] + ln]; p[0] += ln
        return out
    flags, this, sup = read("HHH")
    info = {"name": cname(this), "super": cname(sup) if sup else None, "flags": flags,
            "ifaces": [cname(read("H")) for _ in range(read("H"))], "pool": pool, "ref": ref, "cname": cname}
    info["fields"] = []
    for _ in range(read("H")):
        f, nm, ty = read("HHH"); attributes(); info["fields"].append((f, pool[nm], pool[ty]))
    info["methods"] = []
    for _ in range(read("H")):
        f, nm, ty = read("HHH"); info["methods"].append((f, pool[nm], pool[ty], attributes()))
    return info

# ------------------------------------------------------------ bytecode to dex code
def convert(cls, flags, name, mdesc, code):
    pool, ref = cls["pool"], cls["ref"]
    max_stack, max_locals, length = struct.unpack_from(">HHI", code)
    b = code[8:8 + length]
    o = 8 + length
    handlers = [struct.unpack_from(">HHHH", code, o + 2 + 8 * i) for i in range(struct.unpack_from(">H", code, o)[0])]
    ret, params = signature(mdesc)
    own = ([] if flags & 8 else [cls["name"]]) + list(params)
    ins = sum(words(t) for t in own)
    base = max_locals
    reg = lambda depth: base + depth
    total = max_locals + max_stack + ins
    outs = [0]

    def small(*regs): assert all(r < 16 for r in regs), (cls["name"], name, "needs more than 16 registers")
    def move(cat, dst, src): return [{"I": 0x02, "J": 0x05, "L": 0x08}[cat] | dst << 8, src]
    def const(dst, v):
        if -8 <= v <= 7 and dst < 16: return [0x12 | dst << 8 | (v & 15) << 12]
        if -32768 <= v <= 32767: return [0x13 | dst << 8, v & 0xFFFF]
        return [0x14 | dst << 8, v & 0xFFFF, v >> 16 & 0xFFFF]
    kind = lambda t: {"J": 1, "D": 1, "L": 2, "[": 2, "Z": 3, "B": 4, "C": 5, "S": 6}.get(t[0], 0)
    cat = lambda t: "J" if t in ("J", "D") else "L" if t[0] in "L[" else "I"
    push = lambda s, t: s + (["J", "_"] if t in ("J", "D") else [cat(t)])

    def step(pc, s):
        op = b[pc]; s = list(s); d = len(s)
        u1 = lambda: b[pc + 1]
        u2 = lambda: struct.unpack_from(">H", b, pc + 1)[0]
        jump = lambda: pc + struct.unpack_from(">h", b, pc + 1)[0]
        nxt = lambda n: [pc + n]
        if op == 0x00: return [], s, nxt(1)
        if op == 0x01: return const(reg(d), 0), s + ["L"], nxt(1)
        if 0x02 <= op <= 0x08: return const(reg(d), op - 3), s + ["I"], nxt(1)
        if 0x0b <= op <= 0x0d: return const(reg(d), struct.unpack("<i", struct.pack("<f", op - 0x0b))[0]), s + ["I"], nxt(1)
        if op in (0x10, 0x11):
            v = struct.unpack_from(">b" if op == 0x10 else ">h", b, pc + 1)[0]
            return const(reg(d), v), s + ["I"], nxt(2 if op == 0x10 else 3)
        if op in (0x12, 0x13):
            c = pool[u1() if op == 0x12 else u2()]; n = 2 if op == 0x12 else 3
            if c[0] == 8: return [0x1a | reg(d) << 8, ("s", pool[c[1]])], s + ["L"], nxt(n)
            v = c[1] - (1 << 32) if c[1] >= 1 << 31 else c[1]
            return const(reg(d), v), s + ["I"], nxt(n)
        if op == 0x14:
            v = pool[u2()][1]; assert -(1 << 31) <= v < 1 << 31
            return [0x17 | reg(d) << 8, v & 0xFFFF, v >> 16 & 0xFFFF], s + ["J", "_"], nxt(3)
        for first, indexed, t in ((0x1a, 0x15, "I"), (0x1e, 0x16, "J"), (0x2a, 0x19, "L")):
            if op == indexed or first <= op < first + 4:
                n = u1() if op == indexed else op - first
                return move(t, reg(d), n), push(s, "J" if t == "J" else "I" if t == "I" else "L;"), nxt(2 if op == indexed else 1)
        for first, indexed, t in ((0x3b, 0x36, "I"), (0x3f, 0x37, "J"), (0x4b, 0x3a, "L")):
            if op == indexed or first <= op < first + 4:
                n = u1() if op == indexed else op - first
                w = 2 if t == "J" else 1
                return move(t, n, reg(d - w)), s[:-w], nxt(2 if op == indexed else 1)
        if op in (0x2e, 0x32, 0x33):
            k, t = {0x2e: (0, "I"), 0x32: (2, "L"), 0x33: (3, "I")}[op]
            return [0x44 + k | reg(d - 2) << 8, reg(d - 2) | reg(d - 1) << 8], s[:-2] + [t], nxt(1)
        if op in (0x4f, 0x53, 0x54):
            k = {0x4f: 0, 0x53: 2, 0x54: 3}[op]
            return [0x4b + k | reg(d - 1) << 8, reg(d - 3) | reg(d - 2) << 8], s[:-3], nxt(1)
        if op == 0x57: return [], s[:-1], nxt(1)
        if op == 0x58: return [], s[:-2], nxt(1)
        if op == 0x59: return move(s[-1], reg(d), reg(d - 1)), s + [s[-1]], nxt(1)
        maths = {0x60: 0x90, 0x64: 0x91, 0x68: 0x92, 0x6c: 0x93, 0x7e: 0x95, 0x80: 0x96}
        if op in maths: return [maths[op] | reg(d - 2) << 8, reg(d - 2) | reg(d - 1) << 8], s[:-1], nxt(1)
        if op == 0x84: return [0xd8 | b[pc + 1] << 8, b[pc + 1] | b[pc + 2] << 8], s, nxt(3)
        if 0x99 <= op <= 0x9e or op in (0xc6, 0xc7):
            dop = {0xc6: 0x38, 0xc7: 0x39}.get(op, 0x38 + op - 0x99)
            return [dop | reg(d - 1) << 8, ("b", jump())], s[:-1], [pc + 3, jump()]
        if 0x9f <= op <= 0xa6:
            dop = 0x32 + (op - 0x9f if op <= 0xa4 else op - 0xa5)
            small(reg(d - 2), reg(d - 1))
            return [dop | reg(d - 2) << 8 | reg(d - 1) << 12, ("b", jump())], s[:-2], [pc + 3, jump()]
        if op == 0xa7: return [0x29, ("b", jump())], s, [jump()]
        if op == 0xb1: return [0x0e], s, []
        if op in (0xac, 0xad, 0xb0):
            w = 2 if op == 0xad else 1
            return [{0xac: 0x0f, 0xad: 0x10, 0xb0: 0x11}[op] | reg(d - w) << 8], s[:-w], []
        if 0xb2 <= op <= 0xb5:
            c, n, t = ref(u2()); f = ("f", c, n, t); k = kind(t); w = words(t)
            if op == 0xb2: return [0x60 + k | reg(d) << 8, f], push(s, t), nxt(3)
            if op == 0xb3: return [0x67 + k | reg(d - w) << 8, f], s[:-w], nxt(3)
            if op == 0xb4:
                small(reg(d - 1))
                return [0x52 + k | reg(d - 1) << 8 | reg(d - 1) << 12, f], push(s[:-1], t), nxt(3)
            small(reg(d - w), reg(d - w - 1))
            return [0x59 + k | reg(d - w) << 8 | reg(d - w - 1) << 12, f], s[:-w - 1], nxt(3)
        if 0xb6 <= op <= 0xb9:
            c, n, t = ref(u2()); rt, ps = signature(t)
            count = sum(words(x) for x in ps) + (op != 0xb8)
            opcode = {0xb6: 0x74, 0xb8: 0x77, 0xb9: 0x78}.get(op) or (0x76 if n == "<init>" else 0x75)
            outs[0] = max(outs[0], count)
            units = [opcode | count << 8, ("m", c, n, (rt, ps)), reg(d - count)]
            s = s[:d - count]
            if rt != "V":
                units.append({"I": 0x0a, "J": 0x0b, "L": 0x0c}[cat(rt)] | reg(len(s)) << 8)
                s = push(s, rt)
            return units, s, nxt(5 if op == 0xb9 else 3)
        if op == 0xbb: return [0x22 | reg(d) << 8, ("t", cls["cname"](u2()))], s + ["L"], nxt(3)
        if op in (0xbc, 0xbd):
            t = {4: "[Z", 10: "[I"}[u1()] if op == 0xbc else "[" + cls["cname"](u2())
            small(reg(d - 1))
            return [0x23 | reg(d - 1) << 8 | reg(d - 1) << 12, ("t", t)], s[:-1] + ["L"], nxt(2 if op == 0xbc else 3)
        if op == 0xbe:
            small(reg(d - 1))
            return [0x21 | reg(d - 1) << 8 | reg(d - 1) << 12], s[:-1] + ["I"], nxt(1)
        if op == 0xc0: return [0x1f | reg(d - 1) << 8, ("t", cls["cname"](u2()))], s, nxt(3)
        sys.exit(f"unsupported bytecode {op:#x} in {cls['name']}{name}")

    states, todo = {0: []}, [0]
    for start, end, handler, _ in handlers:
        states[handler] = ["L"]; todo.append(handler)
    while todo:
        pc = todo.pop()
        _, after, succ = step(pc, states[pc])
        for t in succ:
            if t not in states: states[t] = after; todo.append(t)
            else: assert len(states[t]) == len(after), "stack mismatch"
    prologue, r, k = [], total - ins, 0
    for t in own:
        prologue += move(cat(t), k, r + k); k += words(t)
    out, address, fixups = list(prologue), {}, []
    for pc in sorted(states):
        address[pc] = len(out)
        if any(h[2] == pc for h in handlers): out.append(0x0d | reg(0) << 8)
        here = len(out)
        units = step(pc, states[pc])[0]
        for j, x in enumerate(units):
            if isinstance(x, tuple) and x[0] == "b":
                fixups.append((here + j, here, x[1]))
        out += units
    for at, here, target in fixups:
        offset = address[target] - here
        assert offset and -32768 <= offset <= 32767
        out[at] = offset & 0xFFFF
    tries = []
    for start, end, handler, ctype in handlers:
        a = address[start]; z = address[min(p for p in address if p >= end)]
        assert ctype, "finally blocks are not supported"
        tries.append((a, z - a, cls["cname"](ctype), address[handler]))
    tries.sort()
    assert all(x[0] + x[1] <= y[0] for x, y in zip(tries, tries[1:])), "overlapping try blocks"
    return total, ins, outs[0], out, tries

# ------------------------------------------------------------ dex file
def write_dex(classes):
    strings, types, protos, fields, methods = set(), set(), set(), set(), set()
    def use_type(t): types.add(t); strings.add(t)
    def shorty(p): return "".join("L" if t[0] in "L[" else t for t in (p[0], *p[1]))
    def use(x):
        if x[0] == "s": strings.add(x[1])
        elif x[0] == "t": use_type(x[1])
        elif x[0] == "f":
            use_type(x[1]); strings.add(x[2]); use_type(x[3]); fields.add(x)
        elif x[0] == "m":
            use_type(x[1]); strings.add(x[2]); sig = x[3]; strings.add(shorty(sig))
            use_type(sig[0])
            for t in sig[1]: use_type(t)
            protos.add(sig); methods.add(x)
    for c in classes:
        for t in (c["name"], c["super"], *c["ifaces"]): use_type(t)
        for ref, _ in c["static"] + c["instance"]: use(ref)
        for ref, _, code in c["direct"] + c["virtual"]:
            use(ref)
            for x in code[3]:
                if isinstance(x, tuple): use(x)
            for t in code[4]: use_type(t[2])
    strings = sorted(strings, key=lambda s: s.encode("utf-16-be")); si = {v: i for i, v in enumerate(strings)}
    types = sorted(types, key=si.get); ti = {v: i for i, v in enumerate(types)}
    protos = sorted(protos, key=lambda p: (ti[p[0]], [ti[x] for x in p[1]])); pi = {v: i for i, v in enumerate(protos)}
    fields = sorted(fields, key=lambda f: (ti[f[1]], si[f[2]], ti[f[3]])); fi = {v: i for i, v in enumerate(fields)}
    methods = sorted(methods, key=lambda m: (ti[m[1]], si[m[2]], pi[m[3]])); mi = {v: i for i, v in enumerate(methods)}
    index = {"s": si, "t": ti, "f": fi, "m": mi}
    resolve = lambda x: x if isinstance(x, int) else index[x[0]][x[1] if x[0] in "st" else x]

    n_ids = [len(strings), len(types), len(protos), len(fields), len(methods), len(classes)]
    offs, pos = [], 0x70
    for n, w in zip(n_ids, [4, 4, 12, 8, 8, 32]):
        offs.append(pos); pos += n * w
    data_off, data, sections = pos, bytearray(), {}
    def add(kind_, blob, align=1):
        while (data_off + len(data)) % align: data.append(0)
        at = data_off + len(data)
        first, count = sections.get(kind_, (at, 0))
        sections[kind_] = (first, count + 1)
        data.extend(blob)
        return at
    lists = {}
    for t in [p[1] for p in protos] + [tuple(c["ifaces"]) for c in classes]:
        if t and t not in lists:
            lists[t] = add(0x1001, u32(len(t)) + b"".join(u16(ti[x]) for x in t), 4)
    code_at = {}
    for c in classes:
        for ref, _, (regs, ins, outs, units, tries) in c["direct"] + c["virtual"]:
            blob = struct.pack("<HHHHII", regs, ins, outs, len(tries), 0, len(units))
            blob += b"".join(u16(resolve(x)) for x in units)
            if tries:
                if len(units) % 2: blob += u16(0)
                handler_list, items = uleb(len(tries)), b""
                for start, count, ctype, address in tries:
                    items += struct.pack("<IHH", start, count, len(handler_list))
                    handler_list += sleb(1) + uleb(ti[ctype]) + uleb(address)
                blob += items + handler_list
            code_at[ref] = add(0x2001, blob, 4)
    str_at = [add(0x2002, uleb(len(s.encode("utf-16-le")) // 2) + s.encode() + b"\0") for s in strings]
    class_data = []
    for c in classes:
        groups = [sorted(c[k], key=lambda x: fi[x[0]]) for k in ("static", "instance")]
        meths = [sorted(c[k], key=lambda x: mi[x[0]]) for k in ("direct", "virtual")]
        blob = b"".join(uleb(len(g)) for g in groups + meths)
        for g in groups:
            prev = 0
            for ref, access in g:
                blob += uleb(fi[ref] - prev) + uleb(access); prev = fi[ref]
        for g in meths:
            prev = 0
            for ref, access, _ in g:
                blob += uleb(mi[ref] - prev) + uleb(access) + uleb(code_at[ref]); prev = mi[ref]
        class_data.append(add(0x2000, blob))
    while (data_off + len(data)) % 4: data.append(0)
    map_off = data_off + len(data)
    entries = [(0, 1, 0)] + [(k + 1, n, o) for k, (n, o) in enumerate(zip(n_ids, offs))]
    entries += [(k, count, first) for k, (first, count) in sections.items()] + [(0x1000, 1, map_off)]
    entries.sort(key=lambda e: e[2])
    data += u32(len(entries)) + b"".join(struct.pack("<HHII", k, 0, n, o) for k, n, o in entries)
    ids = b"".join(u32(o) for o in str_at) + b"".join(u32(si[t]) for t in types)
    for p in protos: ids += u32(si[shorty(p)]) + u32(ti[p[0]]) + u32(lists.get(p[1], 0))
    ids += b"".join(u16(ti[f[1]]) + u16(ti[f[3]]) + u32(si[f[2]]) for f in fields)
    ids += b"".join(u16(ti[m[1]]) + u16(pi[m[3]]) + u32(si[m[2]]) for m in methods)
    for c, cd in zip(classes, class_data):
        ids += struct.pack("<8I", ti[c["name"]], c["flags"], ti[c["super"]], lists.get(tuple(c["ifaces"]), 0), 0xFFFFFFFF, 0, cd, 0)
    head = u32(data_off + len(data)) + u32(0x70) + u32(0x12345678) + u32(0) + u32(0) + u32(map_off)
    for n, o in zip(n_ids, offs): head += u32(n) + u32(o)
    head += u32(len(data)) + u32(data_off)
    body = head + ids + bytes(data)
    body = hashlib.sha1(body).digest() + body
    return b"dex\n035\0" + u32(zlib.adler32(body)) + body

def compile_java(work):
    """Returns (stub class folder, app class folder)."""
    for d in ("src", "stubs", "app"): (work / d).mkdir()
    subprocess.run([sys.executable, str(ROOT / "tools/stubs.py"), str(work / "src")], check=True)
    javac = ["javac", "-source", "8", "-target", "8", "-encoding", "utf-8"]
    def run(args):
        r = subprocess.run(javac + args, capture_output=True, text=True)
        if r.returncode: sys.exit(r.stderr)
    run(["-d", str(work / "stubs"), *map(str, (work / "src").rglob("*.java"))])
    run(["-cp", str(work / "stubs"), "-d", str(work / "app"), *map(str, (ROOT / "android/app/src/main/java").rglob("*.java"))])
    return work / "stubs", work / "app"

def build():
    with tempfile.TemporaryDirectory() as t:
        _, app = compile_java(Path(t))
        classes = []
        for f in sorted(app.rglob("*.class")):
            c = parse_class(f.read_bytes())
            out = {"name": c["name"], "super": c["super"], "ifaces": c["ifaces"], "flags": c["flags"] & 0x411,
                   "static": [], "instance": [], "direct": [], "virtual": []}
            for flags, name, ty in c["fields"]:
                out["static" if flags & 8 else "instance"].append((("f", c["name"], name, ty), flags & 0x1f))
            for flags, name, ty, attrs in c["methods"]:
                code = convert(c, flags, name, ty, attrs["Code"])
                access = flags & 0x1f
                if name in ("<init>", "<clinit>"): access |= 0x10000
                direct = flags & 0x0a or name.startswith("<")
                out["direct" if direct else "virtual"].append((("m", c["name"], name, signature(ty)), access, code))
            classes.append(out)
        names = {c["name"] for c in classes}
        assert not any(c["super"] in names for c in classes), "class order would matter"
        return write_dex(classes)
