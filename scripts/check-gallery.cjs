// Start a server at the repository root and pass its origin. BRAVE_PATH
// selects the local browser. CI may use Playwright's installed Chromium.
'use strict';
const fs = require('node:fs');
const assert = require('node:assert/strict');
const {chromium} = require('playwright');
const {cases} = require('../mdvu/data/diagram-gallery.json');
const origin = process.argv[2] || 'http://127.0.0.1:8792';
const output = process.argv[3] || '.qa/gallery.json';
const widths = [360,390,640,768,1024,1059,1060,1160,1280,1440,1536,1920];
const report = {layouts:[], previews:[], direct:[], copied:0, fallback:0, errors:[]};

function check(ok, detail) {
  if (!ok) report.errors.push(detail);
}
async function layout(page, lang, width, enlarged=false) {
  await page.setViewportSize({width,height:900});
  const result = await page.evaluate(enlarged => {
    document.body.style.zoom = enlarged ? '1.25' : '';
    const delta = document.documentElement.scrollWidth - innerWidth;
    const pairs = [...document.querySelectorAll('.diagram-row:not(.diagram-row-wide)')].map(row => {
      const [a,b] = row.children;
      return {ids:[a.id,b.id], sideBySide:a.offsetTop===b.offsetTop, gap:Math.abs(a.offsetHeight-b.offsetHeight)};
    });
    const outside = [...document.querySelectorAll('.diagram-card')].filter(card => {
      const image = card.querySelector('img').getBoundingClientRect();
      const bounds = card.getBoundingClientRect();
      return !image.width || !image.height || image.left < bounds.left || image.right > bounds.right;
    }).map(card=>card.id);
    return {delta,pairs,outside};
  }, enlarged);
  const two = width >= 1060;
  const total = two ? result.pairs.reduce((sum,pair)=>sum+pair.gap,0) : 0;
  const max = two ? Math.max(...result.pairs.map(row=>row.gap)) : 0;
  check(result.delta <= 1 && !result.outside.length, {width,lang,enlarged,overflow:result.delta, outside:result.outside});
  check(result.pairs.every(row=>row.sideBySide===two), {width,lang,enlarged,breakpoint:true});
  if (!enlarged) check(max<=100 && total/result.pairs.length<20, {width,lang,total,max});
  report.layouts.push({width,lang,enlarged,total,max,pairs:result.pairs});
}
async function checkCopies(page, lang) {
  const sources = Object.fromEntries(cases.map(c=>[c.id+'-source','```'+c.language+'\n'+c.source+'\n```']));
  const result = await page.evaluate(async sources => {
    if (!isSecureContext) throw Error('Clipboard test needs localhost or HTTPS');
    // Keep the host clipboard intact. Exercise both fulfillment and rejection.
    let copied,deny=false;
    Object.defineProperty(navigator,'clipboard',{value:{async writeText(text){
      if (deny) throw new DOMException('Denied','NotAllowedError');
      copied=text;
    }}});
    const buttons = [...document.querySelectorAll('[data-copy-source]')];
    const errors = [];
    for (deny of [false,true]) {
      for (const button of buttons) {
        copied=null;
        getSelection().removeAllRanges();
        button.click();
        await new Promise(resolve=>queueMicrotask(resolve));
        const source = button.dataset.copySource;
        if ((deny ? getSelection().toString() : copied) !== sources[source]) errors.push({source,deny});
      }
    }
    const button=buttons[0], saved=button.dataset.copySource;
    const toast=document.querySelector('[role=status]');
    toast.textContent='';
    button.dataset.copySource='missing';
    button.click();
    button.dataset.copySource=saved;
    if (!toast.textContent) errors.push('Missing target was silent');
    const original=window.getSelection;
    window.getSelection=()=>null;
    toast.textContent='';
    button.click();
    await new Promise(resolve=>setTimeout(resolve,0));
    window.getSelection=original;
    if(!toast.textContent) errors.push('Missing Selection was silent');
    return {count:buttons.length,errors};
  },sources);
  check(result.count===cases.length && !result.errors.length,{lang,copy:result});
  report.copied += result.count;
  report.fallback += result.count;
}
async function previews(page,lang,theme) {
  const boxes = await page.evaluate(async () => {
    const rows=[];
    const dialog=document.querySelector('dialog'), image=dialog.querySelector('img');
    for (const link of document.querySelectorAll('.diagram-preview')) {
      const id=link.closest('article').id;
      link.click();
      await image.decode();
      const bounds=dialog.getBoundingClientRect();
      const box=image.getBoundingClientRect();
      const close=dialog.querySelector('button').getBoundingClientRect();
      const visible=dialog.open && image.src===link.href && box.width>0 && box.height>0 &&
        bounds.left>=-1 && bounds.right<=innerWidth+1 && bounds.top>=-1 && bounds.bottom<=innerHeight+1 &&
        box.left>=bounds.left && box.top>=close.bottom-1 && box.bottom<=bounds.bottom+1 && box.right<=bounds.right+1;
      rows.push({id,visible,bounds:bounds.toJSON(),image:box.toJSON()});
      dialog.close();
      await new Promise(resolve=>dialog.addEventListener('close',resolve,{once:true}));
    }
    return rows;
  });
  for (const box of boxes) check(box.visible,{lang,theme,dialog:box.id});
  report.previews.push({theme,lang,boxes});
  const opener=page.locator('#D079 .diagram-preview');
  await opener.focus();
  await page.keyboard.press('Enter');
  await page.locator('dialog[open]').waitFor({timeout:2000});
  await page.keyboard.press('Escape');
  await page.waitForFunction(()=>!document.querySelector('dialog[open]') && document.activeElement?.closest('#D079'),null,{timeout:2000});
}
async function direct(page,theme,width) {
  await page.setViewportSize({width,height:800});
  await page.emulateMedia({colorScheme:theme});
  for (const item of cases) {
    await page.goto(new URL(item.svg,origin).href);
    const geometry=await page.evaluate(async()=>{
      await document.fonts.ready;
      const svg=document.documentElement;
      const bounds=svg.getBoundingClientRect();
      const labels=[...svg.querySelectorAll('text,foreignObject')].filter(n=>n.textContent.trim()).map(n=>{
        const r=n.getBoundingClientRect();
        return {text:n.textContent.trim(),bounds:r.toJSON(),
          outside:r.left<bounds.left-1 || r.right>bounds.right+1 || r.top<bounds.top-1 || r.bottom>bounds.bottom+1};
      });
      return {bounds:bounds.toJSON(),labels};
    });
    const outside=geometry.labels.filter(label=>label.outside);
    check(geometry.labels.some(l=>l.bounds.width>0 && l.bounds.height>0) && !outside.length,{id:item.id,width,theme,outside});
    report.direct.push({id:item.id,width,theme,...geometry});
  }
}
async function main(){
  const browser=await chromium.launch({executablePath:process.env.BRAVE_PATH});
  report.browser=browser.version();
  report.executable=process.env.BRAVE_PATH ? 'Brave' : 'Chromium';
  try {
    const fallback=await browser.newPage({javaScriptEnabled:false});
    for (const localPath of ['/mdvu/', '/mdvu/ru/']) {
      await fallback.goto(origin+localPath);
      assert.equal(await fallback.locator('.platform-tabs:visible').count(),0,localPath);
      assert.equal(await fallback.locator('.app-screenshot:visible').count(),2,localPath);
    }
    await fallback.close();
    const page=await browser.newPage();
    page.on('pageerror',error=>report.errors.push(error.message));
    for (const lang of ['en','ru']){
      await page.goto(origin+'/mdvu/'+(lang==='ru'?'ru/':'')+'diagrams/');
      await page.evaluate(()=>Promise.all(Array.from(document.querySelectorAll('.diagram-card img'),image=>{
        image.loading='eager';
        return image.decode();
      })));
      for(const width of widths) await layout(page,lang,width);
      for(const width of [390,1060,1440]) await layout(page,lang,width,true);
      await page.evaluate(()=>document.body.style.zoom='');
      await checkCopies(page,lang);
      for (const theme of ['light','dark']){
        await page.setViewportSize({width:lang==='ru'?390:1440,height:800});
        await page.emulateMedia({colorScheme:theme});
        await previews(page,lang,theme);
      }
    }
    for (const theme of ['light','dark']) for (const width of [390,1440]) await direct(page,theme,width);
    console.log(report.browser, report.layouts.length,'layouts,',report.direct.length,'SVG views,',
      report.previews.reduce((n,x)=>n+x.boxes.length,0),'dialogs,',report.copied+report.fallback,'copy attempts');
    assert.equal(report.errors.length,0,JSON.stringify(report.errors.slice(0,4)));
  } finally {
    fs.mkdirSync(require('node:path').dirname(output),{recursive:true});
    fs.writeFileSync(output,JSON.stringify(report));
    await browser.close();
  }
}
main().catch(error=>{console.error(error);process.exitCode=1});
