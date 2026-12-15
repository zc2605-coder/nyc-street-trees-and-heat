const study = {{DATA}};
const {codes, hvi, pop, borough, model, focus: focusAreas} = study;
const fmt = n => n.toLocaleString('en-US');
const rules = ['population','capacity','priority'];
const ruleNames = ['By population','By listed spaces','Highest risk first'];
function pairs(target, labels, values, legend, max, precision=0) {
  const section = document.querySelector(target);
  const ticks = Array.from({length:5},(_,i)=>'<span>'+fmt(i*max/4)+'</span>').join('');
  const rows = labels.map((label,i)=>{
    const bars = values[i].map((n,j)=>{
      const shown = precision ? n.toFixed(precision) : fmt(n);
      return '<div class="bar" style="width:'+100*n/max+'%" aria-label="'+legend[j]+', '+shown+'"><b>'+shown+'</b></div>';
    }).join('');
    return '<div class="pair-label">'+label+'</div><div class="pair">'+bars+'</div>';
  }).join('');
  section.innerHTML = key(legend)+'<div class="pairs">'+rows+'<div class="rate-axis">'+ticks+'</div></div>';
}
function key(labels) {
  return '<div class="legend">'+labels.map(text=>'<span><i></i>'+text+'</span>').join('')+'</div>';
}
function groupChart(target) {
  const values = [model.original, model.fallback].map(m=>[m.pooled[0],m.pooled[4]]);
  pairs(target,['Map points only','With fallback coordinates'],values,['Lowest risk (1)','Highest risk (5)'],200,1);
}
function allocationChart(target, fallback=false) {
  const broad = fallback ? model.fallback : model.original;
  const parks = fallback ? model.fallback_dpr : model.dpr_only;
  const values = rules.map(rule=>[broad.rules[rule].high,parks.rules[rule].high]);
  pairs(target,ruleNames,values,['NYC Parks or unknown manager','NYC Parks only'],1000);
}
function rankChart(target) {
  const marks = focusAreas.map(z=>{
    const index=codes.indexOf(z);
    const a=model.original.rank[index], b=model.fallback.rank[index];
    const points=[a,b].map((v,i)=>{
      const x=v/60*100;
      const offset=v===Math.min(a,b)?'-1.12em':'1.12em';
      return '<i class="rpoint '+(i?'alt':'')+'" style="left:'+x+'%"></i><span class="rlabel" '+(v===45?'data-out':'')+' style="left:calc('+x+'% + '+offset+')">'+v+'</span>';
    }).join('');
    return '<span class="area">'+z+'</span><div class="rtrack"><i class="connector" style="left:'+Math.min(a,b)/60*100+'%;width:'+Math.abs(a-b)/60*100+'%"></i>'+points+'</div>';
  }).join('');
  const axis = [1,15,30,45,60].map(n=>'<span style="left:'+n*100/60+'%">'+n+'</span>').join('');
  document.querySelector(target).innerHTML=key(['Map points only','With fallback coordinates'])+
    '<div class="rank-grid"><div class="rhead">Lowest quarter (ranks 1 to 45)</div>'+marks+'<div class="rax">'+axis+'</div></div>';
}
function heatKey(){
  return '<span>Lower</span>'+[1,2,3,4,5].map(n=>'<i style="background:var(--h'+n+')">'+n+'</i>').join('')+'<span>Higher risk</span>';
}
function localTotal(m,r){return focusAreas.reduce((sum,z)=>sum+m.rules[r].slots[codes.indexOf(z)],0)}
function localChart(target, fallback=false) {
  const broad = fallback ? model.fallback : model.original;
  const parks = fallback ? model.fallback_dpr : model.dpr_only;
  const values = rules.map(r=>[localTotal(broad,r),localTotal(parks,r)]);
  pairs(target,ruleNames,values,['NYC Parks or unknown manager','NYC Parks only'],140);
}
