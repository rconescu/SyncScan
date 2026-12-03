'use strict';
let state, page = 'Home', running = false, busy = false, preview, layoutIndex = 0, editingPid='rpm', gaugeEditorOpen=false;
const histories = {rpm:[],speed:[],coolant:[],voltage:[]};
const unitOptions = {rpm:['rpm'],speed:['km/h','mph'],coolant:['°C','°F'],voltage:['V']};
const displayValue = (value,unit) => unit==='mph'?value/1.609344:unit==='°F'?value*1.8+32:value;
const sourceValue = (value,unit) => unit==='mph'?value*1.609344:unit==='°F'?(value-32)/1.8:value;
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
  const sensors=state.sensors, value=(key,digits=0)=>sensors.available?(Number.isFinite(sensors[key])?Number(sensors[key]).toFixed(digits):'—'):'—';
  return heading('Vehicle overview','Everything you need, at a glance.','<span class="status-pill">Synthetic reference vehicle</span>')+(state.target_context?`<div class="card"><p class="eyebrow">IMPORTED SYSTEM CONTEXT</p><p>${escapeHTML(state.target_context.vehicle)} · ${escapeHTML(state.target_context.system.release)} · ${escapeHTML(state.target_context.system.architecture)}</p><p class="subtle">${escapeHTML(state.target_context.scope)}</p></div>`:'')+`
  <div class="overview"><div class="card vehicle-card"><p class="eyebrow">REFERENCE PROFILE / SIMULATED</p><h3>${escapeHTML(state.profile.split(' · ')[0])}</h3><p class="subtle">Authored development fixture · no real VIN</p><div class="vehicle-line"><span>Deterministic simulator</span><span>${state.conditions.stationary?'PARKED':'DRIVING'}</span></div></div>
  <div class="stats"><div class="card stat"><div class="value">${value('voltage',1)} <span class="unit">V</span></div><div class="label">Battery voltage</div></div><div class="card stat"><div class="value">${sensors.available?state.modules.length:'—'} <span class="unit">/ ${state.modules.length}</span></div><div class="label">Synthetic modules</div></div><div class="card stat"><div class="value">${state.dtcs.length} <span class="unit">fixture</span></div><div class="label">Fault code example</div></div><div class="card stat"><div class="value">${state.journal.length}</div><div class="label">Simulated changes</div></div></div></div>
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
  return heading('Services','Find the procedure. Understand the prerequisites.')+`<div class="toolbar"><input id="service-search" placeholder="Search procedures" aria-label="Search services"></div><div class="service-grid">${state.services.map(s=>`<article class="card service" data-service="${escapeHTML(s.title.toLowerCase())}"><h3>${escapeHTML(s.title)}</h3><p>${escapeHTML(s.module)}</p><span class="unavailable">Unavailable · procedure and applicability unvalidated</span></article>`).join('')}</div><p class="subtle">This is a framework inventory. No executable routine is inferred from a service name.</p><div class="card"><h3>Virtual indicator check</h3><p>Synthetic ECU procedure only. No vehicle service or CAN command is executed.</p><button id="simulate-service"${state.production_application.service.phase>=0&&state.production_application.service.phase<3?' disabled':''}>Start Synthetic Procedure</button><p>Completed ${state.production_application.service.completed} of 3 activities · ${state.production_application.service.result===1?'Verified simulation result':state.production_application.service.result===-1?'Failed simulation prerequisites':'Advance simulation ticks to progress'}</p></div>`;
}
function diagnostics() {
  return heading('Diagnostics','Observed fixture data and documented descriptions.','<a href="/api/report" download="SyncScan-simulation-report.json">Export report ↗</a>')+`
  ${!state.sensors.available?`<div class="card fault"><p>${escapeHTML(state.sensors.reason)}. No current diagnostic observations are available. Restore the parked scenario to reconnect.</p></div>`:state.dtcs.map(d=>`<article class="card fault"><span class="fault-code">${escapeHTML(d.code)}</span><div><h3>${escapeHTML(d.description)}</h3><p>${escapeHTML(d.module)} · ${escapeHTML(d.status)}</p><p>${escapeHTML(d.cause)}. This fixture is not a repair diagnosis.</p></div></article>`).join('')}
  <div class="module-list">${state.modules.map(m=>`<div class="module"><strong>${escapeHTML(m.name)}</strong><small>${escapeHTML(m.id)} · ${m.available?'Fixture response':'Unavailable'}</small><small>${escapeHTML(m.network)}</small></div>`).join('')}</div><p class="subtle">Illustrative topology only. Native APIM and original OBDLink MX diagnostic access remain independently unqualified. Clearing faults and module self-tests are unavailable.</p>`;
}
function gauge(pid) {
  const config=state.layouts[layoutIndex].gauges[pid], unit=config.unit;
  const value=state.sensors.available&&Number.isFinite(state.sensors[pid])?displayValue(state.sensors[pid],unit):null;
  const fraction=v=>Math.max(0,Math.min(1,(v-config.min)/(config.max-config.min)));
  const proportion=value===null?0:fraction(value);
  const values=histories[pid].map(v=>displayValue(v,unit));
  const trend=values.length?values:(value===null?[]:[value]);
  const points=trend.map((v,i)=>`${10+i*110/Math.max(1,trend.length-1)},${94-fraction(v)*70}`).join(' ');
  const warning=value!==null&&((config.warning_low!==null&&value<=config.warning_low)||(config.warning_high!==null&&value>=config.warning_high));
  const color=warning?'#BC6E13':config.color, reading=value===null?'—':Number(value).toFixed(pid==='voltage'?1:0);
  const text=`<text x="65" y="52" text-anchor="middle" class="reading">${reading}</text><text x="65" y="68" text-anchor="middle" class="unit-label">${escapeHTML(unit)}</text>`;
  let drawing;
  if(config.style==='horizontal-bar') drawing=`<rect x="8" y="78" width="114" height="12" rx="6" fill="#c7d5df"/><rect x="8" y="78" width="${proportion*114}" height="12" rx="6" fill="${color}"/>${text}`;
  else if(config.style==='vertical-bar') drawing=`<rect x="108" y="10" width="14" height="80" rx="5" fill="#c7d5df"/><rect x="108" y="${90-proportion*80}" width="14" height="${proportion*80}" rx="5" fill="${color}"/>${text}`;
  else if(config.style==='line') drawing=`<polyline class="custom-history" stroke="${color}" points="${points}"/>${text}`;
  else if(config.style==='digital') drawing=text;
  else drawing=`<path class="track" d="M 17 64 A 48 48 0 1 1 113 64" pathLength="100"/><path class="custom-fill" stroke="${color}" d="M 17 64 A 48 48 0 1 1 113 64" pathLength="100" stroke-dasharray="${proportion*100} 100"/>${text}`;
  const extrema=trend.length?`Min ${Math.min(...trend).toFixed(1)} · Peak ${Math.max(...trend).toFixed(1)}`:'No samples';
  return `<article class="card gauge span-${config.size}${warning?' warning':''}" data-gauge="${pid}" data-style="${config.style}"><h3>${escapeHTML(config.title)}</h3><svg viewBox="0 0 130 100" aria-label="${escapeHTML(config.title)}: ${reading} ${escapeHTML(unit)}">${drawing}</svg><div class="gauge-extrema">${warning?'Warning threshold · ':''}${extrema}</div></article>`;
}
function gaugeEditor(layout) {
  if(!layout.pids.includes(editingPid))editingPid=layout.pids[0];
  const g=layout.gauges[editingPid];
  return `<details id="gauge-editor"${gaugeEditorOpen?' open':''}><summary>Edit this dashboard</summary><fieldset class="gauge-editor"${state.editing_allowed?'':' disabled'}><label>Gauge<select id="edit-pid" aria-label="Edit gauge">${layout.pids.map(p=>`<option value="${p}"${p===editingPid?' selected':''}>${escapeHTML(layout.gauges[p].title)}</option>`).join('')}</select></label><label>Title<input id="gauge-title" aria-label="Gauge title" maxlength="32" value="${escapeHTML(g.title)}"></label><label>Display<select id="gauge-style" aria-label="Gauge display">${['analog','digital','horizontal-bar','vertical-bar','line'].map(s=>`<option${s===g.style?' selected':''}>${s}</option>`).join('')}</select></label><label>Units<select id="gauge-unit" data-previous="${escapeHTML(g.unit)}" aria-label="Gauge units">${unitOptions[editingPid].map(u=>`<option${u===g.unit?' selected':''}>${u}</option>`).join('')}</select></label><label>Minimum<input id="gauge-min" aria-label="Gauge minimum" type="number" step="any" value="${g.min}"></label><label>Maximum<input id="gauge-max" aria-label="Gauge maximum" type="number" step="any" value="${g.max}"></label><label>Low warning<input id="gauge-low" aria-label="Low warning threshold" type="number" step="any" value="${g.warning_low??''}" placeholder="Off"></label><label>High warning<input id="gauge-high" aria-label="High warning threshold" type="number" step="any" value="${g.warning_high??''}" placeholder="Off"></label><label>Color<input id="gauge-color" aria-label="Gauge color" type="color" value="${g.color}"></label><label>Width<select id="gauge-size" aria-label="Gauge width">${[1,2,4].map(s=>`<option value="${s}"${g.size===s?' selected':''}>${s} column${s>1?'s':''}</option>`).join('')}</select></label><button id="move-gauge-left"${layout.pids.indexOf(editingPid)===0?' disabled':''}>Move left</button><button id="move-gauge-right"${layout.pids.indexOf(editingPid)===layout.pids.length-1?' disabled':''}>Move right</button><button id="save-gauge">Save gauge</button></fieldset></details>`;
}
function gauges() {
  layoutIndex=Math.min(layoutIndex,state.layouts.length-1);
  const layout=state.layouts[layoutIndex];
  return heading('Gauges','Your live dashboard · simulated vehicle data.','<button id="fullscreen">Full screen</button>')+`
  <div class="toolbar"><select id="dashboard" aria-label="Saved dashboard">${state.layouts.map((l,i)=>`<option value="${i}"${i===layoutIndex?' selected':''}>${escapeHTML(l.name)}</option>`).join('')}</select><span class="subtle">${state.sensors.available?'2 Hz maximum · simulator only':escapeHTML(state.sensors.reason)} · ${state.editing_allowed?'Parked':'Editing locked while driving'}</span></div>
  <div class="gauge-grid">${layout.pids.map(gauge).join('')}</div><div class="history-label">Trend: last 60 sampled ticks. No physical PID polling is performed.</div>
  ${gaugeEditor(layout)}
  <div class="dashboard-editor"><input id="layout-name" placeholder="Dashboard name" maxlength="32" aria-label="Dashboard name"${state.editing_allowed?'':' disabled'}><select id="layout-preset" aria-label="Dashboard layout"${state.editing_allowed?'':' disabled'}><option value="all">Four gauges</option><option value="engine">Engine and temperature</option><option value="road">Speed and voltage</option></select><button id="save-layout"${state.editing_allowed?'':' disabled'}>Save new page</button></div>`;
}
function renderPage() {
  const editor=$('gauge-editor');if(editor)gaugeEditorOpen=editor.open;
  $('page').innerHTML=({Home:home,Configuration:configuration,Services:services,Diagnostics:diagnostics,Gauges:gauges}[page])();
  document.querySelectorAll('nav button').forEach(button=>button.setAttribute('aria-current',button.dataset.page===page?'page':'false'));
}
function navigate(name) { if(!state.production_application.menus.includes(name))return; page=name;renderPage();$('page').scrollTop=0; api('menu',{name}).catch(error=>notify(error.message,true)); }
async function handleAction(action) {
  try { await action(); }
  catch(error) { notify(error.message,true); }
}
document.addEventListener('click',event=>{
  const button=event.target.closest('button');if(!button)return;
  if(button.dataset.page)return navigate(button.dataset.page);
  if(button.dataset.go)return navigate(button.dataset.go);
  handleAction(async()=>{
    if(button.id==='simulate-service') {await api('service',{id:'virtual-indicator-check',authorized:true});await refresh();}
    if(button.id==='theme') {const night=document.querySelector('.display').classList.toggle('night');localStorage.setItem('syncscan-theme',night?'night':'day');}
    if(button.id==='step') {await api('step',{count:1});await sample();}
    if(button.id==='play') {running=!running;button.textContent=running?'Pause':'Run';await refresh(false);}
    if(button.id==='new-recording') {running=false;$('play').textContent='Run';await api('recording/reset',{});Object.values(histories).forEach(h=>h.length=0);await refresh();notify('New simulation timeline started. Configuration history is retained.');}
    if(button.id==='backup') {await api('backup',{});await refresh();notify('Verified simulator backup saved. You can now preview a change.');}
    if(button.id==='reconcile') {await api('reconcile',{});await refresh();notify('Read-back reconciliation complete. No transaction was retried.');}
    if(button.id==='fullscreen') {document.querySelector('.display').classList.toggle('fullscreen');}
    if(button.id==='save-gauge'||button.id==='move-gauge-left'||button.id==='move-gauge-right') {
      const layouts=structuredClone(state.layouts), layout=layouts[layoutIndex];
      if(button.id==='save-gauge') {
        const number=id=>{if($(id).value==='')throw new Error('Minimum and maximum are required');return Number($(id).value);};
        layout.gauges[editingPid]={title:$('gauge-title').value,unit:$('gauge-unit').value,style:$('gauge-style').value,min:number('gauge-min'),max:number('gauge-max'),color:$('gauge-color').value,size:Number($('gauge-size').value),warning_low:$('gauge-low').value===''?null:Number($('gauge-low').value),warning_high:$('gauge-high').value===''?null:Number($('gauge-high').value)};
      } else {
        const index=layout.pids.indexOf(editingPid), next=index+(button.id==='move-gauge-left'?-1:1);
        [layout.pids[index],layout.pids[next]]=[layout.pids[next],layout.pids[index]];
      }
      await api('layouts',{layouts});await refresh();notify('Dashboard changes saved on this Mac.');
    }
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
  if(target.id==='edit-pid') {editingPid=target.value;renderPage();}
  if(target.id==='gauge-unit') {
    const previous=target.dataset.previous;
    for(const id of ['gauge-min','gauge-max','gauge-low','gauge-high'])if($(id).value!=='')$(id).value=Number(displayValue(sourceValue(Number($(id).value),previous),target.value).toFixed(3));
    target.dataset.previous=target.value;
  }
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
document.addEventListener('toggle',event=>{
  if(event.target===$('gauge-editor')) {
    gaugeEditorOpen=event.target.open;
    if(gaugeEditorOpen){running=false;$('play').textContent='Run';$('clock').textContent='Tick '+state.tick+' · paused for dashboard editing';}
  }
},true);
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
  if(state.sensors.available) Object.keys(histories).forEach(key=>{if(Number.isFinite(state.sensors[key])){histories[key].push(state.sensors[key]);if(histories[key].length>60)histories[key].shift();}else histories[key]=[];});
  if(page==='Home'||page==='Gauges'||page==='Services')renderPage();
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
