const assert=require('node:assert/strict'),src=require('fs').readFileSync('index.html','utf8');
const parse=new Function(src.slice(src.indexOf('function dubaiFlights'),src.indexOf('function startFlights'))+';return dubaiFlights')();
const now=Date.now(),a={name:'UAE123',lat:25.22,lon:55.35,at:now,dir:0,feet:0,kmh:0};
const read=(...flights)=>parse({flights,time:now},now);
assert.equal(read(a)[0].dir,0);
assert.equal(read(a)[0].info,'0 ft · 0 km/h');
assert.equal(read({...a,at:now-239000}).length,1);
assert.equal(read({...a,at:now-240000},{...a,at:now+120000},{...a,lat:23},{...a,lon:null},{...a,at:null}).length,0);
assert.throws(()=>parse({error:{}},now));
assert.throws(()=>parse({time:now-250000,flights:[a]},now));
const relay=require('../relay/api/flights');
const aircraft={lat:a.lat,lon:a.lon,flight:'UAE123  ',gs:100,seen_pos:5,track:0,alt_baro:8000};
let hits=0;
global.fetch=async()=>{hits++;return {ok:true,json:async()=>({now,ac:[aircraft,{...aircraft,dbFlags:1},{...aircraft,seen_pos:100}]})}};
const res={setHeader(){},status(c){this.code=c;return this},json(d){return d}};
const run=()=>relay({method:'GET',url:'/api/flights'},res);
(async()=>{
 const [data]=await Promise.all([run(),run()]);await run();
 assert.equal(hits,1);assert.equal(res.code,200);
 const flights=parse(data,now);
 assert.equal(flights.length,1);assert.equal(flights[0].at,now-5000);assert.equal(flights[0].info,'8000 ft · 185 km/h');
 assert.equal(flights[0].id,'UAE123');
 console.log('Flight relay, cache and marker tests passed')
})()
