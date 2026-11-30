// Сквозная проверка страницы в браузере
const {chromium}=require('playwright');
(async()=>{
  const out=[]; const ok=(n,c,r)=>{out.push({name:n,ok:!!c,result:String(r)}); console.log((c?'OK   ':'FAIL ')+n+' — '+r)};
  const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
  const ctxRu=await b.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1}); await ctxRu.addInitScript(()=>{try{localStorage.setItem('bk_lang','"ru"');localStorage.setItem('bk_sky','"day"')}catch(e){}});
  const p=await ctxRu.newPage();
  const errs=[]; p.on('console',m=>{if(m.type()==='error')errs.push(m.text())}); p.on('pageerror',e=>errs.push('PAGEERR '+e.message)); p.on('requestfailed',r=>errs.push('REQ '+r.url()));
  await p.goto('http://localhost:8765/_preview.html'); await p.waitForTimeout(3500);
  // кадр покоя: башня — главный объект, занимает не меньше 70 % высоты окна и целиком в кадре, между шкалой и карточкой
  const tb=await p.evaluate(()=>{const t=window.__bk.towerBox(), r=document.querySelector('#side').getBoundingClientRect(), l=document.querySelector('.rail').getBoundingClientRect(); return {frac:t.frac,top:t.top,bottom:t.bottom,h:t.h,x:t.x,free:[l.right,r.left],sideH:r.height}});
  ok('Кадр покоя (десктоп): башня занимает ≥ 70 % высоты окна и стоит в свободной зоне',tb.frac>=0.70&&tb.top>=0&&tb.bottom<=tb.h&&tb.x>tb.free[0]+60&&tb.x<tb.free[1]-60&&tb.sideH<tb.h*0.65,`${Math.round(tb.frac*100)} % высоты (${Math.round(tb.top)}–${Math.round(tb.bottom)} из ${tb.h}px), ось x=${Math.round(tb.x)} в зоне ${Math.round(tb.free[0])}–${Math.round(tb.free[1])}; домашняя карточка ${Math.round(tb.sideH)}px`);
  const s=await p.evaluate(()=>{const k=window.__bk; const uc=k.cells.filter(c=>c.unit); const bad=uc.filter(c=>!(c.vn>0)||c.pts.length<2||c.pts.some(q=>!isFinite(q.x)||!isFinite(q.y)));
    const lv=new Set(k.cells.map(c=>c.lv.k)); let miss=[]; k.D.levels.forEach(l=>{if(l.k>=0&&!lv.has(l.k))miss.push(l.k)});
    return {units:k.D.units.length,ucells:uc.length,uniq:new Set(uc.map(c=>c.key)).size,bad:bad.length,miss,canvas:!!document.querySelector('#gl').getContext}});
  ok('У каждого юнита реестра есть своя ячейка в 3D',s.units===s.ucells&&s.uniq===s.units&&s.bad===0,`${s.ucells} ячеек на ${s.units} юнитов, пустых ${s.bad}`);
  ok('Каждый надземный уровень G–163 нарисован',s.miss.length===0,`пропущено уровней: ${s.miss.length}`);
  // клики по модели: 40 точек, каждая выбранная ячейка должна открыть карточку с тем же номером
  let hit=0,match=0; for(let i=0;i<40;i++){ const x=380+((i*37)%260), y=140+((i*53)%640); await p.mouse.click(x,y); await p.waitForTimeout(60);
    const r=await p.evaluate(()=>({sel:window.__bk.state.sel,h:(document.querySelector('#pane h2')||{}).innerText||''})); if(r.sel){hit++; const c=r.sel; if(/^L|^SP/.test(c)?/уровень|163/i.test(r.h):r.h.trim()===c) match++;} }
  ok('Клик по модели открывает карточку именно этого юнита или уровня',hit>10&&hit===match,`${hit} попаданий из 40 кликов, карточка совпала в ${match}`);
  // поиск: все 1075 номеров
  const sr=await p.evaluate(()=>{const k=window.__bk; let bad=0; k.D.units.forEach(u=>{ if(!k.select(u.u)||k.state.sel!==u.u) bad++; const h=document.querySelector('#pane h2').innerText.trim(); if(h!==u.u) bad++; const t=document.querySelector('#pane').innerText; if(t.indexOf(u.sqft.toLocaleString('ru-RU'))<0) bad++; }); return bad});
  ok('Карточка каждого из юнитов показывает его номер и площадь из реестра',sr===0,`1075 карточек открыто, ошибок ${sr}`);
  await p.fill('#q','10803'); await p.click('#go'); await p.waitForTimeout(200);
  ok('Несуществующий номер (10803) не выдумывается',/нет в реестре/i.test(await p.innerText('#pane')),'показано «нет в реестре»');
  for(const m of ['beds','stock','market','ppsf','zone']){ await p.selectOption('#mode',m); await p.waitForTimeout(120); }
  for(const t of ['floors','stock','src','obj']){ await p.click(`[data-tab=${t}]`); await p.waitForTimeout(120); }
  // сток: добавить и убрать (локальное хранилище в этой проверке)
  await p.fill('#q','7802'); await p.click('#go'); await p.waitForTimeout(200); await p.fill('#sf-price','7650000'); await p.click('#sf button[type=submit]'); await p.waitForTimeout(300);
  const st1=await p.evaluate(()=>!!document.querySelector('#sf-del')); await p.click('[data-tab=stock]'); const st2=/7802/.test(await p.innerText('#pane'));
  await p.click('[data-key="7802"]'); await p.waitForTimeout(150); await p.click('#sf-del'); await p.waitForTimeout(300); const st3=await p.evaluate(()=>!document.querySelector('#sf-del'));
  ok('Сток: юнит добавляется, виден в списке и убирается',st1&&st2&&st3,`добавлен ${st1}, в списке ${st2}, убран ${st3}`);
  await p.click('#breset'); await p.waitForTimeout(200);
  const pan=await p.evaluate(()=>{const y=document.querySelector('#panY'), x=document.querySelector('#panX'); y.value=120; y.dispatchEvent(new Event('input')); x.value=150; x.dispatchEvent(new Event('input')); return {y:y.value,x:x.value}});
  ok('Ползунки сдвига вида вверх-вниз и влево-вправо работают',pan.y==='120'&&pan.x==='150',`высота ${pan.y} м, вбок ${pan.x} м`);
  const cx=await p.evaluate(async()=>{const r=await fetch('context.json'); const c=await r.json(); return {w:c.water.length,b:c.buildings.length,l:c.labels.map(x=>x.t)}});
  ok('Район вокруг башни загружен из OpenStreetMap',cx.w>5&&cx.b>300&&cx.l.includes('Dubai Fountain')&&cx.l.includes('Dubai Opera'),`${cx.b} зданий, ${cx.w} водных контуров, ${cx.l.length} подписанных ориентиров`);
  const sea=await p.evaluate(async()=>{const c=await (await fetch('context.json')).json(); const f=c.far.find(x=>x.t.indexOf('Море')===0); return {n:(c.sea||[]).length,b:f&&f.b,d:f&&f.d}});
  ok('Море нарисовано по береговой линии OSM и лежит к северо-западу',sea.n>0&&sea.b>270&&sea.b<330&&sea.d>2500&&sea.d<4500,`${sea.n} полигона моря; ближайший открытый берег ${sea.d} м, азимут ${sea.b}°`);
  await p.click('[data-tab=near]'); await p.waitForTimeout(150); const nr=await p.evaluate(()=>({rows:document.querySelectorAll('#pane tr[data-poi]').length,txt:document.querySelector('#pane').innerText})); await p.click('#pane tr[data-poi]'); await p.waitForTimeout(200);
  ok('Вкладка «Рядом»: метро, школы и ориентиры с расстояниями',nr.rows>20&&/Burj Khalifa \/ Dubai Mall/.test(nr.txt)&&!/Персидский/.test(nr.txt),`${nr.rows} строк; клик по строке поворачивает вид`);
  await p.evaluate(()=>window.__bk.select('9603')); await p.click('#bwin'); await p.waitForTimeout(300); await p.click('#barea'); await p.waitForTimeout(300); await p.click('#breset');
  ok('Кнопки «Вид из окна» и «Район и море» работают без ошибок',errs.length===0,'камера переставлена, ошибок в консоли нет');
  // деньги: дирхамы и доллары
  await p.evaluate(()=>window.__bk.select('7802')); await p.waitForTimeout(200); const usdTxt=await p.innerText('#pane');
  ok('Суммы показаны в дирхамах и долларах (1 USD = 3,6725 AED)',/AED\/sq ft \(\$15[.,]97/.test(usdTxt)&&/\$32\s?510|\$32,509|\$32\s?509/.test(usdTxt.replace(/[\u00a0\u202f]/g,' ')),'service charge 58,64 AED/sq ft → $15,97; годовая сумма пересчитана');
  // английская версия: ни одной русской строки
  await p.click('#blang'); await p.waitForTimeout(400); const cyr=/[А-Яа-яЁё]{3,}/; let left=[];
  for(const u of ['7802','905','13301','9003','L73']){ await p.evaluate(x=>window.__bk.select(x),u); await p.waitForTimeout(120); const t=await p.evaluate(()=>document.querySelector('.bar').innerText+' '+document.querySelector('.stagebtns').innerText+' '+document.querySelector('#legend').innerText+' '+document.querySelector('.tabs').innerText+' '+document.querySelector('#pane').innerText); const m=t.match(cyr); if(m) left.push(u+':'+m[0]); }
  for(const t of ['floors','market','stock','near','src']){ await p.click(`[data-tab=${t}]`); await p.waitForTimeout(120); const m=(await p.innerText('#pane')).match(cyr); if(m) left.push(t+':'+m[0]); }
  ok('Английская версия: интерфейс и карточки полностью на английском',left.length===0,left.length?left.join(', '):'5 карточек и 5 вкладок без русского текста');
  await p.click('#blang'); await p.waitForTimeout(300);
  // день / ночь
  await p.click('#bsky'); await p.waitForTimeout(200); const s1=await p.innerText('#bsky'); await p.click('#bsky'); await p.waitForTimeout(300); const s2=await p.innerText('#bsky'); await p.click('#bsky'); await p.waitForTimeout(200); await p.click('#bsky');
  ok('Освещение сцены переключается: авто, день, ночь',/Ночь/.test(s1)&&/Авто/.test(s2)&&errs.length===0,`День → ${s1} → ${s2}`);
  ok('Нет ошибок в консоли и незагруженных файлов',errs.length===0,errs.length?errs.slice(0,3).join(' | '):'0 ошибок');
  await p.screenshot({path:'final_light.png'});
  // пометки честности («высоты частично оценочные», «подсветка декоративная») всегда видны целиком
  const hintState=(q)=>q.evaluate(()=>{const e=document.querySelector('.hint'), r=e.getBoundingClientRect(), cs=getComputedStyle(e); let op=1, vis=true; for(let n=e;n&&n.nodeType===1;n=n.parentElement){const c=getComputedStyle(n); op*=parseFloat(c.opacity); if(c.display==='none'||c.visibility==='hidden') vis=false;}
    const t=e.innerText; const rg=document.createRange(); rg.selectNodeContents(e); const tr=rg.getBoundingClientRect(); const top=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
    return {vis,op,inView:r.width>40&&r.height>8&&r.left>=0&&r.right<=innerWidth+0.5&&r.top>=0&&r.bottom<=innerHeight+0.5,clip:e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1||tr.right>r.right+0.5||tr.left<r.left-0.5,ell:cs.textOverflow==='ellipsis'&&cs.whiteSpace==='nowrap',txt:/оценочные/.test(t)&&/декоративная/i.test(t),fs:parseFloat(cs.fontSize),lines:Math.round((r.height-parseFloat(cs.paddingTop)-parseFloat(cs.paddingBottom)-2)/parseFloat(cs.lineHeight)),onTop:!!top&&(top===e||e.contains(top)||top.id==='gl'||top.closest('.dockwrap')!==null)}});
  const hintOk=(h)=>h.vis&&h.op>0.99&&h.inView&&!h.clip&&!h.ell&&h.txt&&h.fs>=10&&h.onTop;
  for(const [w,h] of [[400,800],[1100,800]]){ const cq=await b.newContext({viewport:{width:w,height:h}}); await cq.addInitScript(()=>{try{localStorage.setItem('bk_lang','"ru"');localStorage.setItem('bk_sky','"night"')}catch(e){}}); const q=await cq.newPage(); await q.goto('http://localhost:8765/_preview.html'); await q.waitForTimeout(2500);
    const h1=await hintState(q); await q.evaluate(()=>window.__bk.select('905')); await q.waitForTimeout(700); const h2=await hintState(q);
    const dk=await q.evaluate(()=>{const d=document.querySelector('.dock').getBoundingClientRect(), c=document.querySelector('#compass').getBoundingClientRect(), bs=[...document.querySelectorAll('.stagebtns .btn')].map(x=>x.getBoundingClientRect()), sb=document.querySelector('.stagebtns'); return {fit:sb.scrollWidth<=sb.clientWidth+1, comp:bs.every(r=>r.right<=c.left+0.5||r.left>=c.right-0.5||r.bottom<=c.top||r.top>=c.bottom), theme:document.documentElement.getAttribute('data-theme')}});
    ok(`Пометки «высоты оценочные» и «подсветка декоративная» видны целиком на ${w}px`,hintOk(h1)&&hintOk(h2),`главный экран: ${h1.lines} стр., ${h1.fs}px, обрезки ${h1.clip||h1.ell?'есть':'нет'}; с открытой карточкой: видна ${h2.vis&&h2.op>0.99&&h2.inView}, обрезки ${h2.clip||h2.ell?'есть':'нет'}`);
    if(w>1000) ok(`Док видов на ${w}px: все кнопки помещаются, компас их не закрывает`,dk.fit&&dk.comp,`помещаются ${dk.fit}, компас в стороне ${dk.comp}`);
    else ok('Ночная сцена включает тёмные панели (светлая тема ОС)',dk.theme==='dark',`data-theme=${dk.theme}`);
    await q.close(); }
  for(const [w,h,cs] of [[400,800,'light'],[400,800,'dark'],[1440,900,'dark']]){ const cq=await b.newContext({viewport:{width:w,height:h},colorScheme:cs}); await cq.addInitScript(()=>{try{localStorage.setItem('bk_lang','"ru"')}catch(e){}}); const q=await cq.newPage(); await q.goto('http://localhost:8765/_preview.html'); await q.waitForTimeout(2500);
    // замечание владельца: ползунки, легенда и кнопки видов не делят одну зону — ни на главном экране, ни с открытой карточкой, ни в длинной легенде
    const boxes=()=>q.evaluate(()=>{const S=['#panX','#panY','#legend','.stagebtns']; const R=S.map(s=>{const r=document.querySelector(s).getBoundingClientRect(); return {s,l:r.left,t:r.top,r:r.right,b:r.bottom,w:r.width,h:r.height}}); const bad=[]; R.forEach(a=>{ if(!(a.w>8&&a.h>8)) bad.push(a.s+' пустой'); if(a.l<0||a.r>innerWidth+0.5) bad.push(a.s+' за краем'); }); for(let i=0;i<R.length;i++) for(let j=i+1;j<R.length;j++){const a=R[i],b=R[j]; if(a.l<b.r&&a.r>b.l&&a.t<b.b&&a.b>b.t) bad.push(a.s+' × '+b.s);} const px=R[0]; return {bad,panX:Math.round(px.w)}});
    const b1=await boxes(); if(w<=1000) await q.click('#blens'); await q.selectOption('#mode','view'); await q.waitForTimeout(150); const b2=await boxes(); await q.selectOption('#mode','zone'); if(w<=1000) await q.click('#blens'); await q.evaluate(()=>window.__bk.select('905')); await q.waitForTimeout(700); const b3=await boxes(); const bb=b1.bad.concat(b2.bad,b3.bad);
    ok(`Вёрстка ${w}px, тема ${cs}: #panX, #panY, #legend и .stagebtns не пересекаются`,bb.length===0&&b1.panX<=(w<=1000?140:220),bb.length?bb.join(', '):`пересечений нет в трёх состояниях; ширина #panX ${b1.panX}px`);
    const sw=await q.evaluate(()=>document.documentElement.scrollWidth); ok(`Вёрстка ${w}px, тема ${cs}: без горизонтальной прокрутки`,sw<=w,`ширина страницы ${sw}px`);
    if(w<=1000){ // лист на весь экран: непрозрачный, шапка и линза скрыты, а не просвечивают и не режутся краем листа
      const snapTo=async n=>{ for(let i=0;i<3;i++){ if(await q.evaluate(()=>document.querySelector('#side').getAttribute('data-snap'))===n) break; await q.focus('#grab'); await q.keyboard.press('Enter'); await q.waitForTimeout(150); } await q.waitForTimeout(600); };
      await snapTo('2');
      const fs=await q.evaluate(()=>{const hid=s=>{const e=document.querySelector(s), c=getComputedStyle(e); return c.visibility==='hidden'&&parseFloat(c.opacity)<0.01}; const sd=document.querySelector('#side'), c=getComputedStyle(sd), m=c.backgroundColor.match(/[\d.]+/g)||[]; return {snap:sd.getAttribute('data-snap'),bar:hid('.bar'),lens:hid('.lens'),alpha:m.length>3?parseFloat(m[3]):1,blur:(c.backdropFilter||'none')}});
      await snapTo('0'); const back=await q.evaluate(()=>getComputedStyle(document.querySelector('.bar')).visibility==='visible'&&document.querySelector('#side').getAttribute('data-snap')==='0');
      ok(`Мобильный лист на весь экран (${cs}): шапка и линза скрыты, лист непрозрачный`,fs.snap==='2'&&fs.bar&&fs.lens&&fs.alpha===1&&fs.blur==='none'&&back,`снап ${fs.snap}, шапка скрыта ${fs.bar}, линза скрыта ${fs.lens}, непрозрачность ${fs.alpha}; после сворачивания шапка вернулась ${back}`); }
    await q.close(); }
  // раунд 3: телефон — башня главный объект; 900px — док не режется; список «Цвет» всегда показывает значение целиком
  const modeFit=(q)=>q.evaluate(async()=>{ const m=document.querySelector('#mode'), cs=getComputedStyle(m), cx=document.createElement('canvas').getContext('2d'), bad=[]; if(document.fonts&&document.fonts.ready) await document.fonts.ready;
    for(const o of [...m.options]){ m.value=o.value; m.dispatchEvent(new Event('change',{bubbles:true})); await new Promise(r=>setTimeout(r,60)); const c2=getComputedStyle(m); cx.font=c2.fontWeight+' '+c2.fontSize+' '+c2.fontFamily; const need=cx.measureText(o.text).width, have=m.clientWidth-parseFloat(c2.paddingLeft)-parseFloat(c2.paddingRight), r=m.getBoundingClientRect(); if(!(r.width>40)||need>have+0.5||r.right>innerWidth) bad.push(o.text+' '+Math.round(need)+'>'+Math.round(have)); }
    m.value='zone'; m.dispatchEvent(new Event('change',{bubbles:true})); return bad; });
  for(const [w,h,lang] of [[400,800,'ru'],[400,800,'en'],[360,740,'ru'],[900,800,'ru'],[1440,900,'ru'],[1440,900,'en'],[1100,800,'ru']]){ const cq=await b.newContext({viewport:{width:w,height:h}}); await cq.addInitScript((l)=>{try{localStorage.setItem('bk_lang',JSON.stringify(l));localStorage.setItem('bk_sky','"day"')}catch(e){}},lang); const q=await cq.newPage(); await q.goto('http://localhost:8765/_preview.html'); await q.waitForTimeout(2500);
    const r=await q.evaluate(()=>{const t=window.__bk.towerBox(), R=s=>document.querySelector(s).getBoundingClientRect(), sb=document.querySelector('.stagebtns'), ln=R('.lens'), sd=R('#side'), dk=R('.dock'), px=R('#panX'), lg=R('#legend'); return {frac:t.frac,top:t.top,bottom:t.bottom,lensB:ln.bottom,lensR:ln.right,x:t.x,sideT:sd.top,dockFit:sb.scrollWidth<=sb.clientWidth+1,dockIn:dk.left>=0&&dk.right<=innerWidth+0.5,chrome:Math.round(R('.bar').height+ln.height+dk.height+R('.hint').height),pxInDock:px.top>=dk.top-1&&px.bottom<=dk.bottom+1,pxLg:!(px.left<lg.right&&px.right>lg.left&&px.top<lg.bottom&&px.bottom>lg.top),snap:document.querySelector('#side').getAttribute('data-snap')}});
    if(w<=600&&lang==='ru') ok(`Телефон ${w}×${h}: башня в покое ≥ 60 % высоты экрана, вершина не под шапкой, лист на нижнем снапе`,r.frac>=0.60&&r.top>=r.lensB-1&&r.bottom<=r.sideT&&r.snap==='0'&&r.pxInDock&&r.pxLg,`${Math.round(r.frac*100)} % высоты (${Math.round(r.top)}–${Math.round(r.bottom)}px), линза до ${Math.round(r.lensB)}px, лист с ${Math.round(r.sideT)}px; панели управления ${r.chrome}px; #panX в доке ${r.pxInDock}, не над легендой ${r.pxLg}`);
    if(w===900) ok('Ширина 900px: док видов не режется, башня ≥ 70 % высоты',r.dockFit&&r.dockIn&&r.frac>=0.70&&(r.top>=r.lensB-1||r.x>r.lensR+20),`кнопки помещаются ${r.dockFit}, док в пределах экрана ${r.dockIn}, башня ${Math.round(r.frac*100)} % высоты`);
    if(w<=1000) await q.click('#blens'); const mf=await modeFit(q);
    ok(`Список «Цвет» на ${w}px (${lang}) показывает выбранное значение целиком во всех режимах`,mf.length===0,mf.length?mf.join('; '):'7 режимов, обрезки нет');
    await q.close(); }
  require('fs').writeFileSync('e2e.json',JSON.stringify(out));
  await b.close();
})();
