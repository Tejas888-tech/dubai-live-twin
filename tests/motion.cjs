// From the repository root run node tests/motion.cjs [--mobile] after building city.json.
// Run the actual lane and motion functions against mapped roads, without a GPU.
// Change road speeds twice in 30 seconds and check every active vehicle each frame.
const src=require('fs').readFileSync('index.html','utf8'),D=require('../city.json'),nR=D.r.length,EDG=[],NODE=[],CARS=[],CP=[],LOW=process.argv.includes("--mobile"),camDist=1922,follow=null,C={target:{x:-1535,z:762},goal:{dist:1922}},ang=237*Math.PI/180,cam={position:{x:-1535-Math.sin(ang)*1908,z:762+Math.cos(ang)*1908,y:234}},liveN=1,liveAt=Date.now(),closeCars=[],nearCarLimit=168,cMesh={instanceMatrix:{array:new Float32Array(5720*16)}},o5=[],dH=()=>18.5
let seed=141;const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
const lines=src.split('\n')
const code=[lines.find(l=>l.startsWith('const cl=')),lines.find(l=>l.startsWith('const hash=')),lines.find(l=>l.startsWith('function wM(')),src.slice(src.indexOf('function at(e,s,o)'),src.indexOf('return o}',src.indexOf('function at(e,s,o)'))+9),src.slice(src.indexOf('function buildRoads()'),src.indexOf('if(!tun){ribbon'))+'});}',src.slice(src.indexOf('function buildCars()'),src.indexOf('const prof=',src.indexOf('function buildCars()')))+'}',src.slice(src.indexOf('function sigGreen'),src.indexOf('const STA=[];'))].join('\n')
eval(code+'\nbuildRoads();buildCars();run(stepCars)')
function run(step){
 let t=1800000000000; const dt=1/20;let jumps=0,max=0,crashes=0,changes=0,nan=0,min=100,fail
 for(let j=0;j<600;j++){
 const old=CP.slice(),ids=CARS.map(c=>c.on?c.e:-1)
 if(j===120||j===360)for(let i=0;i<EDG.length;i+=5)EDG[i].lf=EDG[i].lb=j===120?.12:.88
 step(dt,t+=50)
 const occupied=new Map()
 for(const k of CARS)if(k.on){
 const c=k.id*3;if(!Number.isFinite(CP[c]+CP[c+1]+CP[c+2]))nan++
 if(j&&ids[k.id]>=0){if(ids[k.id]!==k.e)changes++;let d=Math.hypot(old[c]-CP[c],old[c+2]-CP[c+2]);max=Math.max(max,d);if(d>2)jumps++}
 const id=k.e*128+(k.dir>0?0:64)+k.lane;let q=occupied.get(id);if(!q)occupied.set(id,q=[]);for(let p of q){let gap=Math.abs(p-k.s);min=Math.min(min,gap);if(gap<6){crashes++;fail=[k.e,k.s,p]}}q.push(k.s)
 }
 }
 if(nan||jumps||crashes||changes<100||min<8.39)throw Error(JSON.stringify({nan,jumps,crashes,changes,min,fail}))
 console.log({max,jumps,nan,changes,crashes,min,fail,active:CARS.filter(k=>k.on).length,moving:CARS.filter(k=>k.on&&k.cv>.5).length})
}
