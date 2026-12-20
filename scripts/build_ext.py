#!/usr/bin/env python3
"""تحديث عربيات Autowini و Autobell Global و Kcar و Auctionwini على CarHub Korea.

الخطوات (من جذر الريبو):
  python3 scripts/build_ext.py collect FILES...   # ملفات نتايج أداة الجافاسكربت ({"src":..,"rows":..})
  python3 scripts/build_ext.py plan               # بيكتب /tmp/need_aw.json و /tmp/need_kc.json (صور ناقصة)
  python3 scripts/build_ext.py photos FILES...    # بيحفظ الصور من دفعات {"k":..,"ph":{id:base64}}
  python3 scripts/build_ext.py build              # بيكتب data_ext.js و data_aw.js ويمسح الصور القديمة
لو مصدر رجّع صفر عربيات، عربياته القديمة بتفضل زي ما هي.
"""
import json, sys, os, re, glob, base64, datetime, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "/tmp/ext_raw.json"
KO = {"Sorento": "쏘렌토", "Sportage": "스포티지", "Tucson": "투싼"}
OK_FUEL = ("가솔린", "가솔린+전기")


def read_tool_file(f):
    try:
        t = json.load(open(f))[0]["text"]
        v = json.JSONDecoder().raw_decode(t)[0]
        return json.loads(v) if isinstance(v, str) else v
    except Exception:
        return None


def fuel(f, name=""):
    f = (f or "").replace(" ", "")
    if "Electric" in f or "전기" in f or "HEV" in name:
        return "가솔린+전기"
    return {"Gasoline": "가솔린", "가솔린": "가솔린"}.get(f)


def load_js(name, var):
    p = os.path.join(ROOT, name)
    if not os.path.exists(p):
        return {}
    s = open(p).read()
    return json.loads(s[s.index("=") + 1:].rstrip().rstrip(";"))


def enc_keys():
    d = load_js("data.js", "CARHUB_DATA")
    b = lambda m: "S" if "쏘렌토" in m else "P" if "스포티지" in m else "T" if "투싼" in m else m
    return {f"{b(r[2])}{r[5]}_{r[6]}" for r in d.get("cars", [])}, b


def collect(files):
    raw = json.load(open(RAW)) if os.path.exists(RAW) else {}
    for f in files:
        d = read_tool_file(f)
        if isinstance(d, dict) and "src" in d:
            raw.setdefault(d["src"], {})
            for r in d["rows"]:
                raw[d["src"]][str(r[0])] = r
    json.dump(raw, open(RAW, "w"), ensure_ascii=False)
    print({k: len(v) for k, v in raw.items()})


def abimg(p):
    if p.startswith("http"):
        return p
    if p.startswith("MPARK_BATCH_INSERT/"):
        return "https://image.m-park.co.kr/mpark/AttEdit/CarPhoto/Large/" + p.split("/", 1)[1]
    if p.startswith("AUTOBELL_IMG/"):
        return "https://static.glovis.net/" + p.split("/", 1)[1]
    return "https://cdn.autobellglobal.com/images/" + p


def kcnum(u):
    m = re.search(r"(\d{8})_", u or "")
    return m and m.group(1)


def assemble():
    raw = json.load(open(RAW)) if os.path.exists(RAW) else {}
    old = load_js("data_ext.js", "CARHUB_EXT")
    encK, b = enc_keys()
    kc_raw = list(raw.get("kc", {}).values())
    ab_raw = list(raw.get("ab", {}).values())
    aw_raw = list(raw.get("aw", {}).values())
    out = {}
    # Kcar
    kc = []
    for (cd, mk, mn, whl, grd, fu, yr, km, prc, ph, img, rgn) in kc_raw:
        if fu not in OK_FUEL:
            continue
        phone = ("82" + ph.replace("-", "")[1:]) if ph and ph.startswith("010") else ""
        kc.append(dict(row=[cd, "h" if mk == "현대" else "k", mn, whl.replace(mk + " ", "", 1), fu, yr, km, prc, rgn, phone], img=img))
    kcn = {r["row"][0][2:] for r in kc}
    # Autobell
    ab, seen = [], set()
    for (id, mk, m, dm, gr, fu, yr, km, pr, promo, ph) in ab_raw:
        f = fuel(fu, f"{dm} {gr}")
        if f not in OK_FUEL or not ph:
            continue
        urls = [abimg(p) for p in ph]
        if "img.kcar.com" in urls[0] and kcnum(urls[0]) in kcn:
            continue  # نفس عربية Kcar
        seen.add((m, yr, km))
        ab.append(dict(row=[id, "h" if mk == "HYUNDAI" else "k", KO[m] + (" 하이브리드" if f == OK_FUEL[1] else ""), f"{dm} {gr}".strip(), f, yr, km, promo or pr, urls],
                       img=urls[0] if "img.kcar.com" in urls[0] else None))
    # Autowini
    aw = []
    for (id, mk, m, mn, cl, fu, yr, km, pr, disc, img) in aw_raw:
        f = fuel(fu, f"{mn} {cl}")
        if f not in OK_FUEL or (m, yr, km) in seen or f"{b(KO[m])}{yr}_{km}" in encK:
            continue
        seen.add((m, yr, km))
        aw.append(dict(row=[id, "h" if mk == "Hyundai" else "k", KO[m] + (" 하이브리드" if f == OK_FUEL[1] else ""), f"{mn} {cl}".strip(), f, yr, km, disc or pr, [id]], img=img))
    # مصدر رجّع صفر؟ سيب القديم
    res = {}
    for key, new in (("kc", kc), ("ab", ab), ("aw", aw)):
        res[key] = [x["row"] for x in new] if new else old.get(key, [])
        out[key] = new
    return res, out


def plan():
    big = lambda u: u.replace("https://img.kcar.com", "").replace("/kcarM_", "/kcar_").replace("/logo/close_330_hq.jpg", "/main/main780.jpg")
    res, out = assemble()
    need_aw = [[x["row"][0], x["img"]] for x in out["aw"] if not os.path.exists(f"{ROOT}/img/aw/{x['row'][0]}.webp")]
    need_kc = [[x["row"][0], big(x["img"])] for x in out["kc"] if not os.path.exists(f"{ROOT}/img/kc/{x['row'][0]}.webp")]
    need_kc += [[x["row"][0], big(x["img"])] for x in out["ab"] if x["img"] and not os.path.exists(f"{ROOT}/img/kc/{x['row'][0]}.webp")]
    nojpg = lambda sub: (lambda x: not os.path.exists(f"{ROOT}/img/{sub}/{x[0]}.jpg"))
    need_aw = (sorted(need_aw, key=nojpg("aw"), reverse=True))[:300]
    need_kc = (sorted(need_kc, key=nojpg("kc"), reverse=True))[:300]
    json.dump(need_aw, open("/tmp/need_aw.json", "w"), separators=(",", ":"))
    json.dump(need_kc, open("/tmp/need_kc.json", "w"), separators=(",", ":"))
    print("need photos: autowini", len(need_aw), "kcar", len(need_kc))


def photos(files):
    n = 0
    for f in files:
        d = read_tool_file(f)
        if not (isinstance(d, dict) and "ph" in d):
            continue
        for i, b64 in d["ph"].items():
            raw = base64.b64decode(b64)
            if raw[:4] != b"RIFF":
                continue
            sub = "kc" if i.startswith(("EC", "KV")) else "aw"
            os.makedirs(f"{ROOT}/img/{sub}", exist_ok=True)
            open(f"{ROOT}/img/{sub}/{i}.webp", "wb").write(raw)
            n += 1
    print("saved", n)


def build():
    res, out = assemble()
    has = lambda sub, i: os.path.exists(f"{ROOT}/img/{sub}/{i}.webp") or os.path.exists(f"{ROOT}/img/{sub}/{i}.jpg")
    res["aw"] = [r for r in res["aw"] if has("aw", r[0])]
    res["kc"] = [r for r in res["kc"] if has("kc", r[0])]
    res["ab"] = [r for r in res["ab"] if "img.kcar.com" not in r[8][0] or has("kc", r[0])]
    d = {"updated": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"), **res}
    open(f"{ROOT}/data_ext.js", "w").write("// عربيات Autobell Global و Autowini و Kcar\nwindow.CARHUB_EXT=" + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n")
    # صور عربيات مبقتش موجودة
    keep = {"aw": {r[0] for r in res["aw"]}, "kc": {r[0] for r in res["kc"]} | {r[0] for r in res["ab"]}}
    gone = 0
    for sub in ("aw", "kc"):
        for f in glob.glob(f"{ROOT}/img/{sub}/*.webp") + glob.glob(f"{ROOT}/img/{sub}/*.jpg"):
            i, ext = os.path.splitext(os.path.basename(f))
            if i not in keep[sub] or (ext == ".jpg" and os.path.exists(f"{ROOT}/img/{sub}/{i}.webp")):
                os.remove(f); gone += 1
    # Auctionwini
    raw = json.load(open(RAW)) if os.path.exists(RAW) else {}
    auc = list(raw.get("auc", {}).values())
    if "auc" in raw:
        cars = []
        for (code, name, ft, odo, bid, start, imgs) in auc:
            m = re.match(r"(\d{4}) (Kia|Hyundai) (.*)", name)
            if not m:
                continue
            yr, mk, model = m.groups()
            base = next((v for k, v in KO.items() if k.lower() in model.lower()), None)
            if not base:
                continue
            hy = "Electric" in ft or "hybrid" in model.lower()
            cars.append({"id": "aw-" + code, "b": "h" if mk == "Hyundai" else "k", "model": base + (" 하이브리드" if hy else ""), "trim": model, "fuel": "가솔린+전기" if hy else "가솔린",
                         "year": int(yr), "km": odo, "usd": bid,
                         "ends": datetime.datetime.fromtimestamp(start, datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
                         "url": "https://buyer.auctionwini.com/liveAuction/detail-" + code, "photos": [u + "?w=720" for u in imgs]})
        a = {"updated": d["updated"], "source": "Auctionwini", "cars": cars}
        open(f"{ROOT}/data_aw.js", "w").write("// عربيات مزاد Auctionwini\nwindow.CARHUB_AUCTION=" + json.dumps(a, ensure_ascii=False) + ";\n")
    print("autobell", len(res["ab"]), "autowini", len(res["aw"]), "kcar", len(res["kc"]), "auction", len(auc), "old photos removed", gone)


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    {"collect": lambda: collect(args), "plan": plan, "photos": lambda: photos(args), "build": build}[cmd]()
