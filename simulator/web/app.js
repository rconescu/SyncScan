'use strict';
let state, page = 'Home', running = false, busy = false, preview, layoutIndex = 0;
const histories = {rpm:[],speed:[],coolant:[],voltage:[]};
const labels = {rpm:'Engine speed',speed:'Vehicle speed',coolant:'Coolant temperature',voltage:'Battery voltage'};
const units = {rpm:'rpm',speed:'km/h',coolant:'°C',voltage:'V'};
const maximums = {rpm:6000,speed:180,coolant:140,voltage:16};
const $ = id => document.getElementById(id);
const escapeHTML = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pretty = value => typeof value === 'boolean' ? (value ? 'On' : 'Off') : String(value);
function notify(text, error=false) { $('notice').textContent = text; $('notice').classList.toggle('error',error); }
async function api(path, body) {
  const options = body === undefined ? {} : {method:'POST',headers:{'Content-Type':'application/json','X-SyncScan':'simulator'},body:JSON.stringify(body)};
  const response = await fetch('/api/'+path,options);
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Simulator request failed');
  return result;
}
async function refresh(render=true) {
  state = await api('state');
  $('connection').textContent = state.conditions.connected ? 'SIMULATED · '+(state.sensors.available?'CONNECTED':'NO DATA') : 'SIMULATED · DISCONNECTED';
  $('clock').textContent = 'Tick '+state.tick+' · '+(running?'running at 2 Hz':'paused');
  $('scenario').value = state.scenario;
  $('profile').value = state.profile_id;
  if (render) renderPage();
}
function heading(title,subtitle,extra='') { return `<div class="page-heading"><div><h2>${title}</h2><p>${subtitle}</p></div>${extra}</div>`; }
function home() {
  const sensors=state.sensors, value=(key,digits=0)=>sensors.available?Number(sensors[key]).toFixed(digits):'—';
  return heading('Vehicle overview','Everything you need, at a glance.','<span class="status-pill">Synthetic reference vehicle</span>')+`
  <div class="overview"><div class="card vehicle-card"><p class="eyebrow">REFERENCE PROFILE / SIMULATED</p><h3>${escapeHTML(state.profile.split(' · ')[0])}</h3><p class="subtle">Authored development fixture · no real VIN</p><div class="vehicle-line"><span>Deterministic simulator</span><span>${state.conditions.stationary?'PARKED':'DRIVING'}</span></div></div>
  <div class="stats"><div class="card stat"><div class="value">${value('voltage',1)} <span class="unit">V</span></div><div class="label">Battery voltage</div></div><div class="card stat"><div class="value">${sensors.available?'3':'—'} <span class="unit">/ 3</span></div><div class="label">Synthetic modules</div></div><div class="card stat"><div class="value">1 <span class="unit">fixture</span></div><div class="label">Fault code example</div></div><div class="card stat"><div class="value">${state.journal.length}</div><div class="label">Simulated changes</div></div></div></div>
  <div class="quick-links">${[['Configuration','Explore recognized features'],['Services','Check procedure availability'],['Diagnostics','Review synthetic faults'],['Gauges','Open your dashboard']].map(([name,sub])=>`<button data-go="${name}">${name}<small>${sub}</small></button>`).join('')}</div>`;
}
function configuration() {
  return heading('Configuration','SIM-BCM · synthetic definitions · firmware SIM-1',`<span class="subtle">Revision ${state.revision}</span>`)+`
  <div class="toolbar"><input id="feature-search" placeholder="Search features or categories" aria-label="Search configuration"><button id="backup">Create backup</button><button id="reconcile">Read back / reconcile</button></div>
  <table><thead><tr><th>Feature</th><th>Fixture baseline</th><th>Current</th><th>Change</th></tr></thead><tbody>${state.definitions.map(d=>`<tr data-feature="${escapeHTML((d.title+' '+d.category).toLowerCase())}"><td><span class="feature-title">${escapeHTML(d.title)}</span><span class="feature-category">${d.category}${state.factory[d.id]!==state.config[d.id]?' · <span class="difference">Changed from fixture baseline</span>':''}</span></td><td>${escapeHTML(pretty(state.factory[d.id]))}</td><td>${escapeHTML(pretty(state.config[d.id]))}</td><td>${featureEditor(d)}</td></tr>`).join('')}</tbody></table>
  <p class="subtle">${state.backups.length} verified simulator backup(s). A fresh backup and an explicit preview are required for every change. Live As-Built writes are unavailable.</p>`;
}
function featureEditor(d) {
  const disabled = !state.editing_allowed?' disabled':'';
  if (d.type==='boolean') return `<input type="checkbox" data-change="${d.id}" aria-label="${d.title}"${state.config[d.id]?' checked':''}${disabled}>`;
  if (d.type==='enum') return `<select data-change="${d.id}" aria-label="${d.title}"${disabled}>${d.values.map(v=>`<option${state.config[d.id]===v?' selected':''}>${v}</option>`).join('')}</select>`;
  return `<input type="number" min="${d.min}" max="${d.max}" value="${state.config[d.id]}" data-change="${d.id}" aria-label="${d.title}"${disabled}>`;
}
function services() {
  return heading('Services','Find the procedure. Understand the prerequisites.')+`<div class="toolbar"><input id="service-search" placeholder="Search procedures" aria-label="Search services"></div><div class="service-grid">${state.services.map(s=>`<article class="card service" data-service="${escapeHTML(s.title.toLowerCase())}"><h3>${escapeHTML(s.title)}</h3><p>${escapeHTML(s.module)}</p><span class="unavailable">Unavailable · procedure and applicability unvalidated</span></article>`).join('')}</div><p class="subtle">This is a framework inventory. No executable routine is inferred from a service name.</p>`;
}
function diagnostics() {
  return heading('Diagnostics','Observed fixture data and documented descriptions.','<a href="/api/report" download="SyncScan-simulation-report.json">Export report ↗</a>')+`
  ${!state.sensors.available?`<div class="card fault"><p>${escapeHTML(state.sensors.reason)}. No current diagnostic observations are available. Restore the parked scenario to reconnect.</p></div>`:`<article class="card fault"><span class="fault-code">P0128</span><div><h3>Coolant thermostat temperature below regulating temperature</h3><p>SIM-PCM · synthetic current code</p><p>Cause not determined. This fixture is not a repair diagnosis.</p></div></article>`}
  <div class="module-list">${state.modules.map(m=>`<div class="module"><strong>${escapeHTML(m.name)}</strong><small>${escapeHTML(m.id)} · ${m.available?'Fixture response':'Unavailable'}</small><small>${escapeHTML(m.network)}</small></div>`).join('')}</div><p class="subtle">Illustrative topology only. Native APIM and original OBDLink MX diagnostic access remain independently unqualified. Clearing faults and module self-tests are unavailable.</p>`;
}
function gauge(pid) {
  const value=state.sensors.available?state.sensors[pid]:null;
  const proportion=value===null?0:Math.max(0,Math.min(1,value/maximums[pid]));
  const points=histories[pid].map((v,i)=>`${10+i*110/Math.max(1,histories[pid].length-1)},${94-Math.max(0,Math.min(1,v/maximums[pid]))*16}`).join(' ');
  return `<article class="card gauge"><h3>${labels[pid]}</h3><svg viewBox="0 0 130 100" aria-label="${labels[pid]}: ${value===null?'unavailable':value+' '+units[pid]}"><path class="track" d="M 17 64 A 48 48 0 1 1 113 64" pathLength="100"/><path class="fill" d="M 17 64 A 48 48 0 1 1 113 64" pathLength="100" stroke-dasharray="${proportion*100} 100"/><text x="65" y="52" text-anchor="middle" class="reading">${value===null?'—':Number(value).toFixed(pid==='voltage'?1:0)}</text><text x="65" y="68" text-anchor="middle" class="unit-label">${units[pid]}</text><polyline class="history" points="${points}"/></svg></article>`;
}
function gauges() {
  layoutIndex=Math.min(layoutIndex,state.layouts.length-1);
  const layout=state.layouts[layoutIndex];
  return heading('Gauges','Your live dashboard · simulated vehicle data.','<button id="fullscreen">Full screen</button>')+`
  <div class="toolbar"><select id="dashboard" aria-label="Saved dashboard">${state.layouts.map((l,i)=>`<option value="${i}"${i===layoutIndex?' selected':''}>${escapeHTML(l.name)}</option>`).join('')}</select><span class="subtle">${state.sensors.available?'2 Hz maximum · simulator only':escapeHTML(state.sensors.reason)} · ${state.editing_allowed?'Parked':'Editing locked while driving'}</span></div>
  <div class="gauge-grid">${layout.pids.map(gauge).join('')}</div><div class="history-label">Trend: last 60 sampled ticks. No physical PID polling is performed.</div>
  <div class="dashboard-editor"><input id="layout-name" placeholder="Dashboard name" maxlength="32" aria-label="Dashboard name"${state.editing_allowed?'':' disabled'}><select id="layout-preset" aria-label="Dashboard layout"${state.editing_allowed?'':' disabled'}><option value="all">Four gauges</option><option value="engine">Engine and temperature</option><option value="road">Speed and voltage</option></select><button id="save-layout"${state.editing_allowed?'':' disabled'}>Save new page</button></div>`;
}
function renderPage() {
  $('page').innerHTML=({Home:home,Configuration:configuration,Services:services,Diagnostics:diagnostics,Gauges:gauges}[page])();
  document.querySelectorAll('nav button').forEach(button=>button.setAttribute('aria-current',button.dataset.page===page?'page':'false'));
}
function navigate(name) { page=name;renderPage();$('page').scrollTop=0; }
async function handleAction(action) {
  try { await action(); }
  catch(error) { notify(error.message,true); }
}
document.addEventListener('click',event=>{
  const button=event.target.closest('button');if(!button)return;
  if(button.dataset.page)return navigate(button.dataset.page);
  if(button.dataset.go)return navigate(button.dataset.go);
  handleAction(async()=>{
    if(button.id==='theme') {const night=document.querySelector('.display').classList.toggle('night');localStorage.setItem('syncscan-theme',night?'night':'day');}
    if(button.id==='step') {await api('step',{count:1});await sample();}
    if(button.id==='play') {running=!running;button.textContent=running?'Pause':'Run';await refresh(false);}
    if(button.id==='new-recording') {running=false;$('play').textContent='Run';await api('recording/reset',{});Object.values(histories).forEach(h=>h.length=0);await refresh();notify('New simulation timeline started. Configuration history is retained.');}
    if(button.id==='backup') {await api('backup',{});await refresh();notify('Verified simulator backup saved. You can now preview a change.');}
    if(button.id==='reconcile') {await api('reconcile',{});await refresh();notify('Read-back reconciliation complete. No transaction was retried.');}
    if(button.id==='fullscreen') {document.querySelector('.display').classList.toggle('fullscreen');}
    if(button.id==='save-layout') {
      const presets={all:['rpm','speed','coolant','voltage'],engine:['rpm','coolant'],road:['speed','voltage']};
      await api('layouts',{layouts:[...state.layouts,{name:$('layout-name').value.trim(),pids:presets[$('layout-preset').value]}]});
      layoutIndex=state.layouts.length;await refresh();notify('Dashboard page saved on this Mac.');
    }
  });
});
document.addEventListener('input',event=>{
  if(event.target.id==='feature-search') document.querySelectorAll('[data-feature]').forEach(row=>row.hidden=!row.dataset.feature.includes(event.target.value.toLowerCase()));
  if(event.target.id==='service-search') document.querySelectorAll('[data-service]').forEach(row=>row.hidden=!row.dataset.service.includes(event.target.value.toLowerCase()));
});
document.addEventListener('change',event=>handleAction(async()=>{
  const target=event.target;
  if(target.id==='scenario') {await api('scenario',{name:target.value});Object.values(histories).forEach(h=>h.length=0);await refresh();}
  if(target.id==='profile') {await api('profile',{id:target.value});Object.values(histories).forEach(h=>h.length=0);await refresh();}
  if(target.id==='dashboard') {layoutIndex=Number(target.value);renderPage();}
  if(target.id==='replay') {
    const file=target.files[0];if(!file)return;if(file.size>262144)throw new Error('Recording exceeds 256 KiB');
    await api('replay',{recording:JSON.parse(await file.text())});Object.values(histories).forEach(h=>h.length=0);await refresh();notify('Simulation event recording replayed.');
  }
  if(target.dataset.change) {
    const d=state.definitions.find(d=>d.id===target.dataset.change);
    const value=d.type==='boolean'?target.checked:d.type==='number'?Number(target.value):target.value;
    try {
      preview=await api('prepare',{changes:{[d.id]:value}});
      $('preview').innerHTML=`<div class="preview-row"><strong>${escapeHTML(d.title)}</strong><p>${escapeHTML(pretty(state.config[d.id]))} → ${escapeHTML(pretty(value))}</p><small>SIM-BCM · SIM-1 · backup ${preview.preview.backup_id}</small></div>`;
      $('confirmation').showModal();
    } finally {renderPage();}
  }
}));
$('confirmation').addEventListener('close',()=>handleAction(async()=>{
  if($('confirmation').returnValue==='confirm' && preview) {
    const tx=await api('commit',{token:preview.token,authorized:true});
    await refresh();
    notify(tx.status==='verified'?'Simulated change verified by read-back.':'Transaction '+tx.status+'. Reconnect and reconcile; no automatic retry.',tx.status!=='verified');
  }
  preview=undefined;
}));
async function sample() {
  await refresh(false);
  if(state.sensors.available) Object.keys(histories).forEach(key=>{histories[key].push(state.sensors[key]);if(histories[key].length>60)histories[key].shift();});
  if(page==='Home'||page==='Gauges')renderPage();
}
setInterval(()=>handleAction(async()=>{
  if(!running||busy||$('confirmation').open)return;
  busy=true;try{await api('step',{count:1});await sample();}catch(error){running=false;$('play').textContent='Run';throw error;}finally{busy=false;}
}),500);
handleAction(async()=>{
  if(localStorage.getItem('syncscan-theme')==='night')document.querySelector('.display').classList.add('night');
  await refresh(false);
  $('scenario').innerHTML=state.scenarios.map(s=>`<option value="${s}">${s.split('-').map(w=>w[0].toUpperCase()+w.slice(1)).join(' ')}</option>`).join('');
  $('profile').innerHTML=state.profiles.map(p=>`<option value="${escapeHTML(p.id)}">${escapeHTML(p.name)}</option>`).join('');
  $('profile').value=state.profile_id;
  $('scenario').value=state.scenario;renderPage();
});
