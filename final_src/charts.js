const study = {{DATA}};
const {codes, hvi, pop, borough, model, focus: focusAreas} = study;
const fmt = n => n.toLocaleString('en-US');
const rules = ['population','capacity','priority'];
const ruleNames = ['Population','Listed spaces','Heat priority'];
const sum=a=>a.reduce((x,y)=>x+y,0);
const pct=(v,d=1)=> (Math.round((v*100+1e-9)*10**d)/10**d).toFixed(d)+'%';
const budgets=[...new Set(study.summary.map(s=>s.budget))];
const result=(n,k,m='fallback')=>study.summary.find(s=>s.budget===n&&s.strategy===k&&s.evaluation_coordinate_method===m);
const fixed=(n,k,m='fallback')=>study.fixed[[n,k,m].join('_')];
const base=rules.map(k=>result(1000,k)), heat=base[2], plan=fixed(1000,'priority');
const order5=codes.map((_,i)=>i).filter(i=>hvi[i]===5).sort((i,j)=>plan.unmatched[j]-plan.unmatched[i]||i-j);
const mainCase=order5[0], queens=codes.indexOf('11429');
const series=budgets.map(n=>result(n,'priority'));
const audit=study.source_audit;
const values={
  small:series[0].supported,large:series.at(-1).supported,areas:codes.length, high:order5.length, residents:fmt(sum(pop)),top:codes[mainCase],district:borough[mainCase],
  planSize:fmt(heat.budget),cityStart:fmt(base[0].supported),cityHeat:fmt(heat.supported),
  first:base[0].hvi5_supported,last:heat.hvi5_supported,initial:pct(base[0].coverage),final:pct(heat.coverage),
  share:pct(heat.hvi5_parks/heat.parks_records),targetShare:pct(heat.hvi5_target/heat.budget,0),
  cap:fmt(heat.hvi5_parks),parks:fmt(heat.parks_records),broad:fmt(model.original.total),
  wide:fmt(model.fallback.total),strict:fmt(model.dpr_only.total),identified:pct(heat.parks_records/model.fallback.total),
  shift:heat.hvi5_mismatch,short:heat.hvi5_shortfall,miss:heat.unmatched,
  localT:plan.target[mainCase],localP:model.fallback_dpr.count[mainCase],localG:plan.unmatched[mainCase],
  localSeries:budgets.map(n=>fixed(n,'priority').unmatched[mainCase]).join(' → '),
  counts:series.map(s=>s.supported).join(' → '),rates:series.map(s=>pct(s.coverage)).join(' → '),
  before:result(1000,'priority','original').supported,
  unknown:fmt(model.fallback.total-heat.parks_records), rated:audit.source_counts.hvi_regions,
  missing:audit.missing_population_regions.join(', '),cross:audit.cross_city_regions.join(', '),
  raw:fmt(audit.source_counts.street_records),dnp:fmt(audit.status_counts['Empty - DNP']),
  same:fmt(study.coordinates.same),different:fmt(study.coordinates.different),
  increase:fmt(model.fallback.total-model.original.total),
  gapAreas:order5.filter(i=>plan.unmatched[i]>0).length,
  qTargets:rules.map(k=>fixed(1000,k).target[queens]).join(', '),
  qP:model.fallback_dpr.count[queens],qO:model.dpr_only.count[queens],
  matched5:heat.hvi5_reallocated,moved4:heat.hvi4_reallocated,
  totalMoved:fmt(heat.total_reallocated),h5original:fmt(model.original.high_sites),
  extra:study.bronx['10456'].most_repeated_fallback_pair.count
};
document.querySelectorAll('[data-v]').forEach(el=>{
  if(values[el.dataset.v]==null)throw Error(el.dataset.v);
  el.textContent=values[el.dataset.v];
});
function stack(parts){
  return '<div class="stack">'+parts.map((n,i)=>n?`<span class="s${i}" style="width:${100*n/sum(parts)}%">${fmt(n)}</span>`:'').join('')+'</div>'
}
function legend(labels){
  return '<div class="keys">'+labels.map((v,i)=>`<span><i class="s${i}"></i>${v}</span>`).join('')+'</div>'
}
// Axis for the ranking panels and the HVI 5 breakdown.
function axis(max,steps,title){
  const labels=Array.from({length:steps+1},(_,i)=>`<span>${fmt(i*max/steps)}</span>`);
  return `<div class="measure"><div class="ticks">${labels.join('')}</div>${title?`<div>${title}</div>`:''}</div>`
}
function compare(){
  // Each track represents the full plan. Only targets in this panel get a color.
  function panel(title,matchedField,targetField){
    const bars=base.map((s,i)=>{
      const matched=s[matchedField],target=s[targetField];
      const name=s.strategy==='priority'?'Heat first':ruleNames[i];
      return `<div class="trade-row" role="img" aria-label="${name}, ${title}, ${fmt(matched)} of ${fmt(target)} targets covered by local Parks records">
        <span>${name}</span>
        <div class="trade-track">
          <i class="covered" style="width:${100*matched/s.budget}%"></i>
          <i class="gap" style="width:${100*(target-matched)/s.budget}%"></i>
        </div>
        <b>${fmt(matched)} / ${fmt(target)}</b>
      </div>`
    }).join('');
    return `<div class="trade-panel"><div class="trade-head">${title}</div>${bars}</div>`
  }
  return panel('Highest heat vulnerability (HVI 5)','hvi5_supported','hvi5_target')+
    panel(`All ${codes.length} study areas`,'supported','target')+
    `<div class="trade-key">
      <span><i class="covered"></i>Covered by local Parks records</span>
      <span><i class="gap"></i>Target lacking a local Parks record</span>
    </div>`
}
const phone=matchMedia('(max-width: 740px)');
function lines(){
  const compact=phone.matches && document.body.id==='top';
  const colors=['#0069a5','#67508a','#ae480d'];
  const names=['Population','Listed spaces','Heat priority'];
  const [left,right,width,height,top,bottom]=compact?[65,249,360,330,34,268]:[143,814,1090,372,35,299];
  const x=n=>left+(right-left)*(n-budgets[0])/(budgets.at(-1)-budgets[0]),y=v=>bottom-(bottom-top)*v;
  const start=compact?42:96;
  const grid=[0,.25,.5,.75,1].map(v=>`<path d="M${start} ${y(v)}H${right+8}"/><text x="${start-6}" y="${y(v)+(compact?4:7)}" text-anchor="end">${pct(v,0)}</text>`).join('');
  const ticks=budgets.map(n=>`<path d="M${x(n)} ${top}V${bottom}"/><text x="${x(n)}" y="${bottom+(compact?21:28)}" text-anchor="middle">${fmt(n)}</text>`).join('');
  const mark=['<circle r="6.5"/>','<rect x="-6" y="-6" width="12" height="12"/>','<path d="M0 -8L8 6L-8 6Z"/>'];
  const yTitle=compact?'x="4" y="14"':'transform="translate(21 165) rotate(-90)" text-anchor="middle"';
  return `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Share of local targets matched citywide by plan size">
  <g class="grid">${grid}${ticks}</g>
  <path d="M${start} ${top}V${bottom}H${right+8}" fill="none" stroke="#657273"/>
  <text x="${(left+right)/2}" y="${height-11}" text-anchor="middle">Plan size (slots)</text>
  <text ${yTitle}>Match rate</text>
  ${rules.map((k,i)=>{
    const points=budgets.map(n=>result(n,k));
    const last=y(points.at(-1).coverage);
    const labelY=last+[-10,10,0][i];
    const end=compact?261:860;
    return `<g fill="${colors[i]}"><polyline fill="none" stroke="${colors[i]}" stroke-width="${compact?2:3.2}" points="${points.map(s=>[x(s.budget),y(s.coverage)].join(',')).join(' ')}"/>
    ${points.map((s,j)=>`<g transform="translate(${x(s.budget)} ${y(s.coverage)})">
       <g transform="scale(${compact ? 0.62 : 1})">${mark[i]}</g>
       ${j<points.length-1?`<text class="point-label" x="0" y="${i===0?(compact?-8:-12):(compact?18:26)}" text-anchor="middle" font-weight="600">${pct(s.coverage)}</text>`:''}</g>`).join('')}
    <path d="M${right+(compact?5:12)} ${last}L${end-(compact?2:8)} ${labelY}" stroke="${colors[i]}" stroke-width="1.5"/>
    <text x="${end}" y="${labelY+(compact?0:7)}">${names[i]}</text>
    <text x="${compact?end:1080}" y="${labelY+(compact?15:7)}" text-anchor="${compact?'start':'end'}" font-weight="600">${pct(points.at(-1).coverage)}</text></g>`
  }).join('')}</svg>`
}
function ranking(){
  const mid=Math.ceil(order5.length/2);
  const max=Math.max(10,Math.ceil(plan.unmatched[mainCase]/10)*10);
  return [order5.slice(0,mid),order5.slice(mid)].map(ids=>{
    const rows=ids.map(i=>`<div class="gaprow ${i===mainCase?'accent':''}"><span>${codes[i]}</span><div><i style="width:${100*plan.unmatched[i]/max}%"></i></div><b>${plan.unmatched[i]}</b></div>`).join('');
    return `<div class="rank-panel"><div class="rank-head">ZCTA ${axis(max,max/10,'')}</div>
      <div class="frame" style="--step:${1000/max}%">${rows}</div></div>`
  }).join('')
}
// Cleveland dot plots use the same ordered HVI axis and two location methods.
// The second plot shows only a narrow percentage range, using position, not bar length.
function tierDots(id,missing){
  const rows=[5,4,3,2,1].map(tier=>['original','fallback'].map(method=>{
    const row=study.composition.find(d=>d.hvi===tier&&d.method===method);
    return missing?100*(row.broad-row.parks)/row.broad:10000*row.broad/row.population;
  }));
  const min=missing?97.5:0,step=missing ? 0.5 : 50,steps=missing?5:4;
  const x=v=>123+602*(v-min)/(step*steps);
  const unit=missing?'Unknown or blank jurisdiction (% of broad records)':'Broad records per 10,000 residents';
  const ticks=Array.from({length:steps+1},(_,i)=>{
    const n=min+step*i;
    return `<path d="M${x(n)} 36V245"/><text text-anchor="middle" x="${x(n)}" y="267">${n}${missing?'%':''}</text>`
  }).join('');
  const body=rows.map(([a,b],i)=>`<g transform="translate(0 ${56+i*42})">
    <text x="16" y="6">HVI ${5-i}</text>
    <path d="M123 0H725" stroke="#dde3e4"/>
    <circle cx="${x(a)}" cy="-6" r="5.5" class="original"/>
    <path transform="translate(${x(b)} 6)" d="M0 -7L7 0L0 7L-7 0Z" class="fallback"/>
    <text class="original" x="867" y="6" text-anchor="end">${missing?a.toFixed(2)+'%':a.toFixed(1)}</text>
    <text class="fallback" x="1030" y="6" text-anchor="end">${missing?b.toFixed(2)+'%':b.toFixed(1)}</text></g>`).join('');
  document.querySelector(id).innerHTML=`<svg viewBox="0 0 1060 320" role="img" aria-label="${unit} by HVI and coordinate method">
    <g class="grid">${ticks}</g>${body}
    <text x="867" y="22" text-anchor="end" class="original">● Original</text>
    <text x="1030" y="22" text-anchor="end" class="fallback">◆ Fallback</text>
    <text x="424" y="302" text-anchor="middle">${unit}</text></svg>`
}
document.querySelector('#trade').innerHTML=compare();
function drawTrend(){document.querySelector('#trend').innerHTML=lines()}
drawTrend();
phone.addEventListener('change',drawTrend);
document.querySelector('#ranking').innerHTML=ranking();
