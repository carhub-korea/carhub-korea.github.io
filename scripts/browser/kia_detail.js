// يتشغّل في تاب على https://cpo.kia.com/products/ . قبله: window.__NEW=[أرقام Kia الجديدة (من غير k)].
// بيضيف لوحده سيارات Kia Certified اللي على الموقع ومالهاش وصف. الناتج: window.__det={done,d:{"k<id>":{photos,desc}},err}
window.__det={done:false,d:{},err:[],n:0};(async()=>{const D=window.__det;
let site=[];try{const t=await fetch('https://carhub-korea.github.io/data_all.js',{cache:'no-store'}).then(r=>r.text());site=JSON.parse(t.slice(t.indexOf('{'),t.lastIndexOf('}')+1)).cars.filter(c=>c[1]==='Kia Certified'&&c.length<15).map(c=>c[0].slice(1))}catch(e){D.err.push('site:'+e)}
const ids=[...new Set([...(window.__NEW||[]).map(String),...site])];D.total=ids.length;
const PICK=['CENTER_FASCIA','STEERING_WHEEL','DRIVER_SEAT','BACK_SEAT','GAUGE','NAVIGATION','TRUNK','WHEEL_FL','HEADLAMP_L'];
const one=async id=>{const h=await fetch('/products/detail/?id='+id).then(r=>r.text());const o=JSON.parse(h.match(/<script id="__NEXT_DATA__"[^>]*>([\s\S]*?)<\/script>/)[1]).props.pageProps.productSSR;const im=(o.car&&o.car.images)||[];
 const tt=im.filter(i=>i.name==='TURNTABLE');const step=Math.max(1,Math.floor(tt.length/6));const ph=[];for(let k=0;k<tt.length&&ph.length<6;k+=step)ph.push(tt[k].url);
 for(const n of PICK){const x=im.find(i=>i.name===n);if(x&&ph.length<60)ph.push(x.url)}for(const x of im){if(ph.length>=60)break;if(!ph.includes(x.url)&&x.name!=='TURNTABLE')ph.push(x.url)}
 const c=o.car||{};D.d['k'+id]={photos:ph.map(u=>'https://cpo-cdn.kia.com/'+u),desc:{col:((c.color||{}).exteriorCodeName||'')+' '+((c.color||{}).exteriorCode||''),cc:c.displacement,seat:c.door,acc:o.insuranceRecord?o.insuranceRecord.damaged:null,opt:(o.mainOptions||[]).filter(x=>x.has).map(x=>x.mainOption)}}};
let i=0;await Promise.all(Array.from({length:4},async()=>{while(i<ids.length){const x=ids[i++];try{await one(x)}catch(e){D.err.push(x+':'+String(e).slice(0,50))}D.n++}}));D.done=true})();"started"
