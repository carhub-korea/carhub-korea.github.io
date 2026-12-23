// يتشغّل في تاب على https://certified.hyundai.com/p/search/vehicle . قبله: window.__NEW=[goodsNo الجديدة (من غير h)].
// بيضيف لوحده سيارات Hyundai Certified اللي على الموقع ومالهاش وصف. الناتج: window.__det={done,d:{"h<id>":{photos,desc}},err}
window.__det={done:false,d:{},err:[],n:0};(async()=>{const D=window.__det;const B='https://certified-static.hyundai.com/contents/goods/shootConts/tobepic/02/';
let site=[];try{const t=await fetch('https://carhub-korea.github.io/data_all.js',{cache:'no-store'}).then(r=>r.text());site=JSON.parse(t.slice(t.indexOf('{'),t.lastIndexOf('}')+1)).cars.filter(c=>c[1]==='Hyundai Certified'&&c.length<15).map(c=>c[0].slice(1))}catch(e){D.err.push('site:'+e)}
const ids=[...new Set([...(window.__NEW||[]).map(String),...site])];D.total=ids.length;
const one=async id=>{const h=await fetch('/p/goods/goodsDetail.do?goodsNo='+id).then(r=>r.text());const t=new DOMParser().parseFromString(h,'text/html').body.textContent.replace(/\s+/g,' ');
 const g=(rx)=>{const m=t.match(rx);return m?m[1]:null};const nmax=Math.max(0,...[...h.matchAll(/PRD602_300_(\d+)\.JPG/gi)].map(m=>+m[1]));
 const ph=[B+'exterior/'+id+'/PRD602_233.JPG/dims/crop/2304x1536+600+770/resize/1200x800/optimize',B+'exterior/'+id+'/PRD602_200.JPG/dims/resize/1200x800/optimize'];for(let n=1;n<=Math.min(13,nmax||12);n++)ph.push(B+'usp/'+id+'/PRD602_300_'+n+'.JPG/dims/resize/1200x800/optimize');
 const i=t.indexOf('옵션 정보');const os=i>=0?t.slice(i,i+3000):'';
 D.d['h'+id]={photos:ph,desc:{col:g(/외관컬러 (.+?) 내장컬러/),cc:g(/배기량 ([\d,]+)cc/),seat:g(/승차인원 (\d+)인승/),acc:g(/내차피해 (\d+)건/),opt:os?[os]:[]}}};
let i=0;await Promise.all(Array.from({length:3},async()=>{while(i<ids.length){const x=ids[i++];try{await one(x)}catch(e){D.err.push(x+':'+String(e).slice(0,50))}D.n++}}));D.done=true})();"started"
