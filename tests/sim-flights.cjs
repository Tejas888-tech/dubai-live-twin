const fs=require('node:fs'),assert=require('node:assert/strict'),s=fs.readFileSync('index.html','utf8');
const leg=Function(s.slice(s.indexOf('function exampleLeg'),s.indexOf('function demoAirframes'))+';return exampleLeg')();
for(const arrival of [true,false]){
 let prev=leg(0,arrival);
 for(let t=1;t<360;t++){
  const p=leg(t,arrival);
  assert(p.height>=0&&p.fade>=0&&p.fade<=1);
  assert(p.along>=prev.along&&p.along-prev.along<145);
  assert(arrival?p.height<=prev.height:p.height>=prev.height);
  prev=p
 }
 assert.deepEqual(leg(360,arrival),leg(0,arrival))
}
assert.equal(leg(300,true).height,0);
assert.equal(leg(48,false).height,0);
console.log('Simulation trajectories passed')
