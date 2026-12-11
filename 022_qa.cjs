const {chromium}=require('/Users/gimjeonghan/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs');const path=require('path');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const results=[];
 for(const size of [{width:1440,height:1000},{width:390,height:844},{width:320,height:760}]){
  const page=await browser.newPage({viewport:size,deviceScaleFactor:1});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(process.env.PRESENTATION_QA_URL||'http://127.0.0.1:8222',{waitUntil:'networkidle',timeout:30000});
  await page.waitForFunction(()=>[...document.images].every(x=>x.complete));
  await page.screenshot({path:path.join(__dirname,`022_qa_${size.width}.png`),fullPage:true});
  const state=await page.evaluate(()=>({title:document.title,overflow:document.documentElement.scrollWidth>innerWidth,headings:[...document.querySelectorAll('h1,h2')].map(x=>x.textContent),brokenImages:[...document.images].filter(x=>!x.complete||x.naturalWidth===0).map(x=>x.src),links:[...document.querySelectorAll('[data-work-link]')].map(x=>x.href),sections:[...document.querySelectorAll('nav a')].every(x=>document.querySelector(x.hash))}));
  await page.locator('.evidence-item[data-focus="legend"]').click();
  state.annotationWorks=await page.locator('.annotation[data-focus="legend"]').getAttribute('aria-pressed')==='true';
  await page.locator('.evidence-details summary').click();
  state.detailsWork=await page.locator('.evidence-details').evaluate(x=>x.open);
  await page.evaluate(()=>{const e=document.querySelector('.annotation-wrap');window.scrollTo({top:e.getBoundingClientRect().top+scrollY-85,behavior:'instant'});document.activeElement.blur()});
  await page.screenshot({path:path.join(__dirname,`022_qa_observation_${size.width}.png`)});
  results.push({size,...state,errors});await page.close();
 }
 console.log(JSON.stringify(results,null,2));fs.writeFileSync(path.join(__dirname,'022_qa_result.json'),JSON.stringify(results,null,2));
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
