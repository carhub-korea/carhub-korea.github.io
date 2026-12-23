"""تحديث data_all.js (كل عربيات CarHub Korea، من 7 لحد 15 صورة لكل عربية).

الاستخدام:  python3 scripts/update_all.py [--dry] <ملف_مصدر.json> ...
كل ملف مصدر:
  {"src": "Encar"|"Kcar"|"Kia Certified"|"Hyundai Certified"|"Autobell Global",
   "complete": true/false,   # true = اللستة كاملة، فأي عربية من المصدر ده مش فيها تتشال
   "sold": ["e123", ...],    # عربيات اتأكدنا إنها اتباعت (مهم لـ Encar لأن لستته مش كاملة)
   "cars": [{"id","b":"k"/"h","ko","fuel":"가솔린"/"가솔린+전기","year","km",
             "usd" أو "krw","phone","url","photos":[روابط كاملة، 7 أو أكتر، وبيتاخد منها لحد 15]}]}
"""
import json, os, re, sys, io, datetime, collections, concurrent.futures, urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
DATA = REPO + "data_all.js"
KB = REPO + "img/kb/"
TARGET = 2100
MAXP = 15  # أقصى عدد صور لكل عربية
KRW = 1470
SRCS = ["Encar", "Kcar", "Kia Certified", "Hyundai Certified", "Autobell Global"]
PRE = {"E": "https://ci.encar.com/carpicture", "K": "https://cpo-cdn.kia.com/public/product/merchandising/",
       "H": "https://certified-static.hyundai.com/contents/goods/shootConts/tobepic/02/",
       "A": "https://cdn.autobellglobal.com/images/"}
AR = {"쏘렌토": "سورينتو", "스포티지": "سبورتاج", "투싼": "توسان"}
EN = {"쏘렌토": "Sorento", "스포티지": "Sportage", "투싼": "Tucson"}

dry = "--dry" in sys.argv
files = [a for a in sys.argv[1:] if a != "--dry"]
s = open(DATA).read()
d = json.loads(s[s.index("=") + 1:s.rindex(";")])
rows = d["cars"]
before = len(rows)
byid = {r[0]: r for r in rows}


def phone(p):
    p = re.sub(r"\D", "", p or "")
    if p.startswith("010"): return "82" + p[1:]
    if p.startswith("080"): return "tel:" + p
    if p.startswith("8210"): return p
    return ""


def kcnum(urls):
    for u in urls:
        m = re.search(r"img\.kcar\.com/.*?(6\d{7})", u)
        if m: return m.group(1)
    return None


def token(u):
    if u.startswith(PRE["E"]): return "E" + u[len(PRE["E"]):].split("?")[0]
    for k in "KHA":
        if u.startswith(PRE[k]): return k + u[len(PRE[k]):]
    return None


def dl(job):
    u, p = job
    if os.path.exists(p): return True
    try:
        from PIL import Image
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read())).convert("RGB")
        if im.width < 500: return False
        if im.width > 1200: im = im.resize((1200, round(im.height * 1200 / im.width)), Image.LANCZOS)
        im.save(p, "WEBP", quality=72, method=4)
        return True
    except Exception:
        return False


def ok_url(u):
    try:
        req = urllib.request.Request(u, method="GET", headers={"User-Agent": "Mozilla/5.0", "Range": "bytes=0-1023"})
        return urllib.request.urlopen(req, timeout=20).status in (200, 206)
    except Exception:
        return False


removed = collections.Counter()
priced = 0
cands = {s: [] for s in SRCS}
for f in files:
    src = json.load(open(f))
    S = src["src"]
    ids = {c["id"] for c in src.get("cars", [])}
    gone = set(src.get("sold", []))
    if src.get("complete") and len(ids) == 0:
        print("skip empty complete list", S); continue
    for r in list(rows):
        if r[1] != S: continue
        if r[0] in gone or (src.get("complete") and r[0] not in ids):
            rows.remove(r); byid.pop(r[0], None); removed[S] += 1
    for c in src.get("cars", []):
        usd = c.get("usd") or (round(c["krw"] / KRW / 10) * 10 if c.get("krw") else 0)
        if not usd: continue
        c["usd"] = usd
        r = byid.get(c["id"])
        if r:
            if r[10] != usd and abs(usd - r[10]) <= 0.25 * r[10]:
                r[10] = usd; priced += 1
            continue
        if c.get("fuel") not in ("가솔린", "가솔린+전기") or int(c.get("year", 0)) < 2024: continue
        base = next((k for k in AR if k in c.get("ko", "")), None)
        if not base or len(c.get("photos", [])) < 7: continue
        c["base"] = base
        cands[S].append(c)

# كل عربيات Kcar بتتعرض كمان على Autobell Global (رقمها بيبدأ بـ KV) — تتعرض مرة واحدة باسم Kcar
kc_nums = {r[0][3:] for r in rows if r[1] == "Kcar"} | {c["id"][3:] for c in cands["Kcar"]}
cands["Autobell Global"] = [c for c in cands["Autobell Global"] if kcnum(c["photos"]) not in kc_nums]
keys = {(r[3].split()[0], r[8], r[9]) for r in rows}
names = {r[6]: (r[4], r[5]) for r in rows}

added = collections.Counter()
need = TARGET - len(rows)
order = []
it = {S: iter(cands[S]) for S in SRCS}
while need > 0 and any(it.values()):
    for S in SRCS:
        if not it.get(S): continue
        c = next(it[S], None)
        if c is None: it[S] = None; continue
        k = (c["base"], int(c["year"]), int(c["km"]))
        if k in keys or c["id"] in byid: continue
        keys.add(k); order.append((S, c)); need -= 1
        if need <= 0: break

jobs, built = [], []
for S, c in order:
    hyb = c["fuel"] == "가솔린+전기"
    if any("img.kcar.com" in u for u in c["photos"][:MAXP]):
        ph = [f"Lkb/{c['id']}_{n}.webp" for n in range(len(c["photos"][:MAXP]))]
        jobs += [(u, f"{KB}{c['id']}_{n}.webp") for n, u in enumerate(c["photos"][:MAXP])]
    else:
        ph = [token(u) or "U" + u for u in c["photos"][:MAXP]]
    ar, en = names.get(c["ko"], (None, None))
    if not ar:
        bar, ben = ("كيا", "Kia") if c["b"] == "k" else ("هيونداي", "Hyundai")
        trim = re.sub(r"^(기아|현대)\s*", "", c["ko"])
        trim = re.sub(r"[가-힣]+", "", trim).strip()
        ar = f"{bar} {AR[c['base']]} {'هايبرد' if hyb else 'بنزين'} {trim}".strip()
        en = f"{ben} {EN[c['base']]} {'Hybrid' if hyb else 'Gasoline'} {trim}".strip()
    built.append([c["id"], S, c["b"], c["base"] + (" 하이브리드" if hyb else ""), ar, en, c["ko"], c["fuel"],
                  int(c["year"]), int(c["km"]), c["usd"], phone(c.get("phone")), c["url"], ph, c["photos"][:MAXP]])

if not dry and jobs:
    os.makedirs(KB, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(12) as ex: list(ex.map(dl, jobs))
for r in built:
    full = r.pop()
    if r[13][0].startswith("L"):
        good = all(os.path.exists(REPO + "img/" + x[1:]) for x in r[13]) if not dry else True
    else:
        with concurrent.futures.ThreadPoolExecutor(7) as ex: good = all(ex.map(ok_url, full))
    if good:
        rows.append(r); added[r[1]] += 1

used = {x[4:] for r in rows for x in r[13] if x.startswith("Lkb/")}
old = [f for f in os.listdir(KB) if f not in used] if os.path.isdir(KB) else []
ids = [r[0] for r in rows]
assert len(ids) == len(set(ids)), "duplicate ids"
assert all(7 <= len(r[13]) <= MAXP for r in rows), "car with fewer than 7 or more than 15 photos"
if not dry:
    for f in old: os.remove(KB + f)
    d["updated"] = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
    d["cars"] = rows
    open(DATA, "w").write("// كل عربيات CarHub Korea (من 7 لحد 15 صورة لكل عربية)\nwindow.CARHUB_ALL=" +
                          json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n")
print(json.dumps({"before": before, "after": len(rows), "removed": removed, "added": added, "price_updates": priced,
                  "photos_deleted": len(old), "per_source": collections.Counter(r[1] for r in rows), "dry": dry},
                 ensure_ascii=False))
