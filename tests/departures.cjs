const assert=require('node:assert/strict'),src=require('fs').readFileSync('index.html','utf8');
new Function(src.split('<script>')[1].split('</script>')[0]);
const elements={},$=id=>elements[id]??={setAttribute(){},add(){},addEventListener(){}};
const LD={},C={target:{x:0,z:0}},LABS=[{extra:{k:'metro',n:'Dubai Internet City metro station'},v:{x:10,z:20}}];
const document={addEventListener(){}},Option=class{},setInterval=()=>{},closePops=()=>{},esc=String;
const check=()=>{
 assert.equal(Object.keys(railTable).length,55);
 for(const station of Object.values(railTable))for(const days of Object.values(station.lines)){
  assert.equal(days.length,4);
  for(const [f,l] of days)assert(f>=300&&f<600&&l>1200&&l<1530)
 }
 assert.equal(busNext(418,1140,120),420);
 assert.equal(busNext(420,1140,120),420);
 assert.equal(busNext(421,1140,120),540);
 assert.equal(busNext(1141,1140,120),1860);
 assert.equal(busNext(1259,1260,30),1260);
 assert.equal(dubaiService(Date.parse('2026-12-19T00:15:00+04:00')).column,1);
 assert.equal(dubaiService(Date.parse('2026-12-20T07:59:00+04:00')).column,3);
 $('#depart').hidden=true;startDepartures();$('#transitOpen').onclick();
 assert.equal($('#stationPick').value,'R34');
 assert.match($('#serviceTimes').innerHTML,/Centrepoint/);
 $('#busTab').onclick();assert.match($('#serviceTimes').innerHTML,/H02.*H04/);
 assert(LD.stationBoard(LABS[0]));assert.match($('#serviceTimes').innerHTML,/Expo 2020/);
 console.log('Timetable and controls passed')
};
eval(src.slice(src.indexOf('const railTable='),src.indexOf('function closePops('))+';('+check.toString()+')()');
