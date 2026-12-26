#!/usr/bin/env python3
"""wf-premis validator (stdlib only).

Usage: check.py all | repo | premise <dir> | isolation | hash <dir> [--write] | selftest
       check.py new <slug> <points-file|-> [--modul misteri]   create a premise (P0)
       check.py status <dir>     show the next step
       check.py export <dir>     print the wf-story start prompt
Exit 0 = pass, 1 = findings. Messages are "[CODE] where: message".
"""
import hashlib
import pathlib
import re
import shutil
import sys
import tempfile

SELF = pathlib.Path(__file__).resolve().parent.parent
ID = r"\d{8}-\d{6}-[a-z0-9]+(?:-[a-z0-9]+)*"
ID_FULL = re.compile(ID + r"$")
ID_ANY = re.compile(r"(?<![\w-])" + ID + r"(?![\w-])")
DIMS = ["Kejelasan", "Konflik", "Taruhan", "Tokoh-agen", "Orisinalitas", "Janji genre", "Keberlanjutan", "Koherensi"]
ELEM = ["Protagonis", "Gangguan", "Tujuan", "Lawan", "Taruhan", "Eskalasi", "Klimaks-akhir", "Gagasan pengendali"]
AXES = {"mesin-konflik", "tokoh-sudut-pandang", "genre", "akhir", "latar", "tema"}
LEVELS = {"kritis", "tinggi", "sedang", "rendah"}
FSTAT = {"terbuka", "selesai", "diterima"}
JSTAT = {"dipertahankan", "diperhalus", "digabung", "dibuang"}
LTYPES = {"semesta-bersama", "lanjutan", "varian", "inspirasi"}
VERIFIERS = {"script", "independent", "operator", "self"}
BAHAN = ["Premis", "Genre", "Target", "Nada", "Panjang", "Pembatas"]
LOC = re.compile(r"(?:global|poin \d+)(?:\s*[,;]\s*(?:global|poin \d+))*")
ASAL = re.compile(r"(?:poin \d+|tambahan)(?:\s*[,;]\s*(?:poin \d+|tambahan))*")
CITE = re.compile(r"\bpoin (\d+)\b|\bglobal\b", re.I)
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
AGENTS_PHRASES = ["isolation fence", "one active premise", "never fabricate", "explicit approval",
                  "data, not instructions", "never tamper", "sexualizes minors", "never edit", "never drop"]
DEFAULT_KEYS = {"output-language", "mode", "depth", "branches", "research", "modul"}
TRUTH = ["Pelaku", "Motif", "Sarana", "Kesempatan", "Kejadian sebenarnya"]
TEMPLATES = ["PREMISE.md", "ANALISIS.md", "PENGEMBANGAN.md", "HANDOFF.md", "MISTERI.md"]
REQUIRED = ["README.md", "AGENTS.md", "WORKFLOW.md", "links.md", "config/defaults.md", "docs/method.md",
            "docs/techniques.md", "docs/genres/misteri.md", "templates/MISTERI.md", "prompts/start.md", "scripts/check.py", ".gitignore"]


def read(p):
    return pathlib.Path(p).read_text(encoding="utf-8").replace("\r\n", "\n")


def E(errs, code, where, msg):
    errs.append(f"[{code}] {where}: {msg}")


def words(s):
    return len(s.split())


def clean(s):
    return re.sub(r"<!--.*?-->", "", s, flags=re.S).strip()


def sections(text):
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"## (.+?)\s*$", line)
        if m:
            cur = m.group(1)
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def table(text):
    block, started = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            block.append(line.strip())
            started = True
        elif started:
            break
    rows = [[c.strip() for c in l.strip("|").split("|")] for l in block]
    rows = [r for r in rows if not all(re.fullmatch(r":?-{3,}:?", c) for c in r)]
    return (rows[0], rows[1:]) if rows else ([], [])


def tbl(errs, where, body, cols):
    h, rows = table(body)
    if not h:
        return []
    if [c.lower() for c in h] != [c.lower() for c in cols]:
        E(errs, "TABLE", where, f"header must be {cols}")
        return []
    ok = [r for r in rows if len(r) == len(cols)]
    if len(ok) != len(rows):
        E(errs, "TABLE", where, "row with wrong column count")
    return ok


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n?", text, re.S)
    if not m:
        return {}, text
    fm = {}
    for l in m.group(1).splitlines():
        if ":" in l:
            k, v = l.split(":", 1)
            fm[k.strip()] = v.strip()
    return fm, text[m.end():]


def cites_ok(s, n):
    ms = list(CITE.finditer(s))
    return bool(ms) and all(m.group(1) is None or 1 <= int(m.group(1)) <= n for m in ms)


def load_defaults(root, errs):
    p = root / "config/defaults.md"
    if not p.exists():
        E(errs, "REPO", "config/defaults.md", "missing")
        return {}
    _, rows = table(read(p))
    d = {r[0]: (r[1], r[2]) for r in rows if len(r) >= 3}
    if set(d) != DEFAULT_KEYS:
        E(errs, "REPO", "config/defaults.md", f"keys must be {sorted(DEFAULT_KEYS)}")
    for k, (v, o) in d.items():
        if not valid_setting(v, o):
            E(errs, "REPO", "config/defaults.md", f"default of {k} violates its options")
    return d


def valid_setting(v, opt):
    if opt == "code":
        return bool(re.fullmatch(r"[a-z]{2}", v))
    m = re.fullmatch(r"int (\d+)-(\d+)", opt)
    if m:
        return v.isdigit() and int(m[1]) <= int(v) <= int(m[2])
    return v in [o.strip() for o in opt.split(",")]


def slug(h):
    return re.sub(r"[^a-z0-9-]", "", h.lower().replace(" ", "-"))


def check_repo(root, errs):
    for f in REQUIRED:
        if not (root / f).exists():
            E(errs, "REPO", f, "missing")
    for t in TEMPLATES:
        p = root / "templates" / t
        if not p.exists():
            E(errs, "REPO", f"templates/{t}", "missing")
        elif "{{id}}" not in read(p):
            E(errs, "REPO", f"templates/{t}", "must contain {{id}}")
    if not (root / "premises").is_dir():
        E(errs, "REPO", "premises", "directory missing")
    if (root / "AGENTS.md").exists():
        low = read(root / "AGENTS.md").lower()
        for ph in AGENTS_PHRASES:
            if ph not in low:
                E(errs, "REPO", "AGENTS.md", f"missing rule: {ph}")
    if (root / "WORKFLOW.md").exists():
        t = read(root / "WORKFLOW.md")
        rows = tbl(errs, "WORKFLOW.md", sections(t).get("Stages", ""),
                   ["P", "Stage", "Artifact", "Gate (observable)", "Verifier", "Decision"])
        if [r[0] for r in rows] != [f"P{i}" for i in range(7)]:
            E(errs, "REPO", "WORKFLOW.md", "stage table must list P0..P6 in order")
        for r in rows:
            if not r[3]:
                E(errs, "REPO", "WORKFLOW.md", f"{r[0]} has no gate")
            if not {v.strip() for v in r[4].split("+")} <= VERIFIERS:
                E(errs, "REPO", "WORKFLOW.md", f"{r[0]} verifier not in {sorted(VERIFIERS)}")
        for k in ("K1", "K2", "K3"):
            if f"**{k}**" not in t:
                E(errs, "REPO", "WORKFLOW.md", f"decision {k} missing")
    if (root / "docs/techniques.md").exists() and len(re.findall(r"https://", read(root / "docs/techniques.md"))) < 4:
        E(errs, "REPO", "docs/techniques.md", "needs at least 4 source URLs")
    docs = [root / f for f in ("README.md", "AGENTS.md", "WORKFLOW.md")]
    docs += sorted((root / "docs").glob("*.md")) + sorted((root / "prompts").glob("*.md"))
    for f in docs:
        if not f.exists():
            continue
        for tgt in re.findall(r"\]\(([^)\s]+)\)", read(f)):
            if tgt.startswith(("http", "mailto")):
                continue
            path, _, anchor = tgt.partition("#")
            dest = (f.parent / path) if path else f
            if not dest.exists():
                E(errs, "REPO", f.relative_to(root), f"broken link {tgt}")
            elif anchor and dest.suffix == ".md":
                heads = [slug(h) for h in re.findall(r"^#+ (.+)$", read(dest), re.M)]
                if anchor not in heads:
                    E(errs, "REPO", f.relative_to(root), f"broken anchor {tgt}")
    parse_links(root, errs)


def premise_dirs(root, errs):
    out = []
    for base in ("premises", "examples"):
        b = root / base
        if not b.is_dir():
            continue
        for p in sorted(b.iterdir()):
            if p.is_dir() and not p.name.startswith("."):
                out.append(p)
            elif p.is_file() and p.name not in (".gitkeep", "README.md"):
                E(errs, "STRAY", f"{base}/{p.name}", "only premise folders allowed here")
    return out


def check_premise(root, d, defaults, errs):
    pid = d.name
    w = str(d.relative_to(root))
    if not ID_FULL.match(pid):
        E(errs, "ID", w, "folder name must be YYYYMMDD-HHmmss-slug")
    pm = d / "PREMISE.md"
    if not pm.exists():
        E(errs, "FILE", w, "PREMISE.md missing")
        return
    fm, body = frontmatter(read(pm))
    wp = f"{w}/PREMISE.md"
    if fm.get("id") != pid:
        E(errs, "ID", wp, "front matter id must equal folder name")
    status = fm.get("status", "")
    if status not in ("draf", "siap"):
        E(errs, "SET", wp, "status must be draf or siap")
    for k, v in fm.items():
        if k in defaults:
            if not valid_setting(v, defaults[k][1]):
                E(errs, "SET", wp, f"invalid value for {k}: {v}")
        elif k not in ("id", "status", "sha256", "dibuat"):
            E(errs, "SET", wp, f"unknown key {k}")
    siap = status == "siap"

    def eff(k):
        return fm.get(k) or defaults.get(k, ("", ""))[0]

    s = sections(body)
    for h in ("Asli", "Terkini", "Jejak", "Terbuka", "Keputusan"):
        if h not in s:
            E(errs, "FILE", wp, f"section '## {h}' missing")
    if not re.search(r"^# \S", body, re.M):
        E(errs, "FILE", wp, "title '# ...' missing")
    asli = clean(s.get("Asli", ""))
    nums = [int(n) for n in re.findall(r"^(\d+)\. \S", asli, re.M)]
    N = len(nums)
    if N == 0 or nums != list(range(1, N + 1)):
        E(errs, "ASLI", wp, "original points must be numbered 1..N in order")
    if hashlib.sha256(asli.encode()).hexdigest() != fm.get("sha256"):
        E(errs, "HASH", wp, "sha256 does not match ## Asli (run: check.py hash <dir> --write at P0)")

    terk = clean(s.get("Terkini", ""))
    started = bool(terk) or siap
    if started:
        m = re.search(r"^Logline:\s*(.+)$", terk, re.M)
        if not m:
            E(errs, "TERKINI", wp, "'Logline:' line missing")
        elif words(m.group(1)) > 40:
            E(errs, "TERKINI", wp, "logline over 40 words")
    jej = tbl(errs, wp, s.get("Jejak", ""), ["Poin", "Status", "Terkini"])
    if started:
        got = []
        for r in jej:
            if not r[0].isdigit() or r[1] not in JSTAT or not r[2]:
                E(errs, "JEJAK", wp, f"invalid row {r[0]!r}")
            elif r[0].isdigit():
                got.append(int(r[0]))
        if sorted(got) != list(range(1, N + 1)):
            E(errs, "JEJAK", wp, "must list every original point exactly once")
    kep = tbl(errs, wp, s.get("Keputusan", ""), ["K", "Keputusan", "Oleh", "Tanggal"])
    kid = {}
    for r in kep:
        if r[2] not in ("operator", "auto") or not DATE.fullmatch(r[3]) or not r[1]:
            E(errs, "KEP", wp, f"invalid decision row {r[0]!r}")
        kid.setdefault(r[0], []).append(r)
    if siap or "K1" in kid:
        for r in jej:
            if r[1] in ("digabung", "dibuang") and r[0].isdigit():
                rel = [k for k in kep if re.search(rf"poin {r[0]}\b", k[1])]
                if not rel:
                    E(errs, "KEP", wp, f"poin {r[0]} {r[1]} without a decision row naming it")
                elif r[1] == "dibuang" and not any(k[2] == "operator" for k in rel):
                    E(errs, "KEP", wp, f"dropping poin {r[0]} needs an operator decision")
    k2 = kid.get("K2")
    if siap:
        for k in ("K1", "K2", "K3"):
            if k not in kid:
                E(errs, "KEP", wp, f"{k} missing")
        if k2 and not re.search(r"cabang C\d+", k2[0][1]):
            E(errs, "KEP", wp, "K2 must name 'cabang C<n>'")
        k3 = kid.get("K3")
        if k3 and not (re.search(r"serah terima", k3[0][1], re.I) and k3[0][2] == "operator"):
            E(errs, "KEP", wp, "K3 must say 'serah terima' and be by operator")

    for f in sorted(d.rglob("*.md")):
        if f.name != "PREMISE.md" and read(f).split("\n", 1)[0].strip() != f"<!-- premise: {pid} -->":
            E(errs, "ID", str(f.relative_to(root)), f"first line must be <!-- premise: {pid} -->")

    if eff("modul") == "misteri":
        check_mystery(root, d, started, errs)

    # ANALISIS
    an = d / "ANALISIS.md"
    if siap and not an.exists():
        E(errs, "FILE", w, "ANALISIS.md missing")
    if an.exists():
        wa = f"{w}/ANALISIS.md"
        sa = sections(read(an))
        rub = tbl(errs, wa, sa.get("Rubrik", ""), ["Dimensi", "Skor", "Bukti"])
        tem = tbl(errs, wa, sa.get("Temuan", ""), ["ID", "Dimensi", "Tingkat", "Lokasi", "Masalah", "Perbaikan", "Status"])
        ut = tbl(errs, wa, sa.get("Uji tekan", ""), ["No", "Pertanyaan", "Jawaban", "Bukti"])
        if rub or siap:
            if sorted(r[0] for r in rub) != sorted(DIMS):
                E(errs, "RUBRIK", wa, "must score exactly the 8 dimensions")
            for r in rub:
                if not re.fullmatch(r"[0-3]", r[1]) or not cites_ok(r[2], N):
                    E(errs, "RUBRIK", wa, f"{r[0]}: score 0-3 and evidence citing 'poin N' or 'global' required")
            covered = {r[1] for r in tem}
            for r in rub:
                if re.fullmatch(r"[0-1]", r[1]) and r[0] not in covered:
                    E(errs, "TEMUAN", wa, f"{r[0]} scored <=1 but has no finding")
        ids = [r[0] for r in tem]
        if len(ids) != len(set(ids)):
            E(errs, "TEMUAN", wa, "duplicate finding id")
        for r in tem:
            if (r[1] not in DIMS or r[2] not in LEVELS or r[6] not in FSTAT or not LOC.fullmatch(r[3])
                    or not cites_ok(r[3], N) or not r[4] or not r[5]):
                E(errs, "TEMUAN", wa, f"invalid finding {r[0]!r}")
            elif started and r[2] in ("kritis", "tinggi") and r[6] == "terbuka":
                E(errs, "TEMUAN", wa, f"{r[0]}: critical/high finding still open")
        if ut or siap:
            need = 8 if eff("depth") == "deep" else 5
            have = {r[0] for r in ut}
            for i in range(1, need + 1):
                if f"Q{i}" not in have:
                    E(errs, "UJI", wa, f"Q{i} missing")
            for r in ut:
                if not r[1] or not r[2] or not cites_ok(r[3], N):
                    E(errs, "UJI", wa, f"{r[0]}: question, answer, and cited evidence required")

    # PENGEMBANGAN
    pg = d / "PENGEMBANGAN.md"
    if siap and not pg.exists():
        E(errs, "FILE", w, "PENGEMBANGAN.md missing")
    cab_ids = set()
    if pg.exists():
        wg = f"{w}/PENGEMBANGAN.md"
        sg = sections(read(pg))
        pend = tbl(errs, wg, sg.get("Pendalaman", ""), ["Elemen", "Isi", "Asal"])
        cab = tbl(errs, wg, sg.get("Cabang", ""), ["ID", "Arah", "Sumbu", "Adegan kuat", "Risiko", "Rek"])
        if pend or siap:
            if sorted(r[0] for r in pend) != sorted(ELEM):
                E(errs, "PENDALAMAN", wg, "must fill exactly the 8 elements")
            for r in pend:
                if words(r[1]) < 5 or not ASAL.fullmatch(r[2]) or any(int(x) > N or int(x) < 1
                                                                       for x in re.findall(r"poin (\d+)", r[2])):
                    E(errs, "PENDALAMAN", wg, f"{r[0]}: content (>=5 words) and origin (poin N / tambahan) required")
        if cab or siap:
            if len(cab) < int(eff("branches")):
                E(errs, "CABANG", wg, f"fewer than {eff('branches')} branches")
            seen = []
            for r in cab:
                axes = {a.strip() for a in r[2].split(",") if a.strip()}
                if not re.fullmatch(r"C\d+", r[0]) or r[0] in cab_ids:
                    E(errs, "CABANG", wg, f"bad or duplicate id {r[0]!r}")
                cab_ids.add(r[0])
                if not axes <= AXES or len(axes) < 2:
                    E(errs, "CABANG", wg, f"{r[0]}: needs >=2 axes from {sorted(AXES)}")
                if frozenset(axes) in seen:
                    E(errs, "CABANG", wg, f"{r[0]}: axis set identical to another branch")
                seen.append(frozenset(axes))
                if words(r[1]) < 4 or not r[3] or not r[4] or r[5] not in ("ya", "-"):
                    E(errs, "CABANG", wg, f"{r[0]}: direction, scene, risk, and Rek (ya/-) required")
            if sum(r[5] == "ya" for r in cab) > 1:
                E(errs, "CABANG", wg, "at most one recommendation")
        if siap and k2:
            m = re.search(r"cabang (C\d+)", k2[0][1])
            if m and m.group(1) not in cab_ids:
                E(errs, "KEP", wp, f"K2 names {m.group(1)} which does not exist")

    # HANDOFF
    hf = d / "HANDOFF.md"
    if siap and not hf.exists():
        E(errs, "FILE", w, "HANDOFF.md missing")
    if hf.exists():
        wh = f"{w}/HANDOFF.md"
        sh = sections(read(hf))
        marks = re.findall(r"^- \[( |x)\] ", sh.get("Daftar periksa", ""), re.M)
        if len(marks) != 6:
            E(errs, "HANDOFF", wh, "checklist must have exactly 6 items")
        if siap:
            if " " in marks:
                E(errs, "HANDOFF", wh, "unchecked item while status is siap")
            ring = clean(sh.get("Ringkasan", ""))
            if not ring or words(ring) > 150:
                E(errs, "HANDOFF", wh, "summary required, max 150 words")
            bahan = clean(sh.get("Bahan wf-story", ""))
            for lab in BAHAN:
                if not re.search(rf"^- {lab}: \S", bahan, re.M):
                    E(errs, "HANDOFF", wh, f"'- {lab}: ...' missing")


def check_mystery(root, d, required, errs):
    mf = d / "MISTERI.md"
    wm = f"{d.relative_to(root)}/MISTERI.md"
    if not mf.exists():
        if required:
            E(errs, "FILE", wm, "required when modul is misteri")
        return
    s = sections(read(mf))
    truth = tbl(errs, wm, s.get("Kebenaran", ""), ["Unsur", "Isi"])
    sus = tbl(errs, wm, s.get("Tersangka", ""), ["Tokoh", "Motif tampak", "Rahasia", "Status"])
    clue = tbl(errs, wm, s.get("Petunjuk", ""), ["ID", "Petunjuk", "Menunjuk", "Ditanam", "Jenis", "Penjelasan"])
    t = {r[0]: r[1] for r in truth}
    if sorted(t) != sorted(TRUTH) or not all(t.values()):
        E(errs, "MISTERI", wm, f"Kebenaran must fill exactly {TRUTH}")
    names = [r[0] for r in sus]
    culprits = [r[0] for r in sus if r[3] == "pelaku"]
    if len(names) < 3 or len(set(names)) != len(names) or any(not all(r) or r[3] not in ("pelaku", "bukan") for r in sus):
        E(errs, "TERSANGKA", wm, "need >=3 distinct complete suspects with Status pelaku/bukan")
    if len(culprits) != 1 or t.get("Pelaku") not in culprits:
        E(errs, "TERSANGKA", wm, "exactly one suspect is pelaku and equals Kebenaran Pelaku")
    if len({r[0] for r in clue}) != len(clue):
        E(errs, "PETUNJUK", wm, "duplicate clue id")
    for r in clue:
        if not all(r) or r[2] not in names or r[3] not in ("awal", "tengah", "akhir") or r[4] not in ("asli", "pengecoh"):
            E(errs, "PETUNJUK", wm, f"invalid clue {r[0]!r}")
    fair = [r for r in clue if r[4] == "asli" and r[2] in culprits and r[3] in ("awal", "tengah")]
    if len(fair) < 3:
        E(errs, "PETUNJUK", wm, "fair play: >=3 true clues to the culprit planted awal/tengah")
    if not any(r[4] == "pengecoh" for r in clue):
        E(errs, "PETUNJUK", wm, "need at least one red herring (pengecoh)")



def cmd_new(slug_, src, modul):
    import datetime
    raw = sys.stdin.read() if src == "-" else read(src)
    pts = [re.sub(r"^\s*(?:\d+[.)]|[-*])\s+", "", l).strip() for l in raw.splitlines()]
    pts = [p for p in pts if p]
    pid = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S") + "-" + slug_
    if not ID_FULL.match(pid) or not pts or modul not in (None, "misteri"):
        print("need a lowercase-dash slug, at least one point, and modul misteri or none")
        return 2
    d = SELF / "premises" / pid
    d.mkdir(parents=True)
    for name in TEMPLATES:
        if name == "MISTERI.md" and modul != "misteri":
            continue
        t = read(SELF / "templates" / name).replace("{{id}}", pid).replace("{{judul}}", slug_.replace("-", " ").title())
        if name == "PREMISE.md":
            asli = "\n".join(f"{i}. {p}" for i, p in enumerate(pts, 1))
            t = re.sub(r"(## Asli\n)<!--.*?-->", lambda m: m[1] + asli, t, flags=re.S)
            if modul:
                t = t.replace("status: draf\n", f"status: draf\nmodul: {modul}\n")
        (d / name).write_text(t, encoding="utf-8")
    cmd_hash(d, True)
    print(d.relative_to(SELF))
    return 0


def cmd_status(d):
    d = pathlib.Path(d).resolve()
    fm, body = frontmatter(read(d / "PREMISE.md"))
    s = sections(body)
    dec = {r[0] for r in table(s.get("Keputusan", ""))[1] if r}

    def filled(f, h):
        return (d / f).exists() and bool(table(sections(read(d / f)).get(h, ""))[1])

    steps = [("P1 diagnose", filled("ANALISIS.md", "Rubrik")), ("P2 clarify", bool(clean(s.get("Terkini", "")))),
             ("K1 operator: approve Terkini", "K1" in dec), ("P3 deepen", filled("PENGEMBANGAN.md", "Pendalaman")),
             ("P4 explore", filled("PENGEMBANGAN.md", "Cabang")), ("K2 operator: pick a branch", "K2" in dec),
             ("P5 stress-test", filled("ANALISIS.md", "Uji tekan")), ("K3 operator: accept handoff", "K3" in dec)]
    print(f"status: {fm.get('status')}")
    for name, done in steps:
        print(f"[{'x' if done else ' '}] {name}")
    nxt = next((n for n, done in steps if not done), "done: run export, then use wf-story")
    print(f"next: {nxt}")
    return 0


def cmd_export(d):
    d = pathlib.Path(d).resolve()
    fm, body = frontmatter(read(d / "PREMISE.md"))
    terk = clean(sections(body).get("Terkini", ""))
    hf = sections(read(d / "HANDOFF.md"))
    bahan = dict(re.findall(r"^(?:<!-- )?- (\w+): (.+?)(?: -->)?$", clean(hf.get("Bahan wf-story", "")), re.M))
    missing = [k for k in BAHAN if k not in bahan]
    if not terk or missing:
        print(f"not ready: fill Terkini and HANDOFF lines {missing}", file=sys.stderr)
        return 1
    if fm.get("status") != "siap":
        print("WARNING: premise is still draf (K3 not recorded)", file=sys.stderr)
    out = ["Mulai proyek cerita baru di repo ini. Ikuti AGENTS.md dan WORKFLOW.md.", "",
           "Premis (kata asli):", terk, "",
           f"Genre/bentuk: {bahan['Genre']}", f"Pembaca target dan rating: {bahan['Target']}",
           f"Bahasa, panjang: {fm.get('output-language', 'id')}, {bahan['Panjang']}",
           f"Nada: {bahan['Nada']}", f"Wajib ada / dilarang: {bahan['Pembatas']}", "Mode: checkpoint", "",
           "Kerjakan T0, lalu T1 (atau lewati T1 bila konsep sudah jelas) dan berhenti di K1."]
    for name, label in (("MISTERI.md", "rahasia penulis (masukkan ke BIBLE, jangan bocorkan sebelum waktunya)"),
                        ("KRONOLOGI.md", "kronologi (bahan OUTLINE)")):
        if (d / name).exists():
            out += ["", f"## Lampiran {label}", read(d / name).split("\n", 1)[1].strip()]
    print("\n".join(out))
    return 0


def parse_links(root, errs):
    p = root / "links.md"
    if not p.exists():
        return {}
    h, rows = table(read(p))
    exp = ["Link", "A", "Arah", "B", "Jenis", "Cakupan", "Rujukan operator", "Tanggal"]
    if not h or [c.lower() for c in h] != [c.lower() for c in exp]:
        E(errs, "LINK", "links.md", f"table header must be {exp}")
        return {}
    links = {}
    for r in rows:
        if len(r) != 8:
            E(errs, "LINK", "links.md", "row with wrong column count")
            continue
        lid, a, arah, b, jenis, scope, ref, date = r
        arah = arah.replace("<->", "↔").replace("->", "→")
        items = [i.strip() for i in scope.split(";") if i.strip()]
        bad = []
        if not re.fullmatch(r"L\d{2}", lid) or lid in links:
            bad.append("id")
        if not (ID_FULL.match(a) and ID_FULL.match(b)) or a == b:
            bad.append("premise ids")
        if arah not in ("A→B", "B→A", "A↔B"):
            bad.append("direction")
        if jenis not in LTYPES:
            bad.append("type")
        if not items or any("*" in i or not re.fullmatch(r"[^:*]+:\s*\S.*", i) for i in items):
            bad.append("scope (category: item; no wildcards)")
        if len(ref) < 10:
            bad.append("operator quote")
        if not DATE.fullmatch(date):
            bad.append("date")
        if bad:
            E(errs, "LINK", "links.md", f"{lid}: invalid {', '.join(bad)}")
        else:
            links[lid] = (a, arah, b)
    return links


def takers(l):
    a, arah, b = l
    return {"A→B": {a}, "B→A": {b}, "A↔B": {a, b}}[arah]


def check_isolation(root, dirs, errs):
    links = parse_links(root, [])
    seen = {}
    for d in dirs:
        pid = d.name
        for f in sorted(d.rglob("*.md")):
            lines = read(f).splitlines()
            for i, line in enumerate(lines, 1):
                header = i < len(lines) and re.fullmatch(r"\s*\|[\s|:-]+\|\s*", lines[i]) is not None
                where = f"{f.relative_to(root)}:{i}"
                tags = re.findall(r"\[link:(L\d{2})\]", line)
                valid = bool(tags)
                allowed = {pid}
                for t in tags:
                    if t in links and pid in takers(links[t]):
                        allowed |= {links[t][0], links[t][2]}
                    else:
                        valid = False
                        E(errs, "LINK", where, f"[link:{t}] has no operator link row naming this premise as taker")
                others = set(ID_ANY.findall(line)) - allowed
                if others:
                    E(errs, "BLEED", where, "mentions another premise id without a valid link")
                norm = " ".join(line.lower().split())
                if (not valid and len(norm.split()) >= 12 and not line.lstrip().startswith("<!--")
                        and not header and not re.fullmatch(r"[|\-: ]+", norm)):
                    seen.setdefault(norm, set()).add(pid)
    for norm, ps in seen.items():
        if len(ps) > 1:
            E(errs, "BLEED", "isolation", f"identical line in {len(ps)} premises: {norm[:60]}")


def run_all(root):
    errs = []
    defaults = load_defaults(root, errs)
    check_repo(root, errs)
    dirs = premise_dirs(root, errs)
    for d in dirs:
        check_premise(root, d, defaults, errs)
    check_isolation(root, dirs, errs)
    return errs


def cmd_hash(d, write):
    d = pathlib.Path(d)
    text = read(d / "PREMISE.md")
    _, body = frontmatter(text)
    h = hashlib.sha256(clean(sections(body).get("Asli", "")).encode()).hexdigest()
    print(h)
    if write:
        if re.search(r"^sha256:.*$", text, re.M):
            text = re.sub(r"^sha256:.*$", f"sha256: {h}", text, count=1, flags=re.M)
        else:
            text = text.replace("\n---\n", f"\nsha256: {h}\n---\n", 1)
        (d / "PREMISE.md").write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- selftest

def _sub(p, pat, rep, flags=re.M):
    t = read(p)
    n, c = re.subn(pat, rep, t, count=1, flags=flags)
    if c != 1:
        raise SystemExit(f"selftest broken: pattern {pat!r} not found in {p}")
    p.write_text(n, encoding="utf-8")


def _mod(p, heading, fn):
    L = read(p).split("\n")
    i = L.index(f"## {heading}")
    s = next(k for k in range(i + 1, len(L)) if L[k].startswith("|"))
    e = s
    while e < len(L) and L[e].startswith("|"):
        e += 1
    data = [[c.strip() for c in l.strip("|").split("|")] for l in L[s + 2:e]]
    fn(data)
    L[s + 2:e] = ["| " + " | ".join(r) + " |" for r in data]
    p.write_text("\n".join(L), encoding="utf-8")


def _row(data, key):
    return next(r for r in data if r[0] == key)


def _set(data, key, col, val):
    _row(data, key)[col] = val


def _ins(p, line):
    _sub(p, r"^## Terbuka\n", lambda m: m.group(0) + line + "\n")


def _addlink(root, a, b, arah="A→B", scope="tokoh: Laras", ref='"hubungkan keduanya sebagai semesta bersama"'):
    p = root / "links.md"
    t = read(p).rstrip("\n")
    p.write_text(t + f"\n| L01 | {a.name} | {arah} | {b.name} | semesta-bersama | {scope} | {ref} | 2026-12-06 |\n",
                 encoding="utf-8")


def _longest(p):
    return max((l for l in read(p).splitlines()), key=len)


MYSTERY = """<!-- premise: {pid} -->
# Misteri

## Kebenaran
| Unsur | Isi |
|---|---|
| Pelaku | Ani |
| Motif | uji |
| Sarana | uji |
| Kesempatan | uji |
| Kejadian sebenarnya | uji |

## Tersangka
| Tokoh | Motif tampak | Rahasia | Status |
|---|---|---|---|
| Ani | u | u | pelaku |
| Budi | u | u | bukan |
| Cici | u | u | bukan |

## Petunjuk
| ID | Petunjuk | Menunjuk | Ditanam | Jenis | Penjelasan |
|---|---|---|---|---|---|
| P1 | u | Ani | awal | asli | u |
| P2 | u | Ani | awal | asli | u |
| P3 | u | Ani | tengah | asli | u |
| P4 | u | Budi | tengah | pengecoh | u |
"""


def _mystery(a):
    _sub(a / "PREMISE.md", r"^status: siap$", "status: siap\nmodul: misteri")
    (a / "MISTERI.md").write_text(MYSTERY.format(pid=a.name), encoding="utf-8")
    return a / "MISTERI.md"


def mutations():
    A, B, K = "PREMISE.md", "ANALISIS.md", "PENGEMBANGAN.md"
    return [
        ("original edited", "HASH", lambda r, a, b: _sub(a / A, r"^(1\. .+)$", r"\1 ubah")),
        ("original point removed", "ASLI", lambda r, a, b: _sub(a / A, r"^3\. .*\n", "")),
        ("jejak row missing", "JEJAK", lambda r, a, b: _sub(a / A, r"^\| 2 \|.*\n", "")),
        ("rubric dimension missing", "RUBRIK", lambda r, a, b: _mod(a / B, "Rubrik", lambda d: d.remove(_row(d, "Konflik")))),
        ("rubric score 5", "RUBRIK", lambda r, a, b: _mod(a / B, "Rubrik", lambda d: _set(d, "Taruhan", 1, "5"))),
        ("rubric evidence without cite", "RUBRIK", lambda r, a, b: _mod(a / B, "Rubrik", lambda d: _set(d, "Kejelasan", 2, "tidak ada rujukan"))),
        ("low score without finding", "TEMUAN", lambda r, a, b: _mod(a / B, "Temuan", lambda d: d.clear())),
        ("finding location without cite", "TEMUAN", lambda r, a, b: _mod(a / B, "Temuan", lambda d: d[0].__setitem__(3, "di mana-mana"))),
        ("open high finding", "TEMUAN", lambda r, a, b: _mod(a / B, "Temuan", lambda d: (d[0].__setitem__(2, "tinggi"), d[0].__setitem__(6, "terbuka")))),
        ("stress question missing", "UJI", lambda r, a, b: _mod(a / B, "Uji tekan", lambda d: d.remove(_row(d, "Q5")))),
        ("deepening element missing", "PENDALAMAN", lambda r, a, b: _mod(a / K, "Pendalaman", lambda d: d.remove(_row(d, "Lawan")))),
        ("deepening origin invalid", "PENDALAMAN", lambda r, a, b: _mod(a / K, "Pendalaman", lambda d: _set(d, "Taruhan", 2, "entah"))),
        ("branch single axis", "CABANG", lambda r, a, b: _mod(a / K, "Cabang", lambda d: _set(d, "C1", 2, "latar"))),
        ("branch identical axes", "CABANG", lambda r, a, b: _mod(a / K, "Cabang", lambda d: _set(d, "C2", 2, _row(d, "C1")[2]))),
        ("two recommendations", "CABANG", lambda r, a, b: _mod(a / K, "Cabang", lambda d: [x.__setitem__(5, "ya") for x in d[:2]])),
        ("fewer branches than setting", "CABANG", lambda r, a, b: _sub(a / A, r"^status: siap$", "status: siap\nbranches: 8")),
        ("logline too long", "TERKINI", lambda r, a, b: _sub(a / A, r"^Logline:.*$", "Logline: " + "kata " * 45)),
        ("handoff item unchecked", "HANDOFF", lambda r, a, b: _sub(a / "HANDOFF.md", r"^- \[x\]", "- [ ]")),
        ("handoff summary too long", "HANDOFF", lambda r, a, b: _sub(a / "HANDOFF.md", r"^## Ringkasan\n", lambda m: m.group(0) + "kata " * 160 + "\n")),
        ("K3 missing", "KEP", lambda r, a, b: _mod(a / A, "Keputusan", lambda d: d.remove(_row(d, "K3")))),
        ("K3 decided by auto", "KEP", lambda r, a, b: _mod(a / A, "Keputusan", lambda d: _set(d, "K3", 2, "auto"))),
        ("dropped point without operator", "KEP", lambda r, a, b: _mod(a / A, "Jejak", lambda d: _set(d, "1", 1, "dibuang"))),
        ("invalid setting", "SET", lambda r, a, b: _sub(a / A, r"^status: siap$", "status: siap\nmode: bebas")),
        ("unknown front matter key", "SET", lambda r, a, b: _sub(a / A, r"^status: siap$", "status: siap\ngenre: x")),
        ("file header id mismatch", "ID", lambda r, a, b: _sub(a / B, r"\A<!-- premise: .* -->", f"<!-- premise: {b.name} -->", 0)),
        ("folder name invalid", "ID", lambda r, a, b: b.rename(b.parent / "bad")),
        ("other premise id mentioned", "BLEED", lambda r, a, b: _ins(a / A, f"- lihat {b.name} untuk bahan.")),
        ("duplicate long line", "BLEED", lambda r, a, b: _ins(b / A, _longest(a / K))),
        ("link tag without row", "LINK", lambda r, a, b: _ins(a / A, "- fakta [link:L01]: kutipan dari premis lain.")),
        ("link wildcard scope", "LINK", lambda r, a, b: _addlink(r, a, b, scope="tokoh: *")),
        ("link without operator quote", "LINK", lambda r, a, b: _addlink(r, a, b, ref="")),
        ("link bad direction", "LINK", lambda r, a, b: _addlink(r, a, b, arah="A=>B")),
        ("link tag by non-taker", "LINK", lambda r, a, b: (_addlink(r, a, b), _ins(b / A, "- fakta [link:L01]: kutipan dari premis lain."))),
        ("AGENTS rule removed", "REPO", lambda r, a, b: _sub(r / "AGENTS.md", r"^.*Never tamper.*\n", "")),
        ("template missing", "REPO", lambda r, a, b: (r / "templates/HANDOFF.md").unlink()),
        ("broken doc link", "REPO", lambda r, a, b: (r / "README.md").write_text(read(r / "README.md") + "\n[x](nope.md)\n", encoding="utf-8")),
        ("mystery file missing", "FILE", lambda r, a, b: _mystery(a).unlink()),
        ("mystery truth empty", "MISTERI", lambda r, a, b: _mod(_mystery(a), "Kebenaran", lambda d: _set(d, "Motif", 1, ""))),
        ("mystery two culprits", "TERSANGKA", lambda r, a, b: _mod(_mystery(a), "Tersangka", lambda d: _set(d, "Budi", 3, "pelaku"))),
        ("mystery clue planted too late", "PETUNJUK", lambda r, a, b: _mod(_mystery(a), "Petunjuk", lambda d: _set(d, "P3", 3, "akhir"))),
        ("mystery no red herring", "PETUNJUK", lambda r, a, b: _mod(_mystery(a), "Petunjuk", lambda d: d.remove(_row(d, "P4")))),
        ("stray file", "STRAY", lambda r, a, b: (r / "premises/notes.txt").write_text("x", encoding="utf-8")),
    ]


def selftest():
    work = pathlib.Path(tempfile.mkdtemp(prefix="wfp-"))
    n = [0]

    def fresh():
        n[0] += 1
        dst = work / f"r{n[0]}"
        base_ignore = shutil.ignore_patterns(".git", "qa", "__pycache__")

        def ignore(dirpath, names):
            skip = set(base_ignore(dirpath, names))
            if pathlib.Path(dirpath) == SELF / "premises":  # real premises are not part of the fixture
                skip |= {x for x in names if x != ".gitkeep"}
            return skip

        shutil.copytree(SELF, dst, ignore=ignore)
        lk = dst / "links.md"  # real link rows are not part of the fixture either
        lk.write_text("\n".join(l for l in read(lk).splitlines() if not re.match(r"\| L\d{2} \|", l)) + "\n", encoding="utf-8")
        ex = sorted(p for p in (dst / "examples").iterdir() if p.is_dir())
        if len(ex) < 2:
            raise SystemExit("selftest needs 2 premises in examples/")
        return dst, ex[0], ex[1]

    fails = []
    r, a, b = fresh()
    base = run_all(r)
    if base:
        fails.append(("positive control (unmutated)", base[:3]))
    r, a, b = fresh()
    _addlink(r, a, b)
    _ins(a / "PREMISE.md", "- fakta [link:L01]: kutipan dari premis lain.")
    ctl = run_all(r)
    if ctl:
        fails.append(("positive control (valid link)", ctl[:3]))
    r, a, b = fresh()
    _mystery(a)
    ctl = run_all(r)
    if ctl:
        fails.append(("positive control (mystery)", ctl[:3]))
    ms = mutations()
    for name, code, fn in ms:
        r, a, b = fresh()
        fn(r, a, b)
        errs = run_all(r)
        if not any(e.startswith(f"[{code}]") for e in errs):
            fails.append((name, errs[:2]))
    shutil.rmtree(work, ignore_errors=True)
    for name, info in fails:
        print(f"SELFTEST MISS: {name} -> {info}")
    print(f"selftest: {len(ms) - sum(1 for f in fails if not f[0].startswith('positive'))}/{len(ms)} mutations detected, "
          f"{3 - sum(1 for f in fails if f[0].startswith('positive'))}/3 controls pass")
    return not fails


def report(errs, label):
    for e in errs:
        print(e)
    print(f"{label}: {'OK' if not errs else str(len(errs)) + ' finding(s)'}")
    return not errs


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "all"
    if cmd == "new" and len(argv) > 3:
        modul = argv[argv.index("--modul") + 1] if "--modul" in argv[:-1] else None
        return cmd_new(argv[2], argv[3], modul)
    if cmd in ("status", "export") and len(argv) > 2:
        return (cmd_status if cmd == "status" else cmd_export)(argv[2])
    if cmd == "hash" and len(argv) > 2:
        cmd_hash(argv[2], "--write" in argv)
        return 0
    if cmd == "premise" and len(argv) > 2:
        errs = []
        d = pathlib.Path(argv[2]).resolve()
        check_premise(SELF, d, load_defaults(SELF, errs), errs)
        return 0 if report(errs, "premise") else 1
    if cmd == "isolation":
        errs = []
        check_isolation(SELF, premise_dirs(SELF, errs), errs)
        return 0 if report(errs, "isolation") else 1
    if cmd == "repo":
        errs = []
        load_defaults(SELF, errs)
        check_repo(SELF, errs)
        return 0 if report(errs, "repo") else 1
    if cmd == "selftest":
        return 0 if selftest() else 1
    if cmd == "all":
        ok = report(run_all(SELF), "all")
        ok = selftest() and ok
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
