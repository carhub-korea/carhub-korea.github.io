// يتشغّل في تاب على https://fem.encar.com/cars/detail/<أي رقم>. قبله: window.__NEW=[أرقام Encar الجديدة (من غير e)] (لحد 150).
// بيضيف لوحده سيارات Encar اللي على الموقع ومالهاش وصف (لحد 400 في المرة)، وwindow.__SOLDQ=[أرقام اتشالت من اللستة] للتأكد إنها اتباعت.
// الناتج: window.__det={done, d:{"e<Id>":{photos:[..15],desc:{...}}}, sold:["e<Id>"], err:[]}
window.__det={done:false,d:{},sold:[],err:[],n:0};(async()=>{const D=window.__det;
const OPT={"010":"선루프","005":"내비게이션","014":"가죽시트","007":"열선시트","022":"열선시트","009":"통풍시트","034":"통풍시트","006":"전동시트","021":"전동시트","057":"스마트키","058":"후방 카메라","087":"360도 어라운드 뷰","003":"주차감지센서","032":"주차감지센서","085":"주차감지센서","095":"헤드업 디스플레이(HUD)","059":"파워 전동 트렁크","023":"자동 에어컨","075":"헤드램프(LED)","082":"열선 스티어링 휠","079":"어댑티브 크루즈","086":"후측방 경보 시스템","074":"하이패스"};
const get=async id=>{const h=await fetch('/cars/detail/'+id).then(r=>r.text());const i=h.indexOf('__PRELOADED_STATE__');if(i<0)throw 'nostate';const j=h.indexOf('{',i);const k=h.indexOf('</script>',j);return JSON.parse(h.slice(j,k).trim().replace(/;\s*$/,''))};
let site=[];try{const t=await fetch('https://carhub-korea.github.io/data_all.js',{cache:'no-store'}).then(r=>r.text());site=JSON.parse(t.slice(t.indexOf('{'),t.lastIndexOf('}')+1)).cars.filter(c=>c[1]==='Encar'&&c.length<15).map(c=>c[0].slice(1))}catch(e){D.err.push('site:'+e)}
const ids=[...new Set([...(window.__NEW||[]).map(String),...site.slice(0,window.__MAXOLD||400)])];D.total=ids.length;
const one=async id=>{const s=await get(id);const b=s.cars.base;const ph=(b.photos||[]).slice().sort((a,b)=>a.code<b.code?-1:1).slice(0,15).map(p=>'https://ci.encar.com/carpicture'+p.path.replace(/^\/carpicture\//,'/')+'?impolicy=heightRate&rh=720&cw=1080&ch=720&cg=Center');
 const sp=b.spec||{};const op=[...new Set(((b.options||{}).standard||[]).map(c=>OPT[c]).filter(Boolean))];
 D.d['e'+id]={photos:ph,desc:{col:sp.customColor?sp.colorName+' '+sp.customColor:sp.colorName,cc:sp.displacement,seat:sp.seatCount,acc:null,opt:op}}};
const pool=async(arr,fn)=>{let i=0;await Promise.all(Array.from({length:4},async()=>{while(i<arr.length){const x=arr[i++];try{await fn(x)}catch(e){D.err.push(x+':'+String(e).slice(0,50))}D.n++;await new Promise(r=>setTimeout(r,150))}}))};
await pool(ids,one);
await pool((window.__SOLDQ||[]).map(String),async id=>{const s=await get(id);const st=s.cars.base.advertisement&&s.cars.base.advertisement.status;if(st!=='ADVERTISE')D.sold.push('e'+id)});
D.done=true})();"started"
