// Стандартный набор скриншотов сайта для дизайн-ревью.
// Запуск: node build/shots.js <папка для png>   (сначала: python3 build/i18n.py && python3 build/preview.py; сервер поднимается сам)
const {chromium}=require('playwright'); const {spawn}=require('child_process'); const path=require('path'); const fs=require('fs');
const out=path.resolve(process.argv[2]||'design/shots'); fs.mkdirSync(out,{recursive:true});
(async()=>{
  const srv=spawn('python3',['-m','http.server','8799'],{cwd:path.resolve(__dirname,'../site'),stdio:'ignore'}); await new Promise(r=>setTimeout(r,1200));
  const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
  const errs=[];
  async function page(w,h,lang,sky,scheme){ const c=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:1,colorScheme:scheme||'light'}); await c.addInitScript(([l,s])=>{try{localStorage.setItem('bk_lang',JSON.stringify(l));localStorage.setItem('bk_sky',JSON.stringify(s))}catch(e){}},[lang,sky]); const p=await c.newPage(); p.on('pageerror',e=>errs.push(e.message)); p.on('console',m=>{if(m.type()==='error')errs.push(m.text())}); await p.goto('http://localhost:8799/_preview.html'); await p.waitForTimeout(7000); return p; }
  let p=await page(1440,900,'ru','day');
  await p.screenshot({path:out+'/01_home_day.png'});
  await p.evaluate(()=>window.__bk.select('7802')); await p.waitForTimeout(1500); await p.screenshot({path:out+'/02_unit_card.png'});
  await p.click('#btop'); await p.waitForTimeout(1500); await p.screenshot({path:out+'/03_floor_top.png'});
  await p.click('#bwin'); await p.waitForTimeout(1800); await p.screenshot({path:out+'/04_window_view.png'});
  await p.click('#barea'); await p.waitForTimeout(1800); await p.screenshot({path:out+'/05_district.png'});
  await p.click('#barea'); await p.waitForTimeout(2200); await p.screenshot({path:out+'/06_dubai.png'});
  await p.click('#breset'); await p.click('[data-tab=market]'); await p.waitForTimeout(800); await p.screenshot({path:out+'/07_market.png'});
  await p.click('[data-tab=near]'); await p.waitForTimeout(600); await p.screenshot({path:out+'/08_nearby.png'});
  await p.selectOption('#mode','beds'); await p.waitForTimeout(900); await p.screenshot({path:out+'/09_beds_mode.png'});
  p=await page(1440,900,'en','night','dark'); await p.screenshot({path:out+'/10_home_night_en.png'});
  await p.evaluate(()=>window.__bk.select('9603')); await p.waitForTimeout(1500); await p.screenshot({path:out+'/11_unit_night_en.png'});
  await p.click('#barea'); await p.waitForTimeout(2000); await p.screenshot({path:out+'/12_district_night.png'});
  p=await page(400,860,'ru','day'); await p.screenshot({path:out+'/13_mobile_home.png'});
  await p.evaluate(()=>window.__bk.select('2213')); await p.waitForTimeout(1200); await p.screenshot({path:out+'/14_mobile_unit.png',fullPage:false});
  p=await page(400,860,'en','night','dark'); await p.screenshot({path:out+'/15_mobile_night_en.png'});
  console.log('saved 15 screenshots to',out,'| console errors:',errs.length,errs.slice(0,3));
  await b.close(); srv.kill();
})();
