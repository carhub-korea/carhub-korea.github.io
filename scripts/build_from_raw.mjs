// يحوّل بيانات Encar الخام لـ data.js (الأسامي بالكوري الأصلي، والترجمة بتحصل في الموقع حسب اللغة)
import { readFileSync, writeFileSync } from "node:fs";
const ALLOW = /쏘렌토|스포티지|투싼/;
const MIN_YEAR = 2024;
const SKIP = /렌터카|렌트카|렌트|리스|포터|봉고|마이티|카운티|파비스|엑시언트|트럭|버스|덤프|냉동|탑차|어린이보호|어린이|보호차|냉동차|앰뷸런스|구급/;
const raw = JSON.parse(readFileSync(process.argv[2], "utf8"));
const BK = { "현대": "h", "기아": "k" };
// الصور بتتخزن مختصرة: [المسار المشترك, [النهايات]]
const photoPack = ps => { const b = ps[0].replace(/_\d+$/, ""); return ps.every(p => p.startsWith(b + "_")) ? [b, ps.map(p => p.slice(b.length + 1))] : ps; };
const seen = new Set(), rows = [];
for (const [id, mk, model, badge, bd, fuel, year, km, price, city, ph] of raw) {
  if (!BK[mk] || !ALLOW.test(model) || +year < MIN_YEAR || SKIP.test(model + " " + badge + " " + (bd || "")) || !["가솔린","가솔린+전기"].includes(fuel) || !ph.length || !price || price >= 9999 || seen.has(ph[0])) continue;
  seen.add(ph[0]);
  rows.push([id, BK[mk], model, (badge + " " + (bd || "")).trim(), fuel, +year, km, price, city, photoPack(ph.map(p => p.replace("/carpicture", "").replace(/\.jpg$/, "")))]);
}
writeFileSync(new URL("../data.js", import.meta.url), "window.CARHUB_DATA=" + JSON.stringify({ v: 3, updated: new Date().toISOString(), cars: rows }) + ";\n");
console.log(rows.length, rows.filter(r => r[1] === "h").length, rows.filter(r => r[1] === "k").length);
