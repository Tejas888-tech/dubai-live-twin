const assert=require('node:assert/strict'),src=require('fs').readFileSync('index.html','utf8');
const parse=new Function(src.slice(src.indexOf('function dubaiFlights'),src.indexOf('function startAirLabs'))+';return dubaiFlights')();
const t=1797496085, a={flight_iata:'EK123',lat:25.22,lng:55.35,updated:t,dir:0};
const read=(...response)=>parse({response},t*1000);
assert.equal(read(a)[0].dir,0);
assert.equal(read({...a,updated:t-179}).length,1);
assert.equal(read({...a,updated:t-180},{...a,updated:t+120},{...a,lat:23},{...a,lng:null},{...a,flight_iata:'<div>'},{...a,updated:null}).length,0);
assert.equal(read(a,{...a,updated:t-10}).length,1);
assert.equal(read(a,{...a,updated:t-10})[0].at,t*1000);
assert.equal(read({...a,flight_iata:null,flight_icao:'UAE123',alt:0,speed:0})[0].info,'0 m · 0 km/h');
assert.throws(()=>parse({error:{}},Date.now()));
console.log('Flight report tests passed')
