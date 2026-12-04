// Host UI regression tests. Install host-only tooling with:
// npm install --prefix var/ui-test-tools @playwright/test@1.65.2
// var/ui-test-tools/node_modules/.bin/playwright install chromium
// node tests/ui.cjs
const { chromium } = require('../var/ui-test-tools/node_modules/playwright');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname,'..');
const port = 18765;
// Isolated in-memory state: browser tests cannot overwrite the user's simulator.
const server = spawn('python3',['-c',`import sys; sys.path.insert(0,'tools'); from syncscan.server import create_server; from syncscan.model import Simulator; create_server(${port},Simulator()).serve_forever()`],{cwd:root,stdio:['ignore','pipe','pipe']});
let browser, apimServer, page;
const checks=[];
const check=(name)=>{checks.push(name);console.log('PASS '+name);};
const origin=`http://127.0.0.1:${port}`;
// Match real user interaction: wait until asynchronous state replacement finishes.
async function settled(){await page.waitForFunction(()=>!document.querySelector('.bench')?.inert);}
async function ready(){for(let i=0;i<100;i++){try{const r=await fetch(origin+'/api/state');if(r.ok)return;}catch{}await new Promise(r=>setTimeout(r,100));}throw Error('Simulator did not start');}
(async()=>{
  try{
    await ready();
    browser=await chromium.launch({headless:true});
    page=await browser.newPage({viewport:{width:1280,height:1000},deviceScaleFactor:1});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.goto(origin);
    await page.getByRole('heading',{name:'Vehicle overview'}).waitFor();
    const viewport=await page.locator('.display').boundingBox();
    assert.equal(viewport.width,800);assert.equal(viewport.height,480);
    check('800 × 480 viewport and explicit simulation status');
    for(const name of ['Configuration','Services','Diagnostics','Gauges','Radio Enhancements','Home']){
      await page.locator('nav').getByRole('button',{name,exact:true}).click(); await settled();
      assert.equal(await page.locator('nav button[aria-current=page]').count(),1);
      assert.ok(await page.locator('#page h2').textContent());
      assert.equal(await page.locator('#page').evaluate(e=>e.scrollWidth>e.clientWidth),false);
      const smallTargets=await page.locator('.display button,.display input,.display select,.display a,.display summary').evaluateAll(elements=>elements.filter(e=>e.getClientRects().length).filter(e=>{const r=e.getBoundingClientRect();return r.width<44||r.height<44;}).map(e=>e.getAttribute('aria-label')||e.textContent));
      assert.deepEqual(smallTargets,[],name+' has undersized touch targets');
    }
    check('All six primary menus load without horizontal overflow');
    check('Visible touchscreen controls are at least 44 × 44 pixels');
    await page.getByLabel('Switch day and night theme').click(); await settled();
    assert.ok(await page.locator('.display.night').count());
    await page.reload();await page.getByRole('heading',{name:'Vehicle overview'}).waitFor();
    assert.ok(await page.locator('.display.night').count());
    await page.getByLabel('Switch day and night theme').click(); await settled();
    check('Theme switching persists across page reload');
    await page.locator('nav').getByRole('button',{name:'Configuration',exact:true}).click(); await settled();
    await page.getByLabel('Search configuration').fill('courtesy'); await settled();
    assert.equal(await page.locator('tbody tr:visible').count(),1);
    await page.getByLabel('Search configuration').fill(''); await settled();
    await page.getByLabel('Welcome lighting',{exact:true}).uncheck(); await settled();
    await page.locator('#notice.error').waitFor();
    assert.match(await page.locator('#notice').textContent(),/backup/i);
    await page.getByRole('button',{name:'Create backup',exact:true}).click(); await settled();
    await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('backup saved'));
    await page.getByLabel('Welcome lighting',{exact:true}).uncheck(); await settled();
    await page.locator('dialog[open]').waitFor();
    await page.getByRole('button',{name:'Apply simulated change',exact:true}).click(); await settled();
    await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('verified by read-back'));
    assert.equal(await page.getByLabel('Welcome lighting',{exact:true}).isChecked(),false);
    check('Search, mandatory backup, scoped preview and verified simulated change');
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('driving'); await settled();
    await page.getByRole('heading',{name:'Gauges',exact:true}).waitFor();
    assert.equal(await page.getByLabel('Welcome lighting',{exact:true}).count(),0);
    await page.locator('nav').getByRole('button',{name:'Gauges',exact:true}).click(); await settled();
    assert.equal(await page.getByRole('button',{name:'Save new page'}).isEnabled(),false);
    check('Driving locks configuration and dashboard editing');
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('parked'); await settled();
    await page.waitForFunction(()=>!document.querySelector('#save-layout').disabled);
    await page.getByLabel('Dashboard name',{exact:true}).fill('Road'); await settled();
    await page.getByLabel('Dashboard layout',{exact:true}).selectOption('road'); await settled();
    await page.getByRole('button',{name:'Save new page'}).click(); await settled();
    await page.waitForFunction(()=>document.querySelectorAll('#dashboard option').length===2);
    assert.equal(await page.locator('.gauge').count(),2);
    await page.locator('#gauge-editor > summary').click(); await settled();
    await page.getByLabel('Edit gauge',{exact:true}).selectOption('speed'); await settled();
    await page.getByLabel('Gauge title',{exact:true}).fill('Road speed'); await settled();
    await page.getByLabel('Gauge units',{exact:true}).selectOption('mph'); await settled();
    await page.getByLabel('Gauge maximum',{exact:true}).fill('120'); await settled();
    await page.getByLabel('High warning threshold',{exact:true}).fill('20'); await settled();
    await page.getByLabel('Gauge display',{exact:true}).selectOption('digital'); await settled();
    await page.getByRole('button',{name:'Save gauge',exact:true}).click(); await settled();
    await page.waitForFunction(()=>document.querySelector('[data-gauge="speed"]').dataset.style==='digital');
    assert.match(await page.locator('[data-gauge="speed"]').textContent(),/Road speed/);
    assert.match(await page.locator('[data-gauge="speed"]').textContent(),/mph/);
    for(const style of ['vertical-bar','line','analog','horizontal-bar']){
      await page.getByLabel('Gauge display',{exact:true}).selectOption(style); await settled();
      await page.getByRole('button',{name:'Save gauge',exact:true}).click(); await settled();
      await page.waitForFunction(style=>document.querySelector('[data-gauge="speed"]').dataset.style===style,style);
    }
    check('Five gauge display types, custom titles, ranges and imperial units');
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('driving'); await settled();
    await page.waitForFunction(()=>document.querySelector('[data-gauge="speed"]').classList.contains('warning'));
    assert.equal(await page.getByRole('button',{name:'Save gauge',exact:true}).isEnabled(),false);
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('parked'); await settled();
    await page.waitForFunction(()=>!document.querySelector('#save-gauge').disabled&&!document.querySelector('#save-gauge').closest('fieldset').disabled);
    await page.getByRole('button',{name:'Move right',exact:true}).click(); await settled();
    await page.waitForFunction(()=>document.querySelector('.gauge').dataset.gauge==='voltage');
    await page.locator('#gauge-editor > summary').click(); await settled();
    check('Warning thresholds, gauge ordering and editing restrictions');
    await page.getByRole('button',{name:'Full screen',exact:true}).click(); await settled();
    assert.equal(await page.locator('.display.fullscreen').count(),1);
    await page.getByRole('button',{name:'Full screen',exact:true}).click(); await settled();
    check('Saved dashboard pages and full-screen dashboard');
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('disconnect'); await settled();
    await page.waitForFunction(()=>document.querySelector('#connection').textContent.includes('DISCONNECTED'));
    assert.match(await page.locator('.gauge-grid').textContent(),/—/);
    check('Disconnected data is visibly unavailable');
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('interrupted-write'); await settled();
    await page.locator('nav').getByRole('button',{name:'Configuration',exact:true}).click(); await settled();
    await page.getByRole('button',{name:'Create backup',exact:true}).click(); await settled();
    await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('backup saved'));
    await page.getByLabel('Welcome lighting',{exact:true}).check(); await settled();
    await page.locator('dialog[open]').waitFor();
    await page.getByRole('button',{name:'Apply simulated change',exact:true}).click(); await settled();
    await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('Transaction unknown'));
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('parked'); await settled();
    await page.locator('nav').getByRole('button',{name:'Configuration',exact:true}).click(); await settled();
    await page.getByRole('button',{name:'Read back / reconcile'}).click(); await settled();
    await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('reconciliation complete'));
    check('Interrupted writes remain unknown until explicit read-back reconciliation');
    await page.getByLabel('Reference fixture',{exact:true}).selectOption('sim-explorer-2017'); await settled();
    await page.locator('nav').getByRole('button',{name:'Home',exact:true}).click(); await settled();
    await page.getByRole('heading',{name:'2017 Ford Explorer Sport'}).waitFor();
    check('Both reference profiles remain explicitly synthetic');
    await page.getByLabel('Reference fixture',{exact:true}).selectOption('sim-f150-2016'); await settled();
    await page.getByRole('heading',{name:'2016 Ford F-150'}).waitFor();
    await page.locator('nav').getByRole('button',{name:'Services',exact:true}).click(); await settled();
    await page.getByRole('button',{name:'Start Synthetic Procedure',exact:true}).click(); await settled();
    await page.waitForFunction(()=>document.querySelector('#simulate-service').disabled);
    for(let i=0;i<3;i++) {
      await page.getByRole('button',{name:'Advance 1 tick',exact:true}).click(); await settled();
      await page.waitForFunction((tick)=>document.querySelector('#clock').textContent.startsWith('Tick '+tick+' '),i+1);
    }
    await page.locator('nav').getByRole('button',{name:'Home',exact:true}).click(); await settled();
    await page.locator('nav').getByRole('button',{name:'Services',exact:true}).click(); await settled();
    await page.getByText(/Verified simulation result/).waitFor();
    check('Synthetic service advances and verifies in the shared production engine');
    await page.getByLabel('Reference fixture',{exact:true}).selectOption('sim-lincoln-generic'); await settled();
    await page.locator('nav').getByRole('button',{name:'Configuration',exact:true}).click(); await settled();
    await page.getByLabel('Welcome lighting',{exact:true}).waitFor();
    await page.waitForFunction(()=>document.querySelectorAll('[data-feature]').length===1);
    assert.equal(await page.getByLabel('Courtesy light time',{exact:true}).count(),0);
    await page.locator('nav').getByRole('button',{name:'Gauges',exact:true}).click(); await settled();
    await page.getByLabel('Saved dashboard',{exact:true}).selectOption('0'); await settled();
    assert.match(await page.locator('[data-gauge="coolant"]').textContent(),/—/);
    check('Definition-selected Lincoln fixture hides unsupported configuration and PID values');
    await page.getByLabel('Reference fixture',{exact:true}).selectOption('sim-f150-2016'); await settled();
    await page.locator('nav').getByRole('button',{name:'Home',exact:true}).click(); await settled();
    await page.locator('nav').getByRole('button',{name:'Radio Enhancements',exact:true}).click(); await settled();
    await page.getByLabel('Audio hardware fixture',{exact:true}).selectOption('3'); await settled();
    await page.getByLabel('Band 1 gain',{exact:true}).waitFor();
    assert.equal(await page.locator('[data-gain]').count(),3);
    await page.getByLabel('Band 1 gain',{exact:true}).fill('2'); await settled();
    page.once('dialog',d=>d.accept());
    await page.getByRole('button',{name:'Preview and Apply Fixture Equalizer',exact:true}).click(); await settled();
    await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('equalizer verified'));
    await page.getByRole('button',{name:'Change History and Recovery',exact:true}).click(); await settled();
    await page.getByRole('heading',{name:'Change History and Recovery',exact:true}).waitFor();
    await page.getByLabel('Search change history',{exact:true}).fill('audio'); await settled();
    assert.ok(await page.locator('.change-event:visible').count()>0);
    check('Radio capability-selected bands execute shared audio policy and durable history');
    await page.getByRole('button',{name:'Storage Manager',exact:true}).click(); await settled();
    await page.getByLabel('Storage failure scenario',{exact:true}).selectOption('full-images'); await settled();
    await page.waitForFunction(()=>document.querySelector('#page').textContent.includes('Installation blocked'));
    await page.getByRole('button',{name:'Test Isolated Installation',exact:true}).click(); await settled();
    await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('Peak partition budget refused'));
    await page.getByLabel('Storage failure scenario',{exact:true}).selectOption('normal'); await settled();
    await page.getByRole('button',{name:'Test Isolated Installation',exact:true}).click(); await settled();
    await page.waitForFunction(()=>document.querySelector('#page pre').textContent.includes('completed'));
    await page.getByRole('button',{name:'Test Independent Recovery',exact:true}).click(); await settled();
    assert.match(await page.locator('#notice').textContent(),/Isolated fixture operation verified/);
    assert.equal(await page.locator('#notice.error').count(),0);
    await page.getByLabel('Storage failure scenario',{exact:true}).selectOption('interrupted-replacement'); await settled();
    await page.getByRole('button',{name:'Test Isolated Installation',exact:true}).click(); await settled();
    assert.match(await page.locator('#notice.error').textContent(),/requires recovery/);
    await page.getByRole('button',{name:'Test Independent Recovery',exact:true}).click(); await settled();
    assert.match(await page.locator('#notice').textContent(),/Isolated fixture operation verified/);
    assert.equal(await page.locator('#notice.error').count(),0);
    check('Storage Manager refuses full partition and runs isolated recovery through shared transaction policy');
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('reverse'); await settled();
    await page.getByRole('heading',{name:'Factory interface has priority',exact:true}).waitFor();
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('driving'); await settled();
    await page.getByRole('heading',{name:'Gauges',exact:true}).waitFor();
    const direct=await page.evaluate(async()=>{
      const post=async(path,body)=>fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json','X-SyncScan':'simulator'},body:JSON.stringify(body)});
      const r=await post('audio/hardware',{bands:5});
      await post('warning',{id:1,active:true});
      return r.status;
    });
    assert.equal(direct,400);
    await page.reload();
    await page.getByRole('button',{name:/Vehicle warning detected/}).waitFor();
    await page.getByRole('button',{name:/Vehicle warning detected/}).click(); await settled();
    await page.getByRole('button',{name:/Vehicle warning detected/}).waitFor({state:'hidden'});
    await page.getByRole('heading',{name:'Gauges',exact:true}).waitFor();
    check('Drive dashboard, reverse-camera yield, direct backend audio lockout and dismiss-only warning');
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('parked'); await settled();
    await page.locator('nav').getByRole('button',{name:'Home',exact:true}).click(); await settled();
    fs.mkdirSync(path.join(root,'var/qa'),{recursive:true});
    await page.locator('.display').screenshot({path:path.join(root,'var/qa/home.png')});
    await page.locator('nav').getByRole('button',{name:'Gauges',exact:true}).click(); await settled();
    await page.locator('.display').screenshot({path:path.join(root,'var/qa/gauges.png')});
    assert.deepEqual(errors,[]);
    check('No browser JavaScript errors');
    await page.locator('nav').getByRole('button',{name:'Home',exact:true}).click(); await settled();
    await page.getByRole('button',{name:'Ford Knowledge',exact:true}).click(); await settled();
    await page.getByRole('heading',{name:'Ford Knowledge',exact:true}).waitFor();
    assert.ok((await page.locator('#page').textContent()).includes('307 normalized definitions'));
    const research=await page.evaluate(()=>fetch('/api/knowledge').then(r=>r.json()));
    assert.equal(research.definitions.length,325);
    const telemetry=await page.evaluate(()=>fetch('/api/state').then(r=>r.json()));
    assert.deepEqual(telemetry.knowledge.definitions,[]);
    check('Shared source-attributed knowledge catalog stays research-only');
    apimServer=spawn('python3',['-c',`import sys;sys.path.insert(0,'tools');from syncscan.server import create_server;from syncscan.apim_simulation import APIMSimulator;create_server(18766,APIMSimulator(environment='stock')).serve_forever()`],{cwd:root,stdio:['ignore','pipe','pipe']});
    for(let i=0;i<100;i++){try{if((await fetch('http://127.0.0.1:18766/api/state')).ok)break;}catch{}await new Promise(r=>setTimeout(r,100));}
    await page.goto('http://127.0.0.1:18766');
    await page.getByRole('heading',{name:'Vehicle overview'}).waitFor();
    const apim=await page.evaluate(()=>fetch('/api/state').then(r=>r.json()));
    assert.equal(apim.apim_only,true);assert.equal(apim.modules.length,0);assert.equal(apim.production_application.provider_exchanges,0);
    for(const name of ['Configuration','Services','Diagnostics','Gauges','Radio Enhancements','Home']){
      await page.locator('nav').getByRole('button',{name,exact:true}).click(); await settled();
      await page.waitForFunction(name=>document.querySelector('nav button[aria-current="page"]')?.dataset.page===name,name);
      assert.ok(await page.locator('#page h2').textContent());
    }
    await page.getByRole('button',{name:'Storage Manager',exact:true}).click(); await settled();
    await page.getByRole('heading',{name:'Storage Manager',exact:true}).waitFor();
    assert.equal(await page.getByRole('button',{name:'Test Isolated Installation'}).isDisabled(),true);
    assert.match(await page.locator('#page').textContent(),/Installation testing requires the Homebrew model/);
    assert.match(await page.locator('#page').textContent(),/Synthetic test capacity and reserve policy/);
    const stockDirect=await page.evaluate(()=>fetch('/api/assurance/execute',{method:'POST',headers:{'Content-Type':'application/json','X-SyncScan':'simulator'},body:JSON.stringify({operation:'install'})}).then(r=>r.status));
    assert.equal(stockDirect,400);
    assert.deepEqual(errors,[]);
    check('APIM-only UI excludes external ECUs and denies stock homebrew installation');

    fs.writeFileSync(path.join(root,'var/qa/ui-results.json'),JSON.stringify({schema_version:1,kind:'host-ui-results',browser:browser.version(),checks,hardware_validated:false},null,2)+'\n');
    console.log(`${checks.length} browser checks passed`);
  }catch(e){
    if(page){try{fs.mkdirSync(path.join(root,'var/qa'),{recursive:true});fs.writeFileSync(path.join(root,'var/qa/ui-failure.json'),JSON.stringify(await page.evaluate(async()=>({notice:document.querySelector('#notice')?.textContent,inert:document.querySelector('.bench')?.inert,state:await fetch('/api/state').then(r=>r.json())})),null,2));}catch{}}
    console.error(e);process.exitCode=1;
  }
  finally{if(browser)await browser.close();if(apimServer)apimServer.kill('SIGTERM');server.kill('SIGTERM');}
})();
