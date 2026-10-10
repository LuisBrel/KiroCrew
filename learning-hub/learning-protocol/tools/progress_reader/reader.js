'use strict';
(() => {
  const el = id => document.getElementById(id);
  const data = JSON.parse(el('learning-progress-data').textContent);
  const manifest = data.manifest;
  const ids = manifest.items.map(i => i.id);
  let state = data.state, dirty = false;
  const pages = JSON.parse(el('guide-pages-data').textContent);
  const pageLinks = JSON.parse(el('guide-links-data').textContent);
  const fail = message => { el('save-status').textContent = message; el('save-status').classList.add('warning'); };
  function validate(s) {
    const keys = ['version','course_id','curriculum_sha256','checked','needs_review','archived'];
    if (!s || JSON.stringify(Object.keys(s).sort()) !== JSON.stringify(keys.sort()) || s.version !== 'learning-progress-v1' || s.course_id !== manifest.course_id || s.curriculum_sha256 !== manifest.curriculum_sha256) throw Error('This progress record belongs to a different course or version. Migrate changed courses explicitly.');
    if (!s.checked || Array.isArray(s.checked) || Object.keys(s.checked).length !== ids.length || ids.some(id => typeof s.checked[id] !== 'boolean')) throw Error('Invalid or incomplete checkbox states.');
    if (!Array.isArray(s.needs_review) || new Set(s.needs_review).size !== s.needs_review.length || s.needs_review.some(id => !ids.includes(id) || s.checked[id])) throw Error('Invalid changed-section record.');
    if (!Array.isArray(s.archived) || s.archived.length > 20000 || s.archived.some(row => !row || JSON.stringify(Object.keys(row).sort()) !== JSON.stringify(['id','title','checked','content_sha256'].sort()) || typeof row.checked !== 'boolean' || ['id','title','content_sha256'].some(k => typeof row[k] !== 'string' || row[k].length>1000))) throw Error('Invalid archived progress.');
  }
  function count(items) {
    const done = items.filter(i => state.checked[i.id]).length, total = items.length;
    return {done,total,percent:total ? Math.round(1000*done/total)/10 : null};
  }
  function metrics() {
    return {overall:count(manifest.items),units:Object.fromEntries(manifest.units.map(u => [u.id,count(manifest.items.filter(i=>i.unit_id===u.id))])),needs_review:state.needs_review.length,scope:manifest.scope,mastery_changed:false};
  }
  function label(c) { return c.total ? `${c.done} / ${c.total} sections · ${c.percent.toFixed(1)}%` : 'No countable sections'; }
  function safeJSON(value) { return JSON.stringify(value).replace(/</g,'\\u003c').replace(/>/g,'\\u003e').replace(/&/g,'\\u0026'); }
  function redraw() {
    validate(state); const calculated = metrics();
    el('overall-summary').textContent = label(calculated.overall);
    el('overall-bar').value = calculated.overall.percent || 0;
    document.querySelectorAll('[data-unit]').forEach(n=>n.textContent=label(calculated.units[n.dataset.unit]));
    document.querySelectorAll('[data-unit-bar]').forEach(n=>n.value=calculated.units[n.dataset.unitBar].percent||0);
    document.querySelectorAll('[data-section]').forEach(n=>{n.checked=state.checked[n.dataset.section];n.toggleAttribute('checked',n.checked);n.closest('li').classList.toggle('completed',n.checked);});
    document.querySelectorAll('[data-review]').forEach(n=>n.textContent=state.needs_review.includes(n.dataset.review)?'Content changed: review this section again.':'');
    data.state=state;data.summary=calculated;
    el('learning-progress-data').textContent=safeJSON(data);
    const lines=[`COURSE: ${manifest.course_title}`,`COURSE ID: ${manifest.course_id}`,`CURRICULUM: ${manifest.curriculum_sha256}`,`OVERALL: ${label(calculated.overall)}`,'TYPE: learner self-reported section completion; not mastery.',''];
    for (const unit of manifest.units) {
      lines.push(`UNIT ${unit.id} ${unit.title}: ${label(calculated.units[unit.id])}`);
      for(const item of manifest.items.filter(i=>i.unit_id===unit.id)) lines.push(`${state.checked[item.id]?'[x]':'[ ]'} ${item.number} ${item.title}${state.needs_review.includes(item.id)?' — NEEDS REVIEW':''}`);
      lines.push('');
    }
    lines.push('Reference banks, individual vocabulary items and assessment scores are not counted separately. No learner workspace was modified.');
    el('progress-text').textContent=lines.join('\n');
  }
  function changed() {dirty=true;redraw();el('save-status').textContent='Unsaved changes. Use Save my copy before closing or uploading this guide.';el('save-status').classList.add('warning');}
  document.addEventListener('lp-personal-change',changed);
  function download(content,type,name) {
    const url=URL.createObjectURL(new Blob([content],{type}));const a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),10000);
  }
  function basename() {return manifest.course_id.replace(/[^A-Za-z0-9_-]/g,'_').slice(0,70)||'Study_Guide';}
  function drawLinks(page) {
    const holder=el('page-links');holder.replaceChildren();
    for(const row of (pageLinks[page-1]||[])) {
      if(!row || !Array.isArray(row.box) || row.box.length!==4 || row.box.some(n=>!Number.isFinite(n)||n<0||n>1) || row.box[2]<=0 || row.box[3]<=0 || row.box[0]+row.box[2]>1.000002 || row.box[1]+row.box[3]>1.000002)continue;
      const a=document.createElement('a');a.className='page-link';
      if(Number.isInteger(row.page)&&row.page>=1&&row.page<=data.page_count&&Number.isFinite(row.y)&&row.y>=0&&row.y<=1) {
        a.href='#page-'+row.page;a.dataset.destinationPage=String(row.page);
        a.addEventListener('click',event=>{event.preventDefault();showPage(row.page,row.y);});
      } else if(typeof row.url==='string' && row.url.length<=2048 && !/[\s\x00-\x1f\x7f\\]/u.test(row.url)) {
        let url;try{url=new URL(row.url);}catch(error){continue;}
        if(!['https:','http:'].includes(url.protocol)||!url.hostname||url.username||url.password)continue;
        a.href=url.href;a.target='_blank';a.rel='noopener noreferrer';
      } else continue;
      const label=typeof row.label==='string'?row.label.slice(0,180):'Study guide link';
      a.title=label;a.setAttribute('aria-label',label);
      [a.style.left,a.style.top,a.style.width,a.style.height]=row.box.map(n=>(n*100)+'%');
      holder.append(a);
    }
  }
  function showPage(page,verticalFraction=0) {
    page=Number(page);if(!Number.isInteger(page)||page<1||page>data.page_count) throw Error('Page outside this guide.');
    el('page-number').value=page;el('guide-page').dataset.page=String(page);
    const image=el('guide-page'),container=el('page-container');
    const reposition=()=>{container.scrollTop=Math.max(0,verticalFraction*image.clientHeight-20);container.scrollLeft=0;};
    image.onload=reposition;
    image.src='data:image/webp;base64,'+pages[page-1];
    if(image.complete)requestAnimationFrame(reposition);
    drawLinks(page);
    el('guide-page').alt=`Rendered page ${page} of ${data.page_count} — ${manifest.course_title}`;
    el('previous-page').disabled=page===1;el('next-page').disabled=page===data.page_count;
  }
  try { validate(state);redraw(); } catch(error){fail(error.message);document.querySelectorAll('button,input').forEach(n=>n.disabled=true);return;}
  document.querySelectorAll('[data-section]').forEach(input=>input.addEventListener('change',()=>{
    state.checked[input.dataset.section]=input.checked;
    if(input.checked)state.needs_review=state.needs_review.filter(id=>id!==input.dataset.section);
    changed();
  }));
  document.querySelectorAll('[data-read]').forEach(button=>button.addEventListener('click',()=>{
    const page=data.pages[button.dataset.read];
    if(page)showPage(page);else fail('No verified page mapping for that section. Use the guide contents or text-only search.');
  }));
  el('go-page').addEventListener('click',()=>{try{showPage(el('page-number').value);}catch(e){fail(e.message);}});
  el('save-copy').addEventListener('click',()=>{
    redraw();const clone=document.documentElement.cloneNode(true);
    clone.querySelector('#guide-page').removeAttribute('src');
    clone.querySelector('#page-links').replaceChildren();
    clone.querySelector('#page-number').setAttribute('value',el('page-number').value);
    clone.querySelectorAll('#page-zoom option').forEach(n=>n.toggleAttribute('selected',n.value===el('page-zoom').value));
    clone.querySelector('#section-filter').setAttribute('value','');
    clone.querySelectorAll('[hidden]').forEach(n=>{if(n.id!=='record-file')n.hidden=false;});
    clone.querySelector('#save-status').textContent='Saved state loaded. Changes stay in this tab until you use Save my copy.';
    clone.querySelector('#save-status').classList.remove('warning');
    download('<!doctype html>\n'+clone.outerHTML,'text/html;charset=utf-8',basename()+'_My_Study_Guide.html');
    dirty=false;el('save-status').textContent='A saved copy was requested. Keep the downloaded file; browser settings determine whether it is written. Your original file was not overwritten.';el('save-status').classList.remove('warning');
  });
  el('save-record').addEventListener('click',()=>{redraw();download(JSON.stringify({manifest,state,summary:metrics()},null,2),'application/json',basename()+'_progress.json');});
  el('import-record').addEventListener('click',()=>el('record-file').click());
  el('record-file').addEventListener('change',async()=>{
    const file=el('record-file').files[0];el('record-file').value='';if(!file)return;
    try{if(file.size>2*1024*1024)throw Error('Progress record is too large.');const incoming=JSON.parse(await file.text());const candidate=incoming.state||incoming;validate(candidate);
      if(!window.confirm('Replace the current in-tab checkmarks with this matching record? Save your existing copy first.'))return;
      state=structuredClone(candidate);changed();
    }catch(error){fail(error.message);}
  });
  el('reset-progress').addEventListener('click',()=>{
    if(!window.confirm('Clear self-reported checkmarks in this tab? Existing saved files will not be changed.'))return;
    for(const id of ids)state.checked[id]=false;changed();
  });
  el('section-filter').addEventListener('input',event=>{
    const q=event.target.value.trim().toLocaleLowerCase();document.querySelectorAll('li[data-item]').forEach(n=>n.hidden=!n.textContent.toLocaleLowerCase().includes(q));
    document.querySelectorAll('.unit').forEach(n=>n.hidden=Array.from(n.querySelectorAll('li')).every(r=>r.hidden));
  });
  window.addEventListener('beforeunload',event=>{if(dirty){event.preventDefault();event.returnValue='';}});
  el('previous-page').addEventListener('click',()=>showPage(Number(el('page-number').value)-1));
  el('next-page').addEventListener('click',()=>showPage(Number(el('page-number').value)+1));
  el('page-number').addEventListener('keydown',event=>{if(event.key==='Enter'){try{showPage(event.target.value);}catch(error){fail(error.message);}}});
  el('page-zoom').addEventListener('change',event=>{el('page-surface').style.width=event.target.value+'%';});
  try {
    if(!Array.isArray(pages)||pages.length!==data.page_count||pages.some(value=>typeof value!=='string'||!/^[A-Za-z0-9+/=]+$/.test(value)))throw Error('Page-image inventory is invalid.');
    if(!Array.isArray(pageLinks)||pageLinks.length!==pages.length||pageLinks.some(v=>!Array.isArray(v)||v.length>5000))throw Error('Page-link inventory is invalid.');
    showPage(Number(el('guide-page').dataset.page)||1);
  } catch(error){fail('Page viewer unavailable. Use the complete text alternative. '+error.message);}
})();
