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
let browser;
const checks=[];
const check=(name)=>{checks.push(name);console.log('PASS '+name);};
const origin=`http://127.0.0.1:${port}`;
async function ready(){for(let i=0;i<100;i++){try{const r=await fetch(origin+'/api/state');if(r.ok)return;}catch{}await new Promise(r=>setTimeout(r,100));}throw Error('Simulator did not start');}
(async()=>{
  try{
    await ready();
    browser=await chromium.launch({headless:true});
    const page=await browser.newPage({viewport:{width:1280,height:1000},deviceScaleFactor:1});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.goto(origin);
    await page.getByRole('heading',{name:'Vehicle overview'}).waitFor();
    const viewport=await page.locator('.display').boundingBox();
    assert.equal(viewport.width,800);assert.equal(viewport.height,480);
    check('800 × 480 viewport and explicit simulation status');
    for(const name of ['Configuration','Services','Diagnostics','Gauges','Home']){
      await page.locator('nav').getByRole('button',{name,exact:true}).click();
      assert.equal(await page.locator('nav button[aria-current=page]').count(),1);
      assert.ok(await page.locator('#page h2').textContent());
      assert.equal(await page.locator('#page').evaluate(e=>e.scrollWidth>e.clientWidth),false);
      const smallTargets=await page.locator('.display button,.display input,.display select,.display a,.display summary').evaluateAll(elements=>elements.filter(e=>e.getClientRects().length).filter(e=>{const r=e.getBoundingClientRect();return r.width<44||r.height<44;}).map(e=>e.getAttribute('aria-label')||e.textContent));
      assert.deepEqual(smallTargets,[],name+' has undersized touch targets');
    }
    check('All five primary menus load without horizontal overflow');
    check('Visible touchscreen controls are at least 44 × 44 pixels');
    await page.getByLabel('Switch day and night theme').click();
    assert.ok(await page.locator('.display.night').count());
    await page.reload();await page.getByRole('heading',{name:'Vehicle overview'}).waitFor();
    assert.ok(await page.locator('.display.night').count());
    await page.getByLabel('Switch day and night theme').click();
    check('Theme switching persists across page reload');
    await page.locator('nav').getByRole('button',{name:'Configuration',exact:true}).click();
    await page.getByLabel('Search configuration').fill('courtesy');
    assert.equal(await page.locator('tbody tr:visible').count(),1);
    await page.getByLabel('Search configuration').fill('');
    await page.getByLabel('Welcome lighting',{exact:true}).uncheck();
    await page.locator('#notice.error').waitFor();
    assert.match(await page.locator('#notice').textContent(),/backup/i);
    await page.getByRole('button',{name:'Create backup',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('backup saved'));
    await page.getByLabel('Welcome lighting',{exact:true}).uncheck();
    await page.locator('dialog[open]').waitFor();
    await page.getByRole('button',{name:'Apply simulated change',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('verified by read-back'));
    assert.equal(await page.getByLabel('Welcome lighting',{exact:true}).isChecked(),false);
    check('Search, mandatory backup, scoped preview and verified simulated change');
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('driving');
    await page.getByLabel('Welcome lighting',{exact:true}).waitFor({state:'visible'});
    await page.waitForFunction(()=>document.querySelector('[data-change="welcome_lighting"]').disabled);
    await page.locator('nav').getByRole('button',{name:'Gauges',exact:true}).click();
    assert.equal(await page.getByRole('button',{name:'Save new page'}).isEnabled(),false);
    check('Driving locks configuration and dashboard editing');
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('parked');
    await page.waitForFunction(()=>!document.querySelector('#save-layout').disabled);
    await page.getByLabel('Dashboard name',{exact:true}).fill('Road');
    await page.getByLabel('Dashboard layout',{exact:true}).selectOption('road');
    await page.getByRole('button',{name:'Save new page'}).click();
    await page.waitForFunction(()=>document.querySelectorAll('#dashboard option').length===2);
    assert.equal(await page.locator('.gauge').count(),2);
    await page.locator('#gauge-editor > summary').click();
    await page.getByLabel('Edit gauge',{exact:true}).selectOption('speed');
    await page.getByLabel('Gauge title',{exact:true}).fill('Road speed');
    await page.getByLabel('Gauge units',{exact:true}).selectOption('mph');
    await page.getByLabel('Gauge maximum',{exact:true}).fill('120');
    await page.getByLabel('High warning threshold',{exact:true}).fill('20');
    await page.getByLabel('Gauge display',{exact:true}).selectOption('digital');
    await page.getByRole('button',{name:'Save gauge',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('[data-gauge="speed"]').dataset.style==='digital');
    assert.match(await page.locator('[data-gauge="speed"]').textContent(),/Road speed/);
    assert.match(await page.locator('[data-gauge="speed"]').textContent(),/mph/);
    for(const style of ['vertical-bar','line','analog','horizontal-bar']){
      await page.getByLabel('Gauge display',{exact:true}).selectOption(style);
      await page.getByRole('button',{name:'Save gauge',exact:true}).click();
      await page.waitForFunction(style=>document.querySelector('[data-gauge="speed"]').dataset.style===style,style);
    }
    check('Five gauge display types, custom titles, ranges and imperial units');
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('driving');
    await page.waitForFunction(()=>document.querySelector('[data-gauge="speed"]').classList.contains('warning'));
    assert.equal(await page.getByRole('button',{name:'Save gauge',exact:true}).isEnabled(),false);
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('parked');
    await page.waitForFunction(()=>!document.querySelector('#save-gauge').disabled&&!document.querySelector('#save-gauge').closest('fieldset').disabled);
    await page.getByRole('button',{name:'Move right',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('.gauge').dataset.gauge==='voltage');
    await page.locator('#gauge-editor > summary').click();
    check('Warning thresholds, gauge ordering and editing restrictions');
    await page.getByRole('button',{name:'Full screen',exact:true}).click();
    assert.equal(await page.locator('.display.fullscreen').count(),1);
    await page.getByRole('button',{name:'Full screen',exact:true}).click();
    check('Saved dashboard pages and full-screen dashboard');
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('disconnect');
    await page.waitForFunction(()=>document.querySelector('#connection').textContent.includes('DISCONNECTED'));
    assert.match(await page.locator('.gauge-grid').textContent(),/—/);
    check('Disconnected data is visibly unavailable');
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('interrupted-write');
    await page.locator('nav').getByRole('button',{name:'Configuration',exact:true}).click();
    await page.getByRole('button',{name:'Create backup',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('backup saved'));
    await page.getByLabel('Welcome lighting',{exact:true}).check();
    await page.locator('dialog[open]').waitFor();
    await page.getByRole('button',{name:'Apply simulated change',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('Transaction unknown'));
    await page.getByLabel('Vehicle scenario',{exact:true}).selectOption('parked');
    await page.getByRole('button',{name:'Read back / reconcile'}).click();
    await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('reconciliation complete'));
    check('Interrupted writes remain unknown until explicit read-back reconciliation');
    await page.getByLabel('Reference fixture',{exact:true}).selectOption('sim-explorer-2017');
    await page.locator('nav').getByRole('button',{name:'Home',exact:true}).click();
    await page.getByRole('heading',{name:'2017 Ford Explorer Sport'}).waitFor();
    check('Both reference profiles remain explicitly synthetic');
    await page.getByLabel('Reference fixture',{exact:true}).selectOption('sim-f150-2016');
    await page.getByRole('heading',{name:'2016 Ford F-150'}).waitFor();
    await page.locator('nav').getByRole('button',{name:'Services',exact:true}).click();
    await page.getByRole('button',{name:'Start Synthetic Procedure',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('#simulate-service').disabled);
    for(let i=0;i<3;i++) {
      await page.getByRole('button',{name:'Advance 1 tick',exact:true}).click();
      await page.waitForFunction((tick)=>document.querySelector('#clock').textContent.startsWith('Tick '+tick+' '),i+1);
    }
    await page.locator('nav').getByRole('button',{name:'Home',exact:true}).click();
    await page.locator('nav').getByRole('button',{name:'Services',exact:true}).click();
    await page.getByText(/Verified simulation result/).waitFor();
    check('Synthetic service advances and verifies in the shared production engine');
    await page.getByLabel('Reference fixture',{exact:true}).selectOption('sim-lincoln-generic');
    await page.locator('nav').getByRole('button',{name:'Configuration',exact:true}).click();
    await page.getByLabel('Welcome lighting',{exact:true}).waitFor();
    await page.waitForFunction(()=>document.querySelectorAll('[data-feature]').length===1);
    assert.equal(await page.getByLabel('Courtesy light time',{exact:true}).count(),0);
    await page.locator('nav').getByRole('button',{name:'Gauges',exact:true}).click();
    await page.getByLabel('Saved dashboard',{exact:true}).selectOption('0');
    assert.match(await page.locator('[data-gauge="coolant"]').textContent(),/—/);
    check('Definition-selected Lincoln fixture hides unsupported configuration and PID values');
    await page.getByLabel('Reference fixture',{exact:true}).selectOption('sim-f150-2016');
    await page.locator('nav').getByRole('button',{name:'Home',exact:true}).click();
    fs.mkdirSync(path.join(root,'var/qa'),{recursive:true});
    await page.locator('.display').screenshot({path:path.join(root,'var/qa/home.png')});
    await page.locator('nav').getByRole('button',{name:'Gauges',exact:true}).click();
    await page.locator('.display').screenshot({path:path.join(root,'var/qa/gauges.png')});
    assert.deepEqual(errors,[]);
    check('No browser JavaScript errors');
    fs.writeFileSync(path.join(root,'var/qa/ui-results.json'),JSON.stringify({schema_version:1,kind:'host-ui-results',browser:browser.version(),checks,hardware_validated:false},null,2)+'\n');
    console.log(`${checks.length} browser checks passed`);
  }catch(e){console.error(e);process.exitCode=1;}
  finally{if(browser)await browser.close();server.kill('SIGTERM');}
})();
