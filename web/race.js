'use strict';
const el = id => document.getElementById(id);
const selectors = [el('first'), el('second')];
const slider = el('lap');
const colors = ['#52edc8', '#ff966c'];
let timer;
function pause(){
  clearInterval(timer);
  timer = null;
  el('play').textContent = +slider.value === +slider.max ? '▶ Replay' : '▶ Play';
}
function chart(pair, lap){
  const splits = pair.flatMap(d => d.laps.map(row => row[1]));
  const lo = Math.floor(Math.min(...splits)/5)*5;
  const hi = Math.ceil(Math.max(...splits)/5)*5;
  const x = i => 47 + i*631/56;
  const y = t => 217 - (t-lo)*197/(hi-lo);
  let svg = '';
  for(let t=lo;t<=hi;t+=5){
    svg += `<path stroke="#334151" d="M47 ${y(t)}H678"/><text x="0" y="${y(t)+6}" fill="#bac8d7">${t}</text>`;
  }
  for(const n of [1,10,20,30,40,50,57]){
    svg += `<text text-anchor="middle" x="${x(n-1)}" y="245" fill="#bac8d7">${n}</text>`;
  }
  svg += `<path stroke="#68778c" stroke-dasharray="4 4" d="M${x(lap-1)} 12V217"/>`;
  pair.forEach((driver,k)=>{
    const rows = driver.laps.slice(0,lap);
    const points = rows.map((r,i)=>[x(i),y(r[1])]).join(' ');
    svg += `<polyline points="${points}" stroke="${colors[k]}" stroke-width="3" fill="none"/>`;
    rows.forEach((row,i)=>{
      if(row[3] || i===lap-1) svg += `<circle cx="${x(i)}" cy="${y(row[1])}" r="5" stroke-width="3" stroke="${colors[k]}" fill="${row[3]?'#131c27':colors[k]}"/>`;
    });
  });
  el('chart').innerHTML = svg;
}
function setup({drivers,standings}){
  const codes = Object.keys(drivers);
  selectors.forEach((select,k)=>{
    for(const code of codes) select.add(new Option(drivers[code].name,code));
    select.value = ['VER','HAM'][k];
    select.onchange = ()=>{ pause(); draw(); };
  });
  function draw(){
    const chosen = selectors.map(s=>s.value);
    const pair = chosen.map(code=>drivers[code]);
    slider.max = Math.min(...pair.map(d=>d.laps.length));
    const lap = +slider.value;
    el('current').textContent = lap+' / '+slider.max;
    el('at').textContent = 'LAP '+lap;
    el('stints').replaceChildren();
    pair.forEach(({laps,team},k)=>{
      for(const option of selectors[k].options) option.disabled = option.value===chosen[1-k];
      const rows = laps.slice(0,lap);
      const last = rows.at(-1);
      el(k?'right':'left').textContent = `${chosen[k]} · P${last[0]} · ${last[1].toFixed(3)} s`;
      const stops = rows.flatMap((r,i)=>r[3]?[i+1]:[]);
      const ends = stops.at(-1)===lap ? stops : [...stops,lap];
      const bars = ends.map((end,i)=>{
        const length = end-(ends[i-1]||0);
        return `<span style="flex:${length}"><b>${length}</b></span>`;
      }).join('');
      el('stints').insertAdjacentHTML('beforeend',`<div style="color:${colors[k]}">${chosen[k]} · ${team} · ${stops.length?'Laps '+stops.join(', '):'No stops yet'}<div class="track">${bars}</div></div>`);
    });
    const delta = pair[1].laps[lap-1][2]-pair[0].laps[lap-1][2];
    el('gap').textContent = delta ? chosen[delta>0?0:1]+' ahead by '+Math.abs(delta).toFixed(3)+' s' : 'Level';
    el('note').textContent = 'Gap includes pit stops. Replay ends at the last shared lap ('+slider.max+').';
    chart(pair,lap);
    const row = c=>drivers[c].laps[lap-1];
    el('order').innerHTML = codes.filter(row).sort((a,b)=>row(a)[0]-row(b)[0]).map(c=>
      `<div class="standing" style="color:${colors[chosen.indexOf(c)]||'inherit'}"><small>${String(row(c)[0]).padStart(2,'0')}</small><span>${drivers[c].name}</span><b>${row(c)[1].toFixed(3)} s</b></div>`).join('');
    if(!timer || lap===+slider.max) pause();
  }
  slider.oninput = ()=>{pause();draw();};
  el('play').onclick = ()=>{
    if(timer) return pause();
    if(slider.value===slider.max) slider.value=1;
    el('play').textContent='Ⅱ Pause';
    timer=setInterval(()=>{slider.stepUp();draw();},500);
    draw();
  };
  el('points').innerHTML=standings.map(([name,pts])=>
    `<div class="standing" style="--pct:${100*pts/standings[0][1]}%"><span>${name}</span><b>${pts} pts</b></div>`).join('');
  const stages = {
    '01  Jolpica':'The bundled JSON contains 2024 Grand Prix and sprint results plus Bahrain lap times and pit stops for 20 drivers.',
    '02  dbt':'SQL models flatten the JSON, convert times to seconds and join pit entries to laps by season, round, driver and lap number.',
    '03  DuckDB':'A window function adds each driver’s lap times. Subtracting two clocks on the same lap gives their gap. A regression test checks the 50.324 s difference between Verstappen and Hamilton on lap 57.',
    '04  Netlify':'A Python export writes the timing rows and championship points to JSON. The browser renders this snapshot locally, so replay never needs a running database.'
  };
  for(const [name,detail] of Object.entries(stages)){
    const button=document.createElement('button');
    button.textContent=name;
    button.onclick=()=>{
      for(const b of el('stages').children) b.setAttribute('aria-pressed',b===button);
      el('detail').textContent=detail;
    };
    el('stages').append(button);
  }
  el('stages').firstChild.click();
  const tabs=document.querySelectorAll('[data-page]');
  for(const tab of tabs) tab.onclick=()=>{
    pause();
    for(const b of tabs){
      b.setAttribute('aria-pressed',b===tab);
      el(b.dataset.page).hidden=b!==tab;
    }
  };
  draw();
  tabs[0].click();
  el('status').hidden=true;
}
fetch('./race.json').then(r=>r.json()).then(setup).catch(err=>{
  console.error(err);
  el('status').textContent='Timing data unavailable. Reload to try again.';
});
