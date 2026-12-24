"""تحديث data_all.js (كل سيارات CarHub Korea، من 7 لـ 15 صورة لكل سيارة + وصف مختصر).

الاستخدام:  python3 scripts/update_all.py [--dry] <ملف_مصدر.json> ...
كل ملف مصدر:
  {"src": "Encar"|"Kcar"|"Kia Certified"|"Hyundai Certified"|"Autobell Global",
   "complete": true/false,   # true = اللستة كاملة، فأي عربية من المصدر ده مش فيها تتشال
   "sold": ["e123", ...],    # عربيات اتأكدنا إنها اتباعت (مهم لـ Encar لأن لستته مش كاملة)
   "cars": [{"id","b":"k"/"h","ko","fuel":"가솔린"/"가솔린+전기","year","km",
             "usd" أو "krw","phone","url","photos":[روابط كاملة، 7 أو أكتر (أول 15 بس)],
             "desc":{"col":لون,"cc":سي سي,"seat":مقاعد,"acc":حوادث أو null,"opt":[أسماء التجهيزات]} (اختياري)}]}
عربية موجودة: لو جالها photos (7+) أو desc، بيتحدّثوا (الصور الجديدة بتتشيك الأول).
صف السيارة: [id,src,b,model,ar,en,ko,fuel,year,km,usd,phone,url,[7..60 صورة],[لون,cc,مقاعد,"تجهيزات",حوادث]]
"""
import json, os, re, sys, io, datetime, collections, concurrent.futures, urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
DATA = REPO + "data_all.js"
KB = REPO + "img/kb/"
TARGET = 3000
MAXP = 60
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


COL = [("gray", r"그레이|회색|쥐색|은회|그라파이트|티타늄|스틸|건메탈|GRAY|GREY|GRAPHITE|TITAN|MATTE|그래비티"),
       ("black", r"검정|검은|블랙|흑|BLACK|EBONY|AURORA"),
       ("white", r"흰|화이트|백색|진주|크림|미색|아이보리|WHITE|PEARL|IVORY|SNOW"),
       ("silver", r"은색|실버|SILVER"),
       ("blue", r"파랑|파란|청색|블루|남색|네이비|하늘|BLUE|NAVY"),
       ("red", r"빨강|빨간|레드|적색|와인|버건디|RED|WINE"),
       ("brown", r"갈색|브라운|샌드|카멜|BROWN|SAND|BRONZE"),
       ("green", r"녹색|그린|카키|올리브|GREEN|KHAKI|OLIVE"),
       ("beige", r"베이지|BEIGE"),
       ("gold", r"금색|골드|GOLD"),
       ("orange", r"주황|오렌지|ORANGE"),
       ("yellow", r"노랑|노란|옐로|YELLOW")]
OPT = [("sun", r"선루프|썬루프|SUNROOF|Sunroof|파노라마|Panoram"),
       ("nav", r"내비|네비|NAVIGATION|Navigation"),
       ("leather", r"가죽\s*시트|가죽시트|LEATHER_SEAT|Leather Seat"),
       ("hseat", r"열선\s*시트|HEATED_SEAT|Heated Seat|Heating Wire \((Front|Rear)"),
       ("vseat", r"통풍|VENTILATED|Ventilated"),
       ("pseat", r"전동\s*시트|POWER_SEAT|Electric Seat|Power Seat"),
       ("skey", r"스마트\s*키|SMART_KEY|Smart Key"),
       ("rcam", r"후방\s*카메라|카메라\s*:\s*후방|REAR_VIEW_CAMERA|Rear Camera|Rear View Camera"),
       ("av360", r"360|어라운드\s*뷰|SURROUND|AROUND_VIEW|Around View"),
       ("psens", r"주차\s*감지|감지\s*센서|주차\s*거리|PARKING_DISTANCE|Detection Sensor|Parking Sensor"),
       ("hud", r"HUD|헤드업|Head-up|Head Up"),
       ("trunk", r"전동\s*트렁크|파워\s*트렁크|스마트\s*트렁크|AUTOMATIC_TRUNK|POWER_TRUNK|Power Trunk|Electric Power Trunk|Smart Trunk|테일게이트"),
       ("acon", r"자동\s*에어컨|오토\s*에어컨|풀오토|AUTOMATIC_AIR|Automatic Air"),
       ("led", r"헤드램프\s*\(?LED|LED\s*헤드|^LED$|LED_HEAD"),
       ("hwheel", r"열선\s*스티어링|열선\s*핸들|HEATED_STEERING|Heated Steering"),
       ("wchg", r"무선\s*충전|WIRELESS_CHARG|Wireless Charg"),
       ("scc", r"스마트\s*크루즈|어댑티브|ADAS|SMART_CRUISE|Smart Cruise|Adaptive Cruise"),
       ("bsd", r"후측방|BLIND|Blind Spot|사각지대"),
       ("hipass", r"하이패스|HIPASS|Hi-pass|Hi-Pass")]


def norm_desc(x):
    if not isinstance(x, dict): return None
    col = str(x.get("col") or "")
    ck = next((k for k, rx in COL if re.search(rx, col, re.I)), "")
    def num(v):
        try: return int(re.sub(r"[^\d]", "", str(v)) or 0)
        except Exception: return 0
    cc, seat = num(x.get("cc")), num(x.get("seat"))
    if not (600 <= cc <= 5000): cc = 0
    if not (2 <= seat <= 12): seat = 0
    ops = [str(o) for o in (x.get("opt") or [])]
    ok = [k for k, rx in OPT if any(re.search(rx, o) for o in ops)]
    acc = -1  # الحوادث مش بتتعرض على الموقع
    if not (ck or cc or seat or ok): return None
    return [ck, cc, seat, " ".join(ok), acc]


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
upd = []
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
            dd = norm_desc(c.get("desc"))
            if dd: upd.append((r, dd, c.get("photos", [])))
            elif len(c.get("photos", [])) > len(r[13]): upd.append((r, None, c.get("photos", [])))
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
                  int(c["year"]), int(c["km"]), c["usd"], phone(c.get("phone")), c["url"], ph, norm_desc(c.get("desc")), c["photos"][:MAXP]])

if not dry and jobs:
    os.makedirs(KB, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(12) as ex: list(ex.map(dl, jobs))
def keep_good(toks, full):
    """بيرجّع الصور اللي شغّالة بنفس الترتيب."""
    if toks and toks[0].startswith("L"):
        return [t for t in toks if dry or os.path.exists(REPO + "img/" + t[1:])]
    with concurrent.futures.ThreadPoolExecutor(16) as ex: oks = list(ex.map(ok_url, full))
    return [t for t, o in zip(toks, oks) if o]


for r in built:
    full = r.pop(); dd = r.pop()
    good = keep_good(r[13], full)
    if len(good) >= 7:
        r[13] = good
        if dd: r.append(dd)
        rows.append(r); added[r[1]] += 1

# تحديث صور ووصف السيارات الموجودة
alive = {r[0] for r in rows}
pjobs, pupd = [], []
for r, dd, photos in upd:
    if r[0] not in alive: continue
    if dd:
        if len(r) > 14: r[14] = dd
        else: r.append(dd)
    photos = photos[:MAXP]
    if len(photos) <= len(r[13]) or len(photos) < 7: continue
    if any("img.kcar.com" in u for u in photos):
        toks = [f"Lkb/{r[0]}_{n}.webp" for n in range(len(photos))]
        pjobs += [(u, f"{KB}{r[0]}_{n}.webp") for n, u in enumerate(photos)]
    else:
        toks = [token(u) or "U" + u for u in photos]
    pupd.append((r, toks, photos))
if not dry and pjobs:
    os.makedirs(KB, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(16) as ex: list(ex.map(dl, pjobs))
old_t = {t for r, _, _ in pupd for t in r[13]}
def chk(item):
    r, toks, full = item
    if toks[0].startswith("L"):
        return [t for t in toks if dry or os.path.exists(REPO + "img/" + t[1:])]
    return [t for t, u in zip(toks, full) if t in old_t or ok_url(u)]
photo_upd = 0
with concurrent.futures.ThreadPoolExecutor(32) as ex:
    for (r, toks, full), good in zip(pupd, ex.map(chk, pupd)):
        if len(good) > len(r[13]):
            r[13] = good; photo_upd += 1

used = {x[4:] for r in rows for x in r[13] if x.startswith("Lkb/")}
old = [f for f in os.listdir(KB) if f not in used] if os.path.isdir(KB) else []
ids = [r[0] for r in rows]
assert len(ids) == len(set(ids)), "duplicate ids"
assert all(7 <= len(r[13]) <= MAXP for r in rows), "car without 7..60 photos"
if not dry:
    for f in old: os.remove(KB + f)
    d["updated"] = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
    d["cars"] = rows
    open(DATA, "w").write("// كل عربيات CarHub Korea (7 صور لكل عربية)\nwindow.CARHUB_ALL=" +
                          json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n")
print(json.dumps({"before": before, "after": len(rows), "removed": removed, "added": added, "price_updates": priced, "photo_updates": photo_upd, "with_desc": sum(1 for r in rows if len(r) > 14),
                  "photos_deleted": len(old), "per_source": collections.Counter(r[1] for r in rows), "dry": dry},
                 ensure_ascii=False))
