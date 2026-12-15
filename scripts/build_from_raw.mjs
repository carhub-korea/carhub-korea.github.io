// يحوّل بيانات Encar الخام لـ data.js (الأسامي بالكوري الأصلي، والترجمة بتحصل في الموقع حسب اللغة)
import { readFileSync, writeFileSync } from "node:fs";
const SKIP = /포터|봉고|마이티|카운티|파비스|엑시언트|트럭|버스|덤프|냉동|탑차|어린이보호|냉동차/;
const raw = JSON.parse(readFileSync(process.argv[2], "utf8"));
const BK = { "현대": "h", "기아": "k" };
const seen = new Set(), rows = [];
for (const [id, mk, model, badge, bd, fuel, year, km, price, city, ph] of raw) {
  if (!BK[mk] || SKIP.test(model) || !ph.length || !price || price >= 9999 || seen.has(ph[0])) continue;
  seen.add(ph[0]);
  rows.push([id, BK[mk], model, (badge + " " + (bd || "")).trim(), fuel, +year, km, price, city, ph.map(p => p.replace("/carpicture", "").replace(/\.jpg$/, ""))]);
}
writeFileSync(new URL("../data.js", import.meta.url), "window.CARHUB_DATA=" + JSON.stringify({ v: 2, updated: new Date().toISOString(), cars: rows }) + ";\n");
console.log(rows.length, rows.filter(r => r[1] === "h").length, rows.filter(r => r[1] === "k").length);
