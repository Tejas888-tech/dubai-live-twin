// Dubai only. No credentials or client-selected upstream URLs.
const source='https://api.adsb.lol/v2/lat/25.12/lon/55.26/dist/25';
let cached,until=0,pending;
const requests=[];
function interval(){
 const now=Date.now();
 while(requests.length&&requests[0]<now-86400000)requests.shift();
 requests.push(now);
 return requests.length<=100?45000:requests.length<=200?120000:300000
}
async function getReports(){
 const res=await fetch(source,{signal:AbortSignal.timeout(10000),headers:{'User-Agent':'LivingDubai/1.0 (https://tejas888-tech.github.io/dubai-live-twin/)'}});
 if(!res.ok){
  if(res.status===429)until=Date.now()+1000*Math.max(180,Number(res.headers.get('retry-after'))||180);
  throw Error('Unavailable')
 }
 const data=await res.json();
 if(!Array.isArray(data.ac)||!Number.isFinite(data.now)||Math.abs(Date.now()-data.now)>90000)throw Error('No current snapshot');
 const flights=[];
 for(const a of data.ac){
  const {lat,lon,seen_pos,alt_baro,gs,track}=a;
  if(![lat,lon,seen_pos].every(Number.isFinite)||seen_pos<0||seen_pos>90||lat<24.69||lat>25.55||lon<54.79||lon>55.73)continue;
  if((a.dbFlags&1)||/^C/.test(a.category))continue;
  const clean=v=>typeof v==='string'&&/^[A-Z0-9-]{2,10}$/.test(v.trim())?v.trim():'';
  flights.push({name:clean(a.flight)||'Aircraft',type:clean(a.t),lat,lon,at:Math.round(data.now-seen_pos*1000),
   feet:alt_baro==='ground'?'ground':Number.isFinite(alt_baro)?alt_baro:null,
   kmh:Number.isFinite(gs)?Math.round(gs*1.852):null,dir:Number.isFinite(track)?track:null})
 }
 cached={time:data.now,flights,source:'adsb.lol',license:'ODbL-1.0'};
 until=Date.now()+interval();
 return cached
}
module.exports=async(req,res)=>{
 res.setHeader('Access-Control-Allow-Origin','https://tejas888-tech.github.io');
 res.setHeader('Cache-Control','no-store');
 if(req.method!=='GET'||req.url.includes('?'))return res.status(400).json({error:'GET only'});
 try{
  if(Date.now()>=until&&!pending){
   cached=null;
   pending=getReports().catch(e=>{until=Math.max(until,Date.now()+30000);throw e}).finally(()=>{pending=null})
  }
  const snapshot=pending?await pending:cached;
  if(!snapshot)throw Error('Unavailable');
  res.setHeader('Vercel-CDN-Cache-Control','public, s-maxage='+Math.max(1,Math.floor((until-Date.now())/1000)));
  return res.status(200).json({...snapshot,next:until})
 }catch{
  res.setHeader('Vercel-CDN-Cache-Control','public, s-maxage='+Math.max(30,Math.ceil((until-Date.now())/1000)));
  return res.status(503).json({error:'Flight data unavailable'})
 }
};
