const { chromium } = require('/Users/gimjeonghan/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path = require('path');
(async()=>{
 const browser = await chromium.launch({headless:true, channel:'chrome'});
 const page = await browser.newPage({viewport:{width:1440,height:1100},deviceScaleFactor:1});
 await page.goto('https://suwonmap.netlify.app/',{waitUntil:'domcontentloaded',timeout:30000});
 await page.locator('#map').waitFor({timeout:10000});
 try { await page.waitForFunction(()=>document.querySelectorAll('.leaflet-tile-loaded').length>4,{},{timeout:15000}); } catch(e) { console.log('MAP TILES NOT FULLY CONFIRMED'); }
 console.log('TITLE',await page.title());
 console.log('TEXT', (await page.locator('body').innerText()).slice(0,18000));
 console.log('ELEMENTS',JSON.stringify(await page.locator('button,dialog,input,section,footer,form').evaluateAll(xs=>xs.map(x=>({tag:x.tagName,id:x.id,cls:x.className,text:x.textContent.slice(0,90),box:{x:x.getBoundingClientRect().x,y:x.getBoundingClientRect().y,width:x.getBoundingClientRect().width,height:x.getBoundingClientRect().height}})))));
 await page.screenshot({path:path.join(__dirname,'dist/assets/022_map_actual.png'),fullPage:true});
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
