const B=require('../engine.js');
const SP={scooter:{NS:13,NP:[6,8,10,12,14,16],m:{burst:90,base:35,burst_s:10,period_s:60},R:{R5_s:1800,R5_Wh:1000,R6_kg:10,R7_inr:100000,R8_h:1.5,R12_L:8}},
backup:{NS:13,NP:[8,10,12,14,16,18,20],m:{burst:20,base:20,burst_s:10,period_s:60},R:{R5_s:7200,R5_Wh:1500,R6_kg:20,R7_inr:200000,R8_h:4,R12_L:15}}};
function run(prod,amb,bud,head,age){
  const p=SP[prod],R=Object.assign({},p.R,{R7_inr:bud}),S=B.SEARCH_SPACE,rows=[];
  for(const cell of B.SEARCH_CELLS)for(const NP of p.NP)for(const busbar of S.busbar)for(const cooling of S.cooling)for(const bal of S.bal)for(const bms of S.bms){
    const cfg={cell,NS:p.NS,NP,busbar,cooling,bal,bms},r=B.quickEval(cfg,p.m,R);
    const fails=r.verdicts.filter(v=>v[2]==='FAIL'&&v[0]!=='C10').map(v=>v[0]);
    let head_=null,done=false,peak=null;
    if(!fails.filter(x=>x!=='R7').length){const d=B.build(cfg,p.m),s=B.sim(d,B.missionProfile(d.mission),amb,{dt:0.25,eol:age==='eol'});head_=d.T_MAX-s.Thot_max;peak=s.Thot_max;done=s.t60===null&&s.t>=R.R5_s-1&&s.Wh>=R.R5_Wh-1e-9;}
    rows.push({key:B.label(cfg),inr:r.bom.inr_module,fails,head:head_,peak,done});
  }
  const ok=r=>!r.fails.length&&r.done&&r.head>=head-1e-9, q=rows.filter(ok).sort((a,b)=>a.inr-b.inr);
  return {n:rows.length,nBudget:rows.filter(r=>!r.fails.includes('R7')).length,nHardOk:rows.filter(r=>!r.fails.filter(x=>x!=='R7').length).length,nBoth:rows.filter(r=>!r.fails.length).length,nQual:q.length,minInr:q[0]&&q[0].inr,win:q[0]&&[q[0].key,q[0].peak],
   bestHead:Math.max(...rows.filter(r=>!r.fails.length).map(r=>r.head))};
}
const cases=JSON.parse(process.argv[2]),out={};for(const c of cases)out[c.id]=run(c.prod,c.amb,c.bud,c.head,c.age||'new');console.log(JSON.stringify(out));
