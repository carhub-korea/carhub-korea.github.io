// يتشغّل في تاب على https://www.autobellglobal.com/usedcar/list . قبله: window.__NEW=[carKey الجديدة (من غير g)].
// بيضيف لوحده سيارات Autobell Global اللي على الموقع ومالهاش وصف. بيفتح كل سيارة في iframe مخفي (8 مع بعض) — خلّي التاب قدام عشان يبقى أسرع.
// الناتج: window.__det={done,d:{"g<key>":{photos,desc}},err}
window.__det={done:false,d:{},err:[],n:0};(async()=>{const D=window.__det;
let site=[];try{const t=await fetch('https://carhub-korea.github.io/data_all.js',{cache:'no-store'}).then(r=>r.text());site=JSON.parse(t.slice(t.indexOf('{'),t.lastIndexOf('}')+1)).cars.filter(c=>c[1]==='Autobell Global'&&c.length<15).map(c=>c[0].slice(1))}catch(e){D.err.push('site:'+e)}
const ids=[...new Set([...(window.__NEW||[]).map(String),...site])];D.total=ids.length;
const conv=p=>{if(/img\.kcar\.com/.test(p))return p;const m=p.match(/^\/gab\/nas\/data\/imgs\/(.+)\.(jpe?g)$/i);return m?'https://cdn.autobellglobal.com/images/'+m[1]+'_large.'+m[2]:null};
const one=key=>new Promise(res=>{const f=document.createElement('iframe');f.style.cssText='position:fixed;left:-3000px;width:1200px;height:900px;visibility:hidden';f.src='/usedcar/info/'+key;let k=0;
 const iv=setInterval(()=>{k++;let v=null;try{const el=f.contentDocument&&f.contentDocument.querySelector('.pg-used-car-view');v=el&&el.__vue__}catch(e){}
  if(v&&v.thumb&&v.thumb.length&&v.goodsInfo&&v.goodsInfo.info){const inf=v.goodsInfo.info;const sub=v.subOption||{};const ins=inf.insuranceData||{};
   D.d['g'+key]={photos:v.thumb.map(x=>conv(x.fullPath||'')).filter(Boolean).slice(0,15),desc:{col:inf.color,cc:inf.displacement,seat:inf.seatCount,acc:null,opt:[].concat(...Object.values(sub)).map(String)}};clearInterval(iv);f.remove();res()}
  else if(k>40){clearInterval(iv);f.remove();D.err.push(key);res()}},500);document.body.appendChild(f)});
let i=0;await Promise.all(Array.from({length:8},async()=>{while(i<ids.length){const x=ids[i++];await one(x);D.n++}}));D.done=true})();"started"
