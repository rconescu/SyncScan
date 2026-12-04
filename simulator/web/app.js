'use strict';
let knowledgeDetails, state, page = 'Home', running = false, busy = false, preview, layoutIndex = 0, editingPid='rpm', gaugeEditorOpen=false;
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
  const production=state.production_application;
  if(production.vehicle_state.surface!==0)page='Gauges';
  const warning=production.warnings.filter(w=>w.active&&!w.dismissed&&w.notified!==false).sort((a,b)=>b.priority-a.priority)[0];
  $('warning-notice').innerHTML=warning?`<button data-dismiss-warning="${warning.id}">Vehicle warning detected. Park safely to view diagnostic information. Dismiss</button>`:'';
  if (render) renderPage();
}
function heading(title,subtitle,extra='') { return `<div class="page-heading"><div><h2>${title}</h2><p>${subtitle}</p></div>${extra}</div>`; }
function secondaryLinks(){return '<div class="toolbar"><button data-view="History">Change History and Recovery</button><button data-view="Storage">Storage Manager</button><button data-view="Knowledge">Ford Knowledge</button></div>';}
function home() {
  const sensors=state.sensors, value=(key,digits=0)=>sensors.available?(Number.isFinite(sensors[key])?Number(sensors[key]).toFixed(digits):'—'):'—';
  return secondaryLinks()+heading('Vehicle overview','Everything you need, at a glance.','<span class="status-pill">Synthetic reference vehicle</span>')+(state.target_context?`<div class="card"><p class="eyebrow">IMPORTED SYSTEM CONTEXT</p><p>${escapeHTML(state.target_context.vehicle)} · ${escapeHTML(state.target_context.system.release || "QNX version not reported")} · ${escapeHTML(state.target_context.system.architecture || "Processor not reported")}</p><p class="subtle">${escapeHTML(state.target_context.scope)}</p></div>`:'')+`
  <div class="overview"><div class="card vehicle-card"><p class="eyebrow">REFERENCE PROFILE / SIMULATED</p><h3>${escapeHTML(state.profile.split(' · ')[0])}</h3><p class="subtle">Authored development fixture · no real VIN</p><div class="vehicle-line"><span>Deterministic simulator</span><span>${state.conditions.stationary?'PARKED':'DRIVING'}</span></div></div>
  <div class="stats"><div class="card stat"><div class="value">${value('voltage',1)} <span class="unit">V</span></div><div class="label">Battery voltage</div></div><div class="card stat"><div class="value">${sensors.available?state.modules.length:'—'} <span class="unit">/ ${state.modules.length}</span></div><div class="label">Synthetic modules</div></div><div class="card stat"><div class="value">${state.dtcs.length} <span class="unit">fixture</span></div><div class="label">Fault code example</div></div><div class="card stat"><div class="value">${state.journal.length}</div><div class="label">Simulated changes</div></div></div></div>
  <div class="quick-links">${[['Configuration','Explore recognized features'],['Services','Check procedure availability'],['Diagnostics','Review synthetic faults'],['Gauges','Open your dashboard']].map(([name,sub])=>`<button data-go="${name}">${name}<small>${sub}</small></button>`).join('')}</div>`;
}
function configuration() {
  if(state.apim_only)return secondaryLinks()+heading('APIM configuration','No physical configuration imported. Vehicle module configuration is excluded in APIM-only mode.');
  return secondaryLinks()+ heading('Configuration','SIM-BCM · synthetic definitions · firmware SIM-1',`<span class="subtle">Revision ${state.revision}</span>`)+`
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
  if(state.apim_only)return heading('APIM-only contracts','External module service procedures are intentionally excluded. Use Storage Manager for isolated application lifecycle tests.');
  return heading('Services','Find the procedure. Understand the prerequisites.')+`<div class="toolbar"><input id="service-search" placeholder="Search procedures" aria-label="Search services"></div><div class="service-grid">${state.services.map(s=>`<article class="card service" data-service="${escapeHTML(s.title.toLowerCase())}"><h3>${escapeHTML(s.title)}</h3><p>${escapeHTML(s.module)}</p><span class="unavailable">Unavailable · procedure and applicability unvalidated</span></article>`).join('')}</div><p class="subtle">This is a framework inventory. No executable routine is inferred from a service name.</p><div class="card"><h3>Virtual indicator check</h3><p>Synthetic ECU procedure only. No vehicle service or CAN command is executed.</p><button id="simulate-service"${state.production_application.service.phase>=0&&state.production_application.service.phase<3?' disabled':''}>Start Synthetic Procedure</button><p>Completed ${state.production_application.service.completed} of 3 activities · ${state.production_application.service.result===1?'Verified simulation result':state.production_application.service.result===-1?'Failed simulation prerequisites':'Advance simulation ticks to progress'}</p></div>`;
}
function diagnostics() {
  if(state.apim_only)return heading('APIM-only diagnostics','No PCM, BCM, ABS or transmission model is required or queried. Factory process and radio interfaces remain unqualified.')+'<p>Shared production engine is running. No QNX or FMods binary is executed.</p>';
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
  if(state.apim_only)return heading('APIM-only presentation','External ECU telemetry is intentionally absent. Synthetic power/ignition only; radio and storage contracts can be tested.');
  layoutIndex=Math.min(layoutIndex,state.layouts.length-1);
  const layout=state.layouts[layoutIndex];
  return heading('Gauges','Your live dashboard · simulated vehicle data.','<button id="fullscreen">Full screen</button>')+`
  <div class="toolbar"><select id="dashboard" aria-label="Saved dashboard">${state.layouts.map((l,i)=>`<option value="${i}"${i===layoutIndex?' selected':''}>${escapeHTML(l.name)}</option>`).join('')}</select><span class="subtle">${state.sensors.available?'2 Hz maximum · simulator only':escapeHTML(state.sensors.reason)} · ${state.editing_allowed?'Parked':'Editing locked while driving'}</span></div>
  <div class="gauge-grid">${layout.pids.map(gauge).join('')}</div><div class="history-label">Trend: last 60 sampled ticks. No physical PID polling is performed.</div>
  ${gaugeEditor(layout)}
  <div class="dashboard-editor"><input id="layout-name" placeholder="Dashboard name" maxlength="32" aria-label="Dashboard name"${state.editing_allowed?'':' disabled'}><select id="layout-preset" aria-label="Dashboard layout"${state.editing_allowed?'':' disabled'}><option value="all">Four gauges</option><option value="engine">Engine and temperature</option><option value="road">Speed and voltage</option></select><button id="save-layout"${state.editing_allowed?'':' disabled'}>Save new page</button></div>`;
}
function knowledgeExplorer(){
 const k=knowledgeDetails||state.knowledge;
 return secondaryLinks()+heading('Ford Knowledge','Source-attributed research; no imported definition registers a physical executor.')+`<p>${k.statistics.unique_normalized_definitions} normalized definitions · ${k.statistics.research_notes} separate research notes · ${k.statistics.hardware_qualified} hardware qualified</p>${k.definitions.map(d=>`<article class="card"><h3>${escapeHTML(d.title)}</h3><p>${escapeHTML(d.kind)} · ${escapeHTML(d.effective_state||d.validation.state)}</p><p>Physical execution unavailable. ${escapeHTML(d.availability||'Requires exact hardware and firmware evidence.')}</p></article>`).join('')}`;
}
function storageManager(){
  const rig=state.assurance;
  const stockRestricted=state.apim_only && state.environment==='stock';
  return secondaryLinks()+heading('Storage Manager',rig.capacity_origin==='saved Ford scan'?'Saved radio capacities · simulated reserves and operations':'Authored partitions · shared production policies · no physical cleanup')+`<div class="toolbar"><select id="assurance-scenario" aria-label="Storage failure scenario">${['normal','low-rwdata','full-images','usb-removed','active-log','obsolete-log','interrupted-cleanup','extraction-full','storage-exhaustion','interrupted-replacement','readback','reboot','startup','factory-interface','dependency','new-dtc'].map(n=>`<option${n===rig.scenario?' selected':''}>${n}</option>`).join('')}</select></div><div class="module-list">${rig.partitions.map(p=>`<article class="card"><h3>${escapeHTML(p.mount)}</h3><p>${p.capacity_source?'Saved radio capacity; test reserve policy':'Synthetic test capacity and reserve policy'}</p><p>${(p.available/1048576).toFixed(1)} MiB available / ${(p.total/1048576).toFixed(1)} MiB total</p><p>${p.budget.allowed?'Peak budget fits with reserves':'Installation blocked: peak budget or reserve unavailable'}</p></article>`).join('')}</div><p>${rig.capacity_origin==='saved Ford scan'?'Only user-data and system-image capacities come from the saved scan. Other capacities, writability and safety reserves remain test assumptions; physical installation and cleanup are unavailable.':'Navigation, voice and Gracenote are simulated installed resources. No factory package removal is enabled.'}</p><p>${stockRestricted?'Installation testing requires the Homebrew model. The Stock model preserves factory installation restrictions.':'Installation and recovery tests affect only isolated simulator files.'}</p><div class="toolbar"><button data-assurance="install"${state.editing_allowed && !stockRestricted?'':' disabled'}>Test Isolated Installation</button><button data-assurance="restore"${state.editing_allowed?'':' disabled'}>Test Independent Recovery</button><button data-assurance="cleanup"${state.editing_allowed?'':' disabled'}>Test Owned Temporary Cleanup</button></div><pre>${escapeHTML(JSON.stringify(rig.last_cleanup||rig.installation||{status:'No fixture operation yet'},null,2))}</pre>`;
}
function changeHistory(){
  const history=[...new Map([...state.change_history,...state.assurance.recovery_transactions].map(r=>[r.id,r])).values()].sort((a,b)=>b.timestamp-a.timestamp);
  return secondaryLinks()+heading('Change History and Recovery','Undo restores the recorded previous state; factory restoration is separate.')+`<div class="toolbar"><input id="history-search" aria-label="Search change history" placeholder="Search module, operation or outcome"></div>${history.map(r=>`<details class="card change-event" data-history="${escapeHTML((r.module+' '+r.operation+' '+r.state).toLowerCase())}"><summary>${escapeHTML(r.description)} · ${escapeHTML(r.module)} · ${escapeHTML(r.state)}</summary><p>${escapeHTML(new Date(r.timestamp*1000).toLocaleString())} · clock confidence: ${escapeHTML(r.clock_confidence)} · ${escapeHTML(r.reversibility)}</p><p>Before: ${escapeHTML(JSON.stringify(r.before))}</p><p>Intended: ${escapeHTML(JSON.stringify(r.intended))}</p><p>Verification: ${escapeHTML(JSON.stringify(r.verification))}</p>${r.undo_available?`<button data-undo="${r.id}"${state.editing_allowed?'':' disabled'}>Review and Undo Previous State</button>`:'<p>Automatic Undo unavailable; operation-specific recovery review required.</p>'}<details><summary>Advanced technical record</summary><pre>${escapeHTML(JSON.stringify(r,null,2))}</pre></details></details>`).join('')||'<p>No recorded changes.</p>'}`;
}
function radioEnhancements(){
  const audio=state.production_application.audio;
  return secondaryLinks()+heading('Radio Enhancements','Capabilities must match the actual amplifier and audio source.')+`<div class="card"><p>Physical APIM, ACM and DSP control interfaces are unqualified. Factory EQ presets are not a programmable equalizer.</p><label>Audio hardware fixture<select id="audio-hardware" aria-label="Audio hardware fixture"${state.editing_allowed?'':' disabled'}>${[[0,'Unqualified factory hardware'],[3,'Three-band graphic fixture · USB only'],[5,'Five-band parametric fixture · USB only']].map(([n,title])=>`<option value="${n}"${n===audio.bands?' selected':''}>${title}</option>`).join('')}</select></label></div>${audio.bands?`<div class="card"><p>USB fixture only. AM/FM, Bluetooth, CarPlay and Android Auto remain unavailable. Factory chimes, emergency, navigation and telephone audio are outside this fixture path.</p>${audio.gains.map((g,i)=>`<div class="audio-band"><label>Band ${i+1} frequency<input type="number" data-frequency="${i}" aria-label="Band ${i+1} frequency" min="20" max="20000" step="0.01" value="${audio.frequencies[i]}"${audio.bands===3||!state.editing_allowed?' disabled':''}></label><label>Gain dB<input type="number" data-gain="${i}" aria-label="Band ${i+1} gain" min="-6" max="6" step="0.5" value="${g}"${state.editing_allowed?'':' disabled'}></label><label>Q<input type="number" data-q="${i}" aria-label="Band ${i+1} Q" min="0.3" max="4" step="0.1" value="${audio.q[i]}"${audio.bands===3||!state.editing_allowed?' disabled':''}></label></div>`).join('')}<p>Summed positive boost is compensated conservatively with preamp attenuation. Settings are bounded again by the shared engine and journaled before application.</p><button id="audio-apply"${state.editing_allowed?'':' disabled'}>Preview and Apply Fixture Equalizer</button><button id="audio-flat"${state.editing_allowed?'':' disabled'}>Flat Fixture Response</button><div class="toolbar"><input id="audio-preset-name" aria-label="Audio preset name" maxlength="32" placeholder="Custom preset name"><button id="audio-preset-save"${state.editing_allowed?'':' disabled'}>Save Audio Preset</button><select id="audio-preset" aria-label="Saved audio preset">${Object.keys(state.audio_presets).map(n=>`<option>${escapeHTML(n)}</option>`).join('')}</select><button id="audio-preset-apply"${state.editing_allowed&&Object.keys(state.audio_presets).length?'':' disabled'}>Apply Audio Preset</button></div><p>Restore previous: use its transaction recovery record. Verified factory reset is unavailable until an actual baseline and adapter are qualified.</p></div>`:''}`;
}
function renderPage() {
  const editor=$('gauge-editor');if(editor)gaugeEditorOpen=editor.open;
  if(state.production_application.vehicle_state.surface===2){$('page').innerHTML=heading('Factory interface has priority','SyncScan yields to reverse camera, parking, calls, navigation, climate and emergency functions.')+'<p>This simulator models display release; it is not a factory camera implementation.</p>';return;}
  $('page').innerHTML=({Home:home,Configuration:configuration,Services:services,Diagnostics:diagnostics,Gauges:gauges,'Radio Enhancements':radioEnhancements,History:changeHistory,Storage:storageManager,Knowledge:knowledgeExplorer}[page]||home)();
  document.querySelectorAll('nav button').forEach(button=>button.setAttribute('aria-current',button.dataset.page===page?'page':'false'));
}
async function navigate(name) {return handleAction(async()=>{await api('menu',{name});await refresh(false);page=state.production_application.menu;renderPage();$('page').scrollTop=0;});}
let pendingInteractions=0;
let pendingControls=[];
async function handleAction(action,interactive=true) {
  // Keep a pending navigation/refresh from replacing controls being edited.
  // Telemetry sampling remains noninteractive; production backend safety is separate.
  if(interactive){
    if(pendingInteractions===0){pendingControls=Array.from(document.querySelectorAll('.bench button,.bench input,.bench select,.bench textarea'),element=>[element,element.disabled]);pendingControls.forEach(([element])=>element.disabled=true);}
    pendingInteractions++;document.querySelector('.bench').inert=true;
  }
  try { await action(); }
  catch(error) { notify(error.message,true); }
  finally {if(interactive){pendingInteractions--;if(pendingInteractions===0){pendingControls.forEach(([element,disabled])=>{if(element.isConnected)element.disabled=disabled;});pendingControls=[];}document.querySelector('.bench').inert=pendingInteractions>0;}}
}
document.addEventListener('click',event=>{
  const button=event.target.closest('button');if(!button)return;
  if(button.dataset.dismissWarning)return handleAction(async()=>{await api('warning/dismiss',{id:Number(button.dataset.dismissWarning)});await refresh();});
  if(button.dataset.view){if(!state.editing_allowed){notify('Verified Park is required to review this area.',true);return;}if(button.dataset.view==='Knowledge'){return handleAction(async()=>{knowledgeDetails=await api('knowledge');page='Knowledge';renderPage();});}page=button.dataset.view;renderPage();return;}
  if(button.dataset.page)return navigate(button.dataset.page);
  if(button.dataset.go)return navigate(button.dataset.go);
  handleAction(async()=>{
    if(button.dataset.undo){if(confirm('Restore only this transaction’s previous values? Intervening changes and identity are checked before execution.')){await api('undo',{id:button.dataset.undo});await refresh();}}
    if(button.dataset.assurance){
      const report=await api('assurance/execute',{operation:button.dataset.assurance});await refresh();
      const unresolved=report.recovery_transactions.some(r=>['executing','verifying','indeterminate','recovering'].includes(r.state));
      notify(unresolved?'Simulated operation requires recovery. Choose Test Independent Recovery before another mutation.':'Isolated fixture operation verified. No physical radio was modified.',unresolved);
    }
    if(button.id==='audio-preset-save'){await api('audio/preset/save',{name:$('audio-preset-name').value});await refresh();}
    if(button.id==='audio-preset-apply'){if(confirm('Apply this saved fixture preset? Previous settings will be journaled.')){await api('audio/preset/apply',{name:$('audio-preset').value});await refresh();}}
    if(button.id==='audio-apply'||button.id==='audio-flat'){
      const controls=state.production_application.audio;
      const frequencies=Array.from(document.querySelectorAll('[data-frequency]'),e=>Number(e.value));
      const gains=button.id==='audio-flat'?controls.gains.map(()=>0):Array.from(document.querySelectorAll('[data-gain]'),e=>Number(e.value));
      const q=Array.from(document.querySelectorAll('[data-q]'),e=>Number(e.value));
      const preamp=-gains.reduce((s,v)=>s+Math.max(0,v),0);
      if(confirm('Apply these simulated USB equalizer settings? A durable previous-state record will be saved first.')){await api('audio/apply',{frequencies,gains,q,preamp});await refresh();notify('Fixture equalizer verified by shared state readback. No physical audio changed.');}
    }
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
},['scenario','profile','replay'].includes(event.target.id)||Boolean(event.target.dataset.change)));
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
},false),500);
handleAction(async()=>{
  if(localStorage.getItem('syncscan-theme')==='night')document.querySelector('.display').classList.add('night');
  await refresh(false);
  $('scenario').innerHTML=state.scenarios.map(s=>`<option value="${s}">${s.split('-').map(w=>w[0].toUpperCase()+w.slice(1)).join(' ')}</option>`).join('');
  $('profile').innerHTML=state.profiles.map(p=>`<option value="${escapeHTML(p.id)}">${escapeHTML(p.name)}</option>`).join('');
  $('profile').value=state.profile_id;
  $('scenario').value=state.scenario;renderPage();
});

document.addEventListener('input',event=>{if(event.target.id==='history-search'){const text=event.target.value.toLowerCase();document.querySelectorAll('[data-history]').forEach(e=>e.hidden=!e.dataset.history.includes(text));}});
document.addEventListener('change',event=>{handleAction(async()=>{
 if(event.target.id==='assurance-scenario'){await api('assurance/scenario',{name:event.target.value});await refresh();}
 if(event.target.id==='audio-hardware'){await api('audio/hardware',{bands:Number(event.target.value)});await refresh();}
},['assurance-scenario','audio-hardware'].includes(event.target.id));});
