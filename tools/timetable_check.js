const SL=require(process.argv[2]); const S=[1597,2370,3063];
const f=e=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Stockholm',weekday:'short',hour:'2-digit',minute:'2-digit'}).format(new Date(e*1000));
function list(dateIso,i,j){ // all departures i->j during the service day starting dateIso 03:00 local
  let t=Date.parse(dateIso+'T03:00:00+01:00')/1000,end=t+86400,o=[];
  for(;;){const r=SL.trip(i,j,t,S); if(!r||r.dep>=end)break; o.push(f(r.dep).slice(-5)+'>'+f(r.arr).slice(-5)); t=r.dep+1;} return o;}
for (const [d,l] of [['2026-12-14','Mon'],['2026-12-18','Fri'],['2026-12-19','Sat'],['2026-12-20','Sun'],['2026-12-24','Thu before holiday'],['2026-12-25','Christmas Day']]) {
  const a=list(d,0,2), b=list(d,2,0), c=list(d,1,0);
  console.log(l, d, '\n  Lahäll>Näsbypark', a.length, a.slice(0,6).join(' '), '…', a.slice(-9).join(' '), '\n  Näsbypark>Lahäll', b.length, b.slice(0,5).join(' '), '…', b.slice(-8).join(' '),'\n  Näsby allé>Lahäll', c.slice(0,2).join(' '));
}
// live positions through a weekday afternoon
let t=Date.parse('2026-12-14T14:05:00+01:00')/1000;
for(let k=0;k<26;k++,t+=60) console.log(f(t), JSON.stringify(SL.live(t,S).map(x=>[Math.round(x.s),x.dir,+x.v.toFixed(1),x.dep?f(x.dep).slice(-5):null])));
let mx=0,two=0,n=0; for(let t=Date.parse('2026-12-14T03:00:00+01:00')/1000,e=t+86400;t<e;t+=5){const L=SL.live(t,S); n++; if(L.length>1)two++; L.forEach(x=>mx=Math.max(mx,x.v));}
console.log('max speed m/s',mx.toFixed(1),'share of time with two sets',(two/n).toFixed(3));
console.log('next at 02:30 Tue', f(SL.next(Date.parse('2026-12-15T02:30:00+01:00')/1000,S)));
