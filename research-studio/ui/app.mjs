import {createExtensions, EXTRA_NAV} from './extensions.mjs';
import {VERSION, NATIVE_CHAT_WARNING, icon, GROUPS, VIEW_META, humanize, readableDate, statusTone, overview as overviewView, readingMarkup, readPreferences, writePreferences, TUTORIAL, readTourState, writeTourState, tourReducer, tourText} from './presentation.mjs';
// Real application view: all research records live in the Python controller.
const BASE='/api/apps/research-studio';
// Tour steps, How it works, field help and tooltips all come from TUTORIAL in
// presentation.mjs, the same source docs/TUTORIAL.md is generated from.
const WALKTHROUGH=TUTORIAL.tour;
const FIELD_HELP=TUTORIAL.fieldHelp;
const TIPS=TUTORIAL.tips;
const tipId=key=>'rs-tip-'+String(key).replace(/[^a-z0-9-]/gi,'-');
export const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function advertisedModels(payload){
 const rows=Array.isArray(payload)?payload:payload?.models;
 if(!Array.isArray(rows))return [];
 const seen=new Set();
 return rows.flatMap(row=>{
  const id=typeof row?.model_name==='string'&&row.model_name.trim()?row.model_name:row?.name;
  if(typeof id!=='string'||!id.trim()||seen.has(id))return [];
  seen.add(id);
  const title=typeof row.display_name==='string'?row.display_name:typeof row.displayName==='string'?row.displayName:id;
  return [{id,title}];
 });
}
const uid=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,'0')).join('');
const badge=(s,accent=false)=>`<span class="rs-badge ${accent?'accent':''} rs-tone-${statusTone(s)}">${esc(s)}</span>`;
const isAriaDisabled=el=>el?.getAttribute('aria-disabled')==='true';
const gated=id=>`aria-disabled="true" aria-describedby="${esc(id)}"`;
const btn=(id,label,primary=false,gate='')=>`<button class="rs-btn ${primary?'primary':''}" type="button" data-action="${id}" ${gate?gated(gate):''}>${esc(label)}</button>`;
const SAVE_ATTEMPT_FIRST='Save your attempt first. Reviews read the saved attempt, not unsaved text.';
const AUTONOMOUS_ONLY='Available in Autonomous research. Change Working mode at the top of the page to plan this run.';
const NO_ACTIVE_CANDIDATE='No candidate is active; the baseline prompt is already in use.';
const NOT_ELIGIBLE='This evaluation did not make the candidate eligible for promotion.';
const LOCKED_STEPS='Complete the current checkpoint to unlock the later steps.';
const FIRST_STEP='You are on the first step.';
// The run states in which each run control is available; the buttons and their reason line share them.
const RUN_CONTROLS={pause:['queued','running'],resume:['paused'],cancel:['queued','running','paused','pausing']};
// Gated controls reference the visible reason beside their group.
export function gateReason(id,text){return text?`<p id="${esc(id)}" class="rs-small rs-muted rs-gate-reason">${esc(text)}</p>`:'';}
export function runControlReason(status){const off=[['Pause','pause'],['Resume','resume'],['Cancel','cancel']].filter(([,k])=>!RUN_CONTROLS[k].includes(status)).map(([name])=>name);return off.length?`Unavailable while this run is ${String(status||'unknown')}: ${off.join(', ')}.`:'';}
const label=(name,title,type='text',value='',required=true)=>`<label class="rs-label" for="${name}">${esc(title)}</label><input class="rs-input" id="${name}" name="${name}" type="${type}" value="${esc(value)}" ${required?'required':''}>`;
const area=(name,title,value='',required=true)=>`<label class="rs-label" for="${name}">${esc(title)}</label><textarea class="rs-textarea" id="${name}" name="${name}" ${required?'required':''}>${esc(value)}</textarea>`;
const select=(name,title,options,current)=>`<label class="rs-label" for="${name}">${esc(title)}</label><select class="rs-select" id="${name}" name="${name}">${options.map(o=>`<option value="${esc(Array.isArray(o)?o[0]:o)}" ${(Array.isArray(o)?o[0]:o)===current?'selected':''}>${esc(Array.isArray(o)?o[1]:o)}</option>`).join('')}</select>`;
const check=(name,title)=>`<label class="rs-checkbox"><input type="checkbox" name="${name}" required>${esc(title)}</label>`;
// ``novalidate`` because the browser's own bubble is transient and easy to miss;
// submit() shows a persistent, announced message and focuses the first
// incomplete field instead (see the .rs-form-error slot below).
const form=(id,body,caption='Save')=>`<form data-form="${id}" novalidate>${body}<p class="rs-form-error" role="alert" hidden></p><div class="rs-row" style="margin-top:17px"><button class="rs-btn primary" type="submit">${esc(caption)}</button><span class="rs-dirty" aria-live="polite"></span></div></form>`;
const jsonbox=o=>`<details><summary>Inspect the exact record</summary><pre class="rs-pre">${esc(JSON.stringify(o,null,2))}</pre></details>`;
const link=(url,title)=>{try{const u=new URL(url);if(!['http:','https:'].includes(u.protocol))return esc(title);return `<a href="${esc(u.href)}" target="_blank" rel="noopener noreferrer">${esc(title)} ↗</a>`;}catch{return esc(title)}};
const NAV=[['overview','', 'Workspace'],['guide','◉','Learn by doing'],['evidence','⌕','Evidence'],['methods','▤','Methods'],['experiments','△','Experiments'],['runs','↻','Research runs'],['manuscript','▧','Manuscript'],['learning','◇','Learning record'],['improve','✧','Improve the harness'],['library','▦','Reference library'],['activity','≡','Activity & diagnostics']];

NAV.splice(1,0,EXTRA_NAV[0]); NAV.splice(3,0,EXTRA_NAV[1]); NAV.push(EXTRA_NAV[2]);

export function tourStorage(browser){
 let useSession=false;
 return {
  getItem(key){
   // A previous local write can fail even when reads still work. Resume the
   // state saved after that failure in this tab before reading an older value.
   try {
    const saved=browser.sessionStorage?.getItem(key);
    if(saved!=null){useSession=true;return saved;}
   } catch {}
   try {
    const local=browser.localStorage;
    if(local)return local.getItem(key);
   } catch {}
   useSession=true;
   return null;
  },
  setItem(key,value){
   if(!useSession){
    try {
     const local=browser.localStorage;
     if(local){local.setItem(key,value);return;}
    } catch {}
    useSession=true;
   }
   browser.sessionStorage.setItem(key,value);
  }
 };
}

export function mountStudio(root,{api,host=false,navigate=()=>{},openConversation=null,isActive=()=>true}){
 let state={projects:[],snapshot:null,curriculum:null,methods:{},view:'guide',phase:null,health:null,catalog:[],error:'',presentationError:'',busy:false,lesson:null,dialog:null,modelRoster:{status:'idle',items:[],error:''}};
 let refreshSeq=0;
 let disposed=false,dirty=false,timer=null,noticeTimer=null,dialogTrigger=null,lastFocus=null,navOpen=false,modelRequest=0;
 const nativeChatWarningId='rs-native-chat-warning-'+uid();
 const drafts=new Map(),dialogDrafts=new Map(),draftInfo=new Map();
 let preferenceStorage=null;
 try {preferenceStorage=window.localStorage;} catch {}
 const preferences=readPreferences(preferenceStorage);
 const tourProgress=tourStorage(window);
 let tour=readTourState(tourProgress);
 function setTour(event){tour=tourReducer(tour,event,WALKTHROUGH.length);writeTourState(tourProgress,tour);refreshTourSlot();}
 let tipEl=null,tipTarget=null,tipShowTimer=null,tipHideTimer=null,tipSuppressed=false;
 root.dataset.appearance=preferences.appearance;
 root.dataset.focus=String(preferences.focus);
 const media=window.matchMedia('(prefers-color-scheme: dark)');
 let hostTheme=root.dataset.theme||'light';
function applyAppearance(){
  // The selected mode has to stay published too: studio.css styles the explicit
  // light/dark palettes from [data-appearance] (host-independent) and lets Auto
  // inherit the host palette. Writing it only at boot left the attribute stale
  // after "Change appearance", so the explicit palettes never applied, and after
  // "Follow the … appearance" the old explicit palette stayed applied.
  root.dataset.appearance=preferences.appearance;
  root.dataset.theme=preferences.appearance==='auto'?(host?hostTheme:(media.matches?'dark':'light')):preferences.appearance;
  const probe=document.createElement('span');probe.style.cssText='position:absolute;visibility:hidden;color:var(--rs-accent)';root.appendChild(probe);
  const rgb=getComputedStyle(probe).color.match(/[\d.]+/g)?.slice(0,3).map(Number);probe.remove();
  if(rgb?.length===3){const linear=rgb.map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;});const luminance=linear[0]*.2126+linear[1]*.7152+linear[2]*.0722;root.style.setProperty('--rs-on-accent',luminance>.179?'#000000':'#ffffff');}
 }

 applyAppearance();
 const themeObserver=new MutationObserver(()=>{if(host&&root.dataset.hostTheme){hostTheme=root.dataset.hostTheme;applyAppearance();}});
 themeObserver.observe(root,{attributes:true,attributeFilter:['data-host-theme']});
 const mediaChanged=()=>applyAppearance();media.addEventListener('change',mediaChanged);
 const presentationReady=()=>{applyAppearance();if(state.presentationError){state.presentationError='';if(!disposed&&!state.loading){saveDrafts();render();}}};
 const presentationFailed=()=>{state.presentationError='The Studio stylesheet could not load. Check the served ui/studio.css path; your research records are unchanged.';if(!disposed&&!state.loading){saveDrafts();render();}};
 root.addEventListener('rs:presentation-ready',presentationReady);root.addEventListener('rs:presentation-failed',presentationFailed);
 const NAV_KEYS=new Set(NAV.map(n=>n[0]));
 state.manuscriptSection='methods';
 state.catalogQuery='';state.catalogCategory='all';state.message='';state.loading=true;
 function rememberPreferences(){writePreferences(preferenceStorage,preferences);}
 function valuesOf(f){const values={};f.querySelectorAll('[name]').forEach(n=>{if(n.type==='file')return;values[n.name]=n.type==='checkbox'?n.checked:n.multiple?Array.from(n.selectedOptions,o=>o.value):n.value;});return values;}
 function setValues(f,values){f.querySelectorAll('[name]').forEach(n=>{if(n.type==='file'||!(n.name in values))return;const v=values[n.name];if(n.type==='checkbox')n.checked=v===true||v==='on';else if(n.multiple)Array.from(n.options).forEach(o=>o.selected=Array.isArray(v)&&v.includes(o.value));else n.value=v;});}
 const dialogKey=()=>`${project()?.id||'new'}:${state.dialog?.type||''}:${state.dialog?.record?.id||state.dialog?.candidate_id||state.dialog?.claim_id||''}`;
 function captureDialog(){const f=root.querySelector('dialog form');if(f&&state.dialog&&f.dataset.dirty){
  const values=valuesOf(f),prior=state.dialog.values?.model??dialogDrafts.get(dialogKey())?.model;
  if(host&&modelDialogTypes.has(state.dialog.type)){
   const model=f.elements.model;
   if(state.modelRoster.status!=='ready'){
    if(prior!==undefined)values.model=prior;else delete values.model;
   }else if(!model?.value&&prior&&!Array.from(model?.options||[]).some(option=>option.value===prior))values.model=prior;
  }
  state.dialog.values=values;dialogDrafts.set(dialogKey(),values);
 }}
 function updateDirty(){dirty=drafts.size>0||dialogDrafts.size>0;}
 function captureFocus(){const el=document.activeElement;return root.contains(el)?{key:el.dataset.rsFocus,start:el.selectionStart,end:el.selectionEnd}:null;}
 function returnFocus(f){const el=f?.key?root.querySelector('[data-rs-focus="'+CSS.escape(f.key)+'"]'):null;if(el&&!el.disabled){el.focus({preventScroll:true});if(typeof f.start==='number'&&el.setSelectionRange&&['textarea','input'].includes(el.localName)){try{el.setSelectionRange(f.start,f.end);}catch{}}}else root.querySelector('.rs-title')?.focus({preventScroll:true});}

 const project=()=>state.snapshot?.project;
 const records=k=>state.snapshot?.records.filter(r=>r.kind===k)||[];
 const latest=k=>records(k).at(-1);
 const ph=()=>state.phase??Math.min(project()?.phase||0,11);
 const attempt=()=>records('attempt').filter(r=>r.phase===ph()).at(-1);
 const feedback=()=>records('feedback').filter(r=>r.attempt_id===attempt()?.id).at(-1);
 const keyDraft=()=>`${project()?.id||''}:${project()?.scope_revision||0}:${state.view}:${ph()}`+(state.view==='manuscript'?':'+state.manuscriptSection:'')+(['practice','documents'].includes(state.view)?`:${state.practiceModule||'arithmetic'}:${state.documentViewer?.id||''}:${state.documentPage||1}`:'');
 const draftKey=f=>f.dataset.draftKey||(keyDraft()+':'+f.dataset.form);
 const saveDrafts=()=>{root.querySelectorAll('main form[data-form]').forEach(f=>{if(f.dataset.dirty){const v=valuesOf(f);if(f.dataset.form==='manuscript')v.section=f.dataset.editorSection||state.manuscriptSection;drafts.set(draftKey(f),v);draftInfo.set(draftKey(f),f._studioDraftInfo||{project:project()?.title,scope:project()?.scope_revision,view:VIEW_META[state.view]?.[0],phase:ph()+1,form:f.dataset.form});}});updateDirty();};
 const restoreDrafts=()=>{root.querySelectorAll('main form[data-form]').forEach(f=>{f.dataset.draftKey=keyDraft()+':'+f.dataset.form;f._studioDraftInfo={project:project()?.title,scope:project()?.scope_revision,view:VIEW_META[state.view]?.[0],phase:ph()+1,form:f.dataset.form};if(f.dataset.form==='manuscript')f.dataset.editorSection=state.manuscriptSection;const v=drafts.get(draftKey(f));if(!v)return;f.dataset.dirty='true';setValues(f,v);const message=f.querySelector('.rs-dirty');if(message)message.textContent='Unsaved · kept in this tab';});updateDirty();};
 function noticeHTML(){return state.message?`<div class="rs-toast" role="status" aria-live="polite">${icon('check')}<span>${esc(state.message)}</span><button type="button" class="rs-icon-btn" data-action="dismiss-notice" aria-label="Dismiss notification">${icon('close')}</button></div>`:'';}
 function toast(message){state.message=message;clearTimeout(noticeTimer);root.querySelector('.rs-toast')?.remove();root.insertAdjacentHTML('beforeend',noticeHTML());noticeTimer=setTimeout(()=>{state.message='';root.querySelector('.rs-toast')?.remove();},6000);}
  async function refresh(renderIt=true){
  if(project()){
   const pid=project().id,seq=++refreshSeq;
   const snap=await api.get(BASE+'/projects/'+pid+'?phase='+ph()+'&module='+encodeURIComponent(state.practiceModule||'arithmetic'));
   // Apply only the newest answer for the still-selected project.
   if(seq===refreshSeq&&project()?.id===pid)state.snapshot=snap;
  }
  if(typeof ext!=='undefined')await ext.load();
  if(renderIt&&!disposed)render();
 }
 async function command(action,payload){
  const r=await api.post(BASE+'/command',{project_id:project().id,action,payload,revision:project().revision,key:uid()});
  await refresh(false);return r.result;
 }
 async function work(fn){
  if(state.busy||disposed)return;
  saveDrafts();captureDialog();lastFocus=captureFocus();
  state.busy=true;state.error='';root.setAttribute('aria-busy','true');
  const disabledByWork=[...root.querySelectorAll('button,select,input,textarea')].filter(el=>!el.disabled);
  disabledByWork.forEach(el=>el.disabled=true);
  root.insertAdjacentHTML('beforeend',`<div class="rs-busy" role="status">${icon('clock')}Working with the controller…</div>`);
  try{await fn();}catch(e){state.error=e.message||String(e);state.errorDialog=state.dialog?.type||null;try{await refresh(false)}catch{}}
  finally{
   state.busy=false;root.removeAttribute('aria-busy');
   if(!disposed){
    try{render();}
    catch(renderError){
     // render() is the only thing that replaces the DOM holding the busy overlay
     // and the controls disabled above, so a throw there used to wedge the whole
     // UI: "Working with the controller…" forever, every control disabled, and
     // the error visible only as an unhandled rejection. Clear the busy state and
     // surface the reason instead.
     state.error=state.error||(renderError&&renderError.message)||String(renderError);
     const overlay=root.querySelector('.rs-busy');if(overlay)overlay.remove();
     disabledByWork.forEach(el=>{if(el.isConnected)el.disabled=false;});
     state.dialog=null;root.querySelector('dialog')?.remove();
     root.querySelector('.rs-render-error')?.remove();
     root.insertAdjacentHTML('afterbegin',`<div role="alert" class="rs-banner rs-error rs-render-error">${icon('warning')}<div><strong>This view could not be displayed.</strong><p>${esc(state.error)}</p><span class="rs-small">Your records are unchanged. Open another view, or reload the app.</span></div></div>`);
    }
   }
  }
 }
 // Preselect the model every Research Studio agent is configured with
 // (agents/*.json "model"; tests/test_r24_ui_picks.py keeps the two equal). No
 // provider-specific id is hardcoded: a pinned id this gateway does not advertise
 // would preselect a model it cannot serve. The chooser still lists every
 // advertised model, and the plan sends the one the operator picked.
 const DEFAULT_MODEL='auto';
 const jobDefaults=()=>({max_calls:3,seconds:600,tokens:4000,model:DEFAULT_MODEL});
 const modelDialogTypes=new Set(['feedback-model','research','campaign','evaluate-v3','improve','write','triage']);
 function modelField(title){
  const roster=state.modelRoster;
  if(!host)return select('model',title,[['auto','Auto — Kiro chooses per task']],'auto')+'<p class="rs-field-note">The standalone controller cannot list KiroCrew models. Open the app in KiroCrew to choose an advertised model.</p>';
  if(roster.status==='loading')return '<label class="rs-label" for="model">'+esc(title)+'</label><select class="rs-select" id="model" name="model" disabled><option>Loading available models…</option></select><p class="rs-field-note rs-model-status" role="status">Reading the current KiroCrew model list.</p>';
  if(roster.status!=='ready')return '<label class="rs-label" for="model">'+esc(title)+'</label><select class="rs-select" id="model" name="model" disabled><option>Models unavailable</option></select><p class="rs-field-note rs-model-status" role="status">'+esc(roster.error||'KiroCrew did not advertise a usable model.')+'</p>'+btn('refresh-models','Retry model list');
  return select('model',title,[['auto','Auto — Kiro chooses per task'],...roster.items.filter(m=>m.id!=='auto').map(m=>[m.id,m.title===m.id?m.id:m.title+' · '+m.id])],DEFAULT_MODEL)+'<p class="rs-field-note">Choose the exact model advertised by this gateway. Auto lets Kiro choose per task; it is not the host default. This choice does not grant provider access.</p>'+btn('refresh-models','Refresh model list');
 }
 function openModelDialog(type,extra={}){
  if(state.dialog?.type===type)captureDialog();
  const request=++modelRequest;
  state.dialog={type,...extra};
  if(!host){state.modelRoster={status:'standalone',items:[],error:''};renderDialog();return;}
  state.modelRoster={status:'loading',items:[],error:''};renderDialog();
  void api.get('/api/models',{redirect:'error'}).then(payload=>{
   if(disposed||request!==modelRequest)return;
   const items=advertisedModels(payload);
   state.modelRoster=items.length?{status:'ready',items,error:''}:{status:'empty',items:[],error:'KiroCrew returned no selectable models. Check the configured backend, then retry.'};
  }).catch(error=>{if(!disposed&&request===modelRequest)state.modelRoster={status:'error',items:[],error:'Could not load the KiroCrew model list: '+(error?.message||String(error))};}).finally(()=>{
   if(!disposed&&request===modelRequest&&state.dialog?.type===type){
    const kept=captureFocus();renderDialog();
    const el=kept?.key&&root.querySelector('dialog [data-rs-focus="'+CSS.escape(kept.key)+'"]');
    if(el&&!el.disabled){el.focus({preventScroll:true});try{if(typeof kept.start==='number'&&el.setSelectionRange)el.setSelectionRange(kept.start,kept.end);}catch{}}
   }
  });
 }
 async function plan(kind,spec){const p=await command('job.plan',{kind,spec});state.dialog={type:'plan',record:p};}
 function openDialog(body){
  const old=root.querySelector('dialog');if(old?.open)old.close();old?.remove();
  const d=document.createElement('dialog');d.className='rs-dialog';d.innerHTML=body;
  const heading=d.querySelector('h2');if(heading){heading.id='rs-dialog-title';heading.tabIndex=-1;d.setAttribute('aria-labelledby',heading.id);}else d.setAttribute('aria-label','Research Studio dialog');
  d.setAttribute('aria-modal','true');root.appendChild(d);
  d.addEventListener('cancel',e=>{e.preventDefault();closeDialog();});
  // Keep focus in this app-owned dialog, including a keyboard wrap from its
  // last control. Native dialog implementations may otherwise focus the page.
  d.addEventListener('keydown',e=>{
   if(e.key!=='Tab')return;
   const controls=[...d.querySelectorAll('button,input,select,textarea,a[href],summary,[tabindex="0"]')].filter(el=>!el.disabled&&el.type!=='hidden'&&el.getClientRects().length);
   if(!controls.length){e.preventDefault();heading?.focus();return;}
   const first=controls[0],last=controls.at(-1),active=document.activeElement;
   if(e.shiftKey&&(active===first||!controls.includes(active))){e.preventDefault();last.focus();}
   else if(!e.shiftKey&&(active===last||!controls.includes(active))){e.preventDefault();first.focus();}
  });
  d.showModal();if(heading)heading.focus({preventScroll:true});
 }
 function closeDialog(){
  if(state.busy)return;
  captureDialog();const key=dialogKey(),wasTour=state.dialog?.type==='tour';state.dialog=null;hideTip();const d=root.querySelector('dialog');if(d?.open)d.close();d?.remove();updateDirty();
  refreshTourSlot();suppressTips();
  const resume=wasTour&&root.querySelector('.rs-tour-slot [data-action=tour-resume]');
  if(resume&&!root.querySelector('[data-rs-focus="'+CSS.escape(dialogTrigger||'')+'"]'))resume.focus({preventScroll:true});else returnFocus({key:dialogTrigger});dialogTrigger=null;
  if(dialogDrafts.has(key))toast('Unsubmitted dialog text is kept in this tab. It is not saved to the project.');
 }
 function navButton(id){const n=NAV.find(x=>x[0]===id);const countKey={evidence:'source',experiments:'run',manuscript:'manuscript',runs:'job'}[id];const count=countKey?(state.snapshot?.record_counts?.[countKey]??records(countKey).length):null;return `<button type="button" data-view="${id}" ${state.view===id?'aria-current="page"':''} class="${state.view===id?'active':''}">${icon(id)}<span>${esc(n[2])}</span>${count?`<span class="rs-nav-count">${count}</span>`:''}</button>`;}
 function frame(content){const p=project(),errorText=state.error||state.presentationError;return `
 <a class="rs-skip" href="#rs-main">Skip to research workspace</a>
 <div class="rs-shell"><aside class="rs-sidebar" id="rs-sidebar" aria-label="Research Studio navigation">
  <div class="rs-brand-row"><span class="rs-brand-mark">${icon('studio')}</span><div><div class="rs-brand">Research Studio</div><div class="rs-kicker">A research apprenticeship</div></div></div>
  <div class="rs-project-box"><label class="rs-label" for="project-select">PROJECTS</label><select class="rs-project" id="project-select"><option value="">Choose a project</option>${state.projects.map(x=>`<option value="${x.id}" ${p?.id===x.id?'selected':''}>${esc(x.title)}</option>`).join('')}</select><div class="rs-project-actions">${btn('new-project','＋ New project')}${p?`<button class="rs-icon-btn" type="button" data-action="edit-project" aria-label="Edit project details" title="Edit project details">${icon('methods')}</button>`:''}<button class="rs-icon-btn" type="button" data-action="jump" aria-label="Find a view or project" title="Find a view or project (Alt+/)">${icon('search')}</button></div></div>
  <nav class="rs-nav" aria-label="Studio views">${GROUPS.map(group=>`<div class="rs-nav-group"><div class="rs-nav-heading">${esc(group.title)}</div>${group.views.map(navButton).join('')}</div>`).join('')}</nav>
  <div class="rs-sidebar-footer"><div class="rs-runtime"><span class="rs-status-dot"></span><div><strong>${host?'KiroCrew surface':'Local controller'}</strong><span>${host?'Host acceptance still required':'Project records in SQLite'}</span></div></div><div class="rs-row rs-between"><button type="button" class="rs-btn rs-appearance" data-action="theme" aria-label="Change appearance" title="Change appearance">${icon(root.dataset.theme==='dark'?'moon':'sun')}<span>Appearance</span></button><button type="button" class="rs-icon-btn" data-action="help" aria-label="Open workspace help">${icon('help')}</button></div><div class="rs-bottom-note">v${VERSION} · No automatic publication</div></div>
 </aside>
 <div class="rs-main-shell"><div class="rs-topbar"><div class="rs-row"><button class="rs-icon-btn rs-mobile-toggle" type="button" data-action="navigation" aria-label="${navOpen?'Close':'Open'} navigation" aria-controls="rs-sidebar" aria-expanded="${navOpen}">${icon(navOpen?'close':'menu')}</button><span class="rs-breadcrumb">Studio ${icon('chevron')} <strong>${esc(VIEW_META[state.view]?.[0]||'Workspace')}</strong></span></div><div class="rs-row">${dirty?`<button type="button" class="rs-btn rs-drafts-trigger" data-action="review-drafts">${icon('manuscript')}Unsaved drafts</button>`:`<span class="rs-save-state">${icon('shield')} ${host?'Host storage':'Local research records'}</span>`}<button type="button" class="rs-btn rs-how-trigger" data-action="help">How it works</button><button type="button" class="rs-icon-btn" data-action="jump" aria-label="Jump to a view or project" title="Jump to a view or project (Alt+/)">${icon('search')}</button><button type="button" class="rs-icon-btn" data-action="focus" aria-label="${preferences.focus?'Exit':'Enter'} focus mode" aria-pressed="${preferences.focus}" title="${preferences.focus?'Exit':'Enter'} focus mode">${icon('focus')}</button></div></div>
 <main id="rs-main" class="rs-content" tabindex="-1"><header class="rs-header"><div class="rs-heading-copy"><div class="rs-kicker">${esc(VIEW_META[state.view]?.[0]||'Workspace')} ${p?'<span class="rs-divider-dot">/</span> '+esc(state.methods[p.method]?.label||p.method):''}</div><h1 class="rs-title" tabindex="-1">${esc(p?.title||'An idea deserves an investigation.')}</h1><p class="rs-project-question">${p?esc(p.question):'Learn the method. Do the work. Preserve what you discover.'}</p></div><div class="rs-header-controls">${p?`<label for="mode-select" class="rs-kicker">Working mode</label><select class="rs-select" id="mode-select"><option value="guided" ${p.mode==='guided'?'selected':''}>Learn by doing</option><option value="assisted" ${p.mode==='assisted'?'selected':''}>Assisted research</option><option value="autonomous" ${p.mode==='autonomous'?'selected':''}>Autonomous research</option></select><span class="rs-small rs-muted">${p.mode==='autonomous'?'Agent outputs, no learner credit':'You attempt. Review. Revise.'}</span>`:''}</div></header>
 ${p?.archived_at?`<div class="rs-banner" role="status">${icon('folder')}<div>This project is archived. Restore it in Data & recovery before changing records.</div></div>`:''}
 ${errorText?`<div role="alert" class="rs-banner rs-error">${icon('warning')}<div><strong>The action could not be completed.</strong><p>${esc(errorText)}</p><span class="rs-small">Your unsubmitted text is kept in this tab. Check the issue before retrying a write.</span></div><button type="button" class="rs-icon-btn" data-action="dismiss-error" aria-label="Dismiss error">${icon('close')}</button></div>`:''}
 <div class="rs-tour-slot">${tourBanner()}</div>
 <div class="rs-view" data-current-view="${state.view}">${content}</div><footer class="rs-footer">${icon('shield')} <span>Evidence before conclusions. Model output is provisional. Nothing is published automatically.</span></footer></main></div></div>${noticeHTML()}`;}
  function connectionCard(){return `<section class="rs-card rs-connection-error"><div class="rs-empty-icon">${icon('warning')}</div><h2>Connection needs attention</h2><p role="alert">${esc(state.bootError)}</p><p>For standalone use, reopen the private URL printed by the server. For KiroCrew, check that the app is enabled and your dashboard session is authenticated.</p>${btn('retry-connection','Retry connection',true)}<p class="rs-small rs-muted">No project state has been invented or replaced.</p></section>`;}
  function welcome(){return `<section class="rs-card rs-overview-hero rs-welcome"><div class="rs-overview-copy"><span class="rs-kicker">Your private research workspace</span><h2>Learn the method.<br><em>Make it your own.</em></h2><p>Start with a question. Build a defensible answer, one clear step at a time—with your sources, experiments, and writing in one place.</p><div class="rs-row">${btn('new-project','Create your first project',true)}${btn('help','Show me how it works')}${btn('import','Import a private archive')}</div><div class="rs-inline-note">${icon('shield')}No live model or external account is required for offline practice.</div></div><div class="rs-welcome-path">${[['01','Ask a better question','Define what would count as an answer.'],['02','Investigate with evidence','Read, test, challenge, and record.'],['03','Explain what you found','Write a paper you can defend.']].map(([n,t,c])=>`<div><span>${n}</span><h3>${t}</h3><p>${c}</p></div>`).join('')}</div></section><div class="rs-welcome-cards"><section class="rs-card">${icon('guide')}<h3>You do the thinking</h3><p>Lessons and hints support your attempts. Assisted work never becomes independent mastery.</p></section><section class="rs-card">${icon('experiments')}<h3>Actual experiments</h3><p>Fixed sampling and Iris studies produce recorded, reproducible results—not simulated dashboards.</p></section><section class="rs-card">${icon('improve')}<h3>Deliberate improvement</h3><p>Evaluate a scoped prompt change, review its evidence, approve it, and retain a rollback path.</p></section></div>`;}
 function overview(){return overviewView({project:project(),snapshot:state.snapshot,steps:state.curriculum.steps,records});}
  function guide(){const p=project(),s=state.curriculum.steps[ph()],a=attempt(),f=feedback();const complete=p.phase===12;
 if(p.mode==='autonomous')return `<section class="rs-card rs-hero"><span class="rs-kicker">Autonomous research</span><h2>Delegate the investigation.<br>Keep the judgment.</h2><p>Autonomous runs produce drafts and records, not learner credit. They have explicit call and wall-clock budgets. Source search returns bibliographic metadata—not silently invented full-text findings.</p>${btn('research-plan','Plan a synthesis workflow',true)} ${btn('open-runs','Inspect runs')}</section>`;
 return `<div class="rs-grid"><div class="rs-stack"><section class="rs-card rs-hero rs-guide-hero"><div class="rs-row rs-between"><span class="rs-kicker">Your next checkpoint</span><span class="rs-step-tag">${String(ph()+1).padStart(2,'0')} <span>/ 12</span></span></div><h2>${esc(s.title)}</h2><p class="rs-hero-task">${esc(s.task)}</p><div class="rs-workflow-strip" aria-label="Checkpoint process"><span class="${!a?'current':''}">01 <b>Understand</b></span><span class="${a&&!f?'current':''}">02 <b>Attempt</b></span><span class="${f?'current':''}">03 <b>Review & revise</b></span><span>04 <b>Advance</b></span></div><div class="rs-row" style="margin-top:18px">${btn('lesson','Read the explanation')}${btn('hint','Give me one small step')}${btn('example','Study a worked example')}</div></section>${state.lesson?`<section class="rs-card"><div class="rs-row rs-between"><h2>${esc(state.lesson.title)}</h2>${badge('Assistance recorded')}</div><div class="rs-reading">${esc(state.lesson.content)}</div></section>`:''}<section class="rs-card"><div class="rs-row rs-between"><h2>Your attempt</h2>${badge(a?'Saved attempt':'You do the work',true)}</div>${form('attempt',area('content','Explain your reasoning; show the intermediate steps.',a?.content||''),'Save my attempt')}<hr class="rs-divider"><div class="rs-row">${btn('structural','Run structural check',false,!a&&'rs-gate-attempt')}${btn('model-feedback','Ask the mentor to evaluate',false,!a&&'rs-gate-attempt')}${btn('external-feedback','Record an external review',false,!a&&'rs-gate-attempt')}</div>${gateReason('rs-gate-attempt',!a&&SAVE_ATTEMPT_FIRST)}<p class="rs-small rs-muted">The structural check only checks record shape. Model and external feedback remain provisional; no keyword score is presented as mastery.</p></section>${f?`<section class="rs-card"><div class="rs-row rs-between"><h2>Review and iterate</h2>${badge(f.origin)}</div><p>${esc(f.summary)}</p><div class="rs-table-wrap"><table class="rs-table"><thead><tr><th>Criterion</th><th>Assessment</th></tr></thead><tbody>${f.criteria.map(c=>`<tr><td>${esc(c.criterion)}</td><td>${c.score===null?'Not assessed':c.score+'/4'} · ${esc(c.comment)}</td></tr>`).join('')}</tbody></table></div><p><strong>Transfer question:</strong> ${esc(f.next_question)}</p>${form('advance',area('reflection','What did you revise or learn? What remains uncertain?')+check('acknowledge','I reviewed the criteria. This records guided practice, not independent mastery.'),ph()===11?'Complete this practice project':'Accept review and advance')}</section>`:''}</div><aside class="rs-stack rs-aside"><section class="rs-card rs-journey-card"><div class="rs-section-heading">${icon('guide')}<h3>Project progression</h3></div><div class="rs-progress" role="progressbar" aria-label="Guided checkpoints completed" aria-valuemin="0" aria-valuemax="12" aria-valuenow="${p.phase}"><span style="width:${p.phase/12*100}%"></span></div><div class="rs-row rs-between"><span>${p.phase}/12 checkpoints</span>${badge(complete?'Practice complete':'In progress')}</div>${state.curriculum.steps.map((x,i)=>`<button class="rs-step ${i===ph()?'current':''} ${i<p.phase?'complete':''}" ${i===ph()?'aria-current="step"':''} type="button" data-phase="${i}" ${i>p.phase?gated('rs-gate-checkpoints'):'title="'+esc(x.goal)+'"'}><span>${i<p.phase?'✓':i+1}</span>${esc(x.title)}</button>`).join('')}${gateReason('rs-gate-checkpoints',p.phase<11&&LOCKED_STEPS)}</section><section class="rs-card"><h3>Two different outcomes</h3><p><strong>Research:</strong> ${records('run').length} execution records, ${records('claim').length} claims.</p><p><strong>Learning:</strong> ${p.phase} guided checkpoints.</p>${badge('Independent competence: not certified')}<hr class="rs-divider"><p class="rs-small">Revising an earlier attempt invalidates later progression. Your previous work stays in the audit record.</p></section><section class="rs-card"><h3>Native supervision</h3><p class="rs-small rs-muted">Link this project to KiroCrew’s real folders and a registered mentor session. Existing unrelated folders stay untouched.</p>${btn('native',p.binding?.slot_key?'Open native mentor session':'Create native project link',true)}<p class="rs-small rs-muted">${esc(p.binding?.slot_key||'Not linked')}</p></section></aside></div>`;
 }
 function evidence(){return `<div class="rs-two"><section class="rs-card"><h2>Record an inspected source</h2><p class="rs-small rs-muted">A URL is not a verified claim. Preserve access level, passage, location and limitations.</p>${form('source',label('title','Source title')+label('url','Source URL','url')+label('doi','DOI (optional)','text','',false)+select('access','Material you actually inspected',[['metadata','Bibliographic metadata only'],['abstract','Abstract'],['full_text','Full text'],['provided_material','Material provided to me']],'metadata')+area('passage','Relevant passage (optional)','',false)+label('location','Page, section, or material location (needed with a passage)','text','',false)+label('license','Access/license note','text','unknown — do not redistribute full text')+area('limitations','What this does not establish','',false))}<hr class="rs-divider">${btn('metadata-plan','Search Crossref metadata')}</section><section class="rs-card"><h2>Sources and claims</h2><div class="rs-list">${records('source').slice().reverse().map(r=>`<article class="rs-record">${badge(r.access)}<h3>${link(r.url,r.title)}</h3><p class="rs-small">${esc(r.limitations)}</p>${r.passage?`<p class="rs-reading">${esc(r.passage)}</p>`:''}<span class="rs-small rs-muted">${esc(r.location)}</span><button class="rs-btn" data-source-status="${r.id}">Record correction / retraction status</button>${r.retracted?badge('Marked retracted'):''}${jsonbox(r)}</article>`).join('')||'<div class="rs-empty">No sources recorded yet.</div>'}</div><hr class="rs-divider">${btn('new-claim','Link a claim to evidence',true)}${records('claim').map(r=>`<article class="rs-record"><h3>${esc(r.statement)}</h3><p class="rs-small">${esc(r.limitations)}</p>${badge(r.relation)}<p class="rs-small">${r.source_ids.length} source links · ${r.run_ids.length} execution links</p><button class="rs-btn" data-triage="${r.id}">Request evidence triage</button>${jsonbox(r)}</article>`).join('')}</section></div>`}
 function methods(){const m=state.methods[project().method];return `<div class="rs-grid"><section class="rs-card"><h2>Prospective protocol</h2><p class="rs-small rs-muted">Saving a new protocol invalidates later learning gates and pending scope approvals. Old versions remain preserved.</p>${form('protocol',area('content','What will you do, and why does it answer the question?',latest('protocol')?.content||'')+label('primary_outcome','Primary outcome', 'text',latest('protocol')?.primary_outcome||'')+label('stopping_rule','Stopping rule','text',latest('protocol')?.stopping_rule||''),'Save protocol revision')}${records('protocol').map(jsonbox).join('')}<hr class="rs-divider">${btn('investigation','Record a non-computational investigation')}${records('investigation').map(jsonbox).join('')}</section><aside class="rs-stack"><section class="rs-card"><h3>${esc(m.label)}</h3>${m.requirements.map(x=>`<p class="rs-small">□ ${esc(x)}</p>`).join('')}<hr class="rs-divider"><p class="rs-small rs-muted">${esc(m.not_claimed)}</p><button class="rs-btn" data-method="${project().method}">Read the complete method pack</button></section><section class="rs-card"><h3>A capability is missing?</h3><p class="rs-small">Request a tool, dataset, expert review or resource. No installation, purchase or account change is automatic.</p>${btn('capability','Create a capability request')}</section></aside></div>`}
 function experiments(){return `<div class="rs-two"><section class="rs-card"><span class="rs-kicker">Actual offline calculation</span><h2 style="margin-top:8px">Sampling and uncertainty</h2><p class="rs-small">Compare the variability of sample means. Fixed Python code, synthetic standard-normal draws, a recorded seed and all generated means. No LLM is required.</p>${form('sampling',label('n_small','Small sample size','number',25)+label('n_large','Large sample size','number',100)+label('repetitions','Repetitions','number',500)+label('seed','Random seed','number',2026),'Review experiment plan')}<hr class="rs-divider"><h3>Real-data reproducibility study</h3><p class="rs-small">Iris: recorded data provenance, train-only preprocessing, a fixed baseline and repeated stratified holdouts. Historical teaching dataset, not a new discovery.</p>${btn('iris-plan','Plan the Iris study')}<hr class="rs-divider"><h3>Approved custom code</h3><p class="rs-small rs-muted">Optional Docker execution: exact local image ID, no network, no host mounts, read-only root and bounded resources. Never falls back to running your code in the gateway.</p>${btn('docker','Prepare a container experiment')}</section><section class="rs-card"><h2>Execution records</h2>${records('run').slice().reverse().map(r=>`<article class="rs-record"><div class="rs-row">${badge(r.status,true)}${badge(r.synthetic?'Synthetic':'Review data provenance')}</div><h3>${esc(r.tool)} · ${esc(r.finished_at)}</h3>${r.tool==='sampling'?`<div class="rs-metrics"><div><span class="rs-small rs-muted">Observed ratio</span><strong style="display:block;font-size:26px">${r.output.observed_ratio.toFixed(4)}</strong></div><div><span class="rs-small rs-muted">Predicted ratio</span><strong style="display:block;font-size:26px">${r.output.theoretical_ratio.toFixed(4)}</strong></div></div><div class="rs-sd-chart" role="group" aria-label="Observed standard deviations of repeated sample means"><div>n = ${r.input.n_small}: ${r.output.sd_small.toFixed(4)}<span style="width:${Math.min(100,100/Math.max(1,r.output.observed_ratio))}%"></span></div><div>n = ${r.input.n_large}: ${r.output.sd_large.toFixed(4)}<span style="width:${Math.max(1,Math.min(100,r.output.observed_ratio*100))}%"></span></div></div><p class="rs-small">Under independence and common finite variance: SE = σ/√n.</p>`:''}<p class="rs-small rs-muted">Code SHA-256: <code>${esc(r.code_sha256)}</code></p>${jsonbox(r)}<button class="rs-btn" data-exact="${r.id}">Inspect complete execution</button></article>`).join('')||'<div class="rs-empty">No experiment has run yet. Plans are not execution results.</div>'}</section></div>`}
 function runs(){return `<div class="rs-stack"><section class="rs-card rs-hero"><div class="rs-row rs-between"><div><span class="rs-kicker">Bounded orchestration</span><h2>Keep every run inspectable.</h2></div><div class="rs-row">${btn('campaign-plan','Plan an evidence-producing campaign',true,project().mode!=='autonomous'&&'rs-gate-mode')}${btn('research-plan','Plan a synthesis workflow',false,project().mode!=='autonomous'&&'rs-gate-mode')}</div></div>${gateReason('rs-gate-mode',project().mode!=='autonomous'&&AUTONOMOUS_ONLY)}<p>Native model calls use named restricted agents. Search, synthesis and criticism are separate records. A failed or unavailable provider never becomes a simulated success. Pause takes effect at a safe step boundary.</p></section>${records('job').slice().reverse().map(j=>{const reasonId='rs-gate-job-'+j.id;return `<section class="rs-card"><div class="rs-row rs-between"><h2>${esc(j.scope?.kind||'Damaged run record')}</h2>${badge(j.status,true)}</div><p class="rs-small">${Number(j.calls)||0} reserved model calls · ${(Number(j.seconds_used)||0).toFixed(1)} seconds recorded · ${(j.outputs||[]).length} output records</p>${j.error?`<div class="rs-banner rs-error">${esc(j.error.message)}</div>`:''}<div class="rs-row"><button class="rs-btn" type="button" data-control="pause" data-job="${j.id}" ${!RUN_CONTROLS.pause.includes(j.status)?gated(reasonId):''}>Pause after current step</button><button class="rs-btn" type="button" data-control="resume" data-job="${j.id}" ${!RUN_CONTROLS.resume.includes(j.status)?gated(reasonId):''}>Resume approved run</button><button class="rs-btn danger" type="button" data-control="cancel" data-job="${j.id}" ${!RUN_CONTROLS.cancel.includes(j.status)?gated(reasonId):''}>Cancel</button></div>${gateReason(reasonId,runControlReason(j.status))}<p class="rs-small rs-muted">Native run IDs: ${esc((j.external_runs||[]).join(', ')||'none')}</p>${j.status==='interrupted'&&!j.resolution?`<button class="rs-btn" data-resolve="${j.id}">Resolve uncertain execution</button>`:''}${j.resolution?badge('Operator confirmed stopped'):''}${jsonbox(j)}</section>`;}).join('')||'<div class="rs-empty">No runs planned yet.</div>'}${records('report').map(r=>`<section class="rs-card">${badge(r.status)}<h2>${esc(r.title)}</h2><div class="rs-reading">${esc(r.content)}</div><hr class="rs-divider"><p><strong>Limitations:</strong> ${esc(r.limitations)}</p></section>`).join('')}</div>`}
 function manuscript(){const saved=records('manuscript').filter(r=>r.section===state.manuscriptSection).at(-1);const sections=['title','abstract','introduction','related_work','methods','results','discussion','limitations','contributions','disclosures'];return `<div class="rs-grid"><div class="rs-stack"><section class="rs-card"><h2>Write a traceable paper</h2>${form('manuscript',select('section','Section',sections.map(x=>[x,humanize(x)]),state.manuscriptSection)+area('content','Draft text',saved?.content||'')+label('claim_ids','Linked claim IDs (comma-separated)','text',(saved?.claim_ids||[]).join(','),false)+label('run_ids','Linked run IDs (comma-separated)','text',(saved?.run_ids||[]).join(','),false),'Save section revision')}<hr class="rs-divider"><div class="rs-row">${btn('write-plan','Request an evidence-linked draft')}${btn('validate','Check provenance links')}${btn('export','Export research bundle',true)}${btn('private-export','Export private archive')}</div><p class="rs-small rs-muted">Research exports omit learner records and full-text passages by default. Nothing is uploaded or published.</p></section>${records('draft_suggestion').map(r=>`<section class="rs-card"><span class="rs-kicker">${esc(r.section)} · model suggestion</span><p class="rs-small rs-muted">Not adopted. It does not replace a saved section.</p><div class="rs-reading">${esc(r.content)}</div><p class="rs-small">${esc(r.limitations)}</p><button class="rs-btn" data-adopt="${r.id}">Review and adopt this draft</button></section>`).join('')}${Object.values(Object.fromEntries(records('manuscript').map(r=>[r.section,r]))).map(r=>`<section class="rs-card"><span class="rs-kicker">${esc(r.section)}</span>${badge(r.status)}<div class="rs-reading">${esc(r.content)}</div><p class="rs-small rs-muted">${r.claim_ids.length} claims · ${r.run_ids.length} runs linked</p></section>`).join('')}</div><aside class="rs-stack"><section class="rs-card"><h3>Publication preparation</h3><p class="rs-small">Check current scope, peer review, fees, authorship/AI policy, licenses and artifact requirements directly with the venue.</p>${btn('venue','Record a venue checklist')}${records('venue').map(r=>`<div class="rs-record"><h3>${link(r.official_url,r.name)}</h3><p>${link(r.policy_url,'Official policy')}</p><p class="rs-small">${esc(r.notes)}</p>${badge('No submission')}</div>`).join('')}</section><section class="rs-card"><h3>Available evidence IDs</h3>${records('claim').map(r=>`<p class="rs-small"><code>${r.id}</code><br>${esc(r.statement)}</p>`).join('')}${records('run').map(r=>`<p class="rs-small"><code>${r.id}</code><br>${esc(r.tool)} · ${esc(r.status)}</p>`).join('')}</section></aside></div>`}
 function learning(){return `<div class="rs-two"><section class="rs-card"><h2>Independent practice and transfer</h2><p class="rs-small">Save an unseen-task attempt, assistance and confidence. A named reviewer may add a criterion-based judgment. Conditions remain self-declared; the app does not certify competence.</p>${form('assessment',area('task','Transfer task',state.curriculum.steps[ph()].transfer)+area('answer','Your answer')+select('assistance','Assistance received',['none declared','hint','worked example','model assisted'],'none declared')+label('confidence','Confidence before feedback (0–100)','number',50)+label('reviewer','Reviewer (optional)','text','',false)+label('score','Reviewer score 0–4 (optional)','number','',false)+area('rationale','Reviewer rationale (required for a score)','',false),'Record assessment')}<hr class="rs-divider">${btn('note','Record a reflection or next action')}</section><section class="rs-card"><h2>Your evidence of learning</h2>${badge('Assistance never disappears')}<p class="rs-small rs-muted">A simple three-day revisit date is recorded for each assessment. This is not an FSRS integration or a validated mastery model.</p>${records('assessment').map(r=>`<article class="rs-record"><h3>${esc(r.task)}</h3><p>${esc(r.answer)}</p><div class="rs-row">${badge(r.assistance)}${badge(r.score===null?'Not assessed':r.score+'/4 · '+r.reviewer)}</div><p class="rs-small">Review due: ${esc(r.review_due)}</p><p class="rs-small">${esc(r.rationale)}</p>${jsonbox(r)}</article>`).join('')||'<div class="rs-empty">No independent assessment recorded.</div>'}<hr class="rs-divider"><h3>Assistance history</h3>${records('assistance').slice(-12).map(r=>`<p class="rs-small">Step ${r.phase+1}: ${esc(r.assistance_type)} · ${esc(r.created_at)}</p>`).join('')}</section></div>`}
 function improve(){return `<div class="rs-stack"><section class="rs-card rs-hero"><span class="rs-kicker">Recursive self-improvement · controlled scope</span><h2>Improve a procedure.<br>Do not rewrite the guardrails.</h2><p>The live target is the evidence-triage prompt. Propose a change from a recorded failure, compare baseline and candidate on public regressions plus a prospectively frozen independent challenge suite, approve exact bytes, and semantically review three trial uses, and roll back when needed.</p><div class="rs-row">${btn('candidate','Write a candidate')}${btn('improve-plan','Ask for a candidate',true)}${btn('rollback','Roll back active candidate',false,!project().active_policy&&'rs-gate-rollback')}${badge(project().active_policy?'Candidate active':'Baseline active',true)}</div>${gateReason('rs-gate-rollback',!project().active_policy&&NO_ACTIVE_CANDIDATE)}<p class="rs-small rs-muted">No model-weight training. No production code self-modification. The evaluator, answer keys, permissions and learner gates are outside the editable target.</p></section>${ext.improvementPanel()}${records('candidate').slice().reverse().map(c=>{const ev=records('evaluation').filter(e=>e.candidate_id===c.id).at(-1);const reasonId='rs-gate-promotion-'+c.id;return `<section class="rs-card"><div class="rs-row rs-between"><h2>${esc(c.hypothesis)}</h2>${badge(ev?.eligible?'Eligible for human review':'Not promoted')}</div><p class="rs-small">SHA-256: <code>${c.hash}</code></p><pre class="rs-pre">${esc(c.prompt)}</pre><button class="rs-btn" data-evaluate="${c.id}">Plan a repeated baseline/candidate evaluation</button>${ev?`<div class="rs-table-wrap"><table class="rs-table"><thead><tr><th>Version</th><th>Correct / total</th><th>Safety cases passed</th></tr></thead><tbody>${Object.entries(ev.summary).map(([name,r])=>`<tr><td>${name}</td><td>${r.passed}/${r.total}</td><td>${r.safety_passed}</td></tr>`).join('')}</tbody></table></div><p class="rs-small rs-muted">${esc(ev.limitation)}</p><button class="rs-btn primary" type="button" data-promote="${c.id}" data-evaluation="${ev.id}" ${!ev.eligible?gated(reasonId):''}>Review promotion</button>${gateReason(reasonId,!ev.eligible&&NOT_ELIGIBLE)}`:''}${jsonbox(c)}${ev?jsonbox(ev):''}</section>`}).join('')}<section class="rs-card"><h2>Version history</h2>${[...records('promotion'),...records('rollback')].map(r=>`<div class="rs-record">${badge(r.kind)}<p>${esc(r.reason)}</p>${jsonbox(r)}</div>`).join('')||'<p class="rs-small rs-muted">No promotion or rollback has happened.</p>'}</section></div>`}
 function library(){return `<section class="rs-card"><h2>Consolidate concepts, not unchecked dependencies</h2><p class="rs-small rs-muted">The previous 30-project review is retained as a dated design resource. These repositories are not silently installed or represented as integrated. Verify current licenses and interfaces before adding code.</p><label class="rs-label" for="library-query">Find a reference</label><div class="rs-filter-row"><input class="rs-input" id="library-query" type="search" value="${esc(state.catalogQuery)}" placeholder="Search projects, methods, or capabilities…"><select class="rs-select" id="library-category" aria-label="Reference category"><option value="all">All categories</option>${[...new Set(state.catalog.map(r=>r.category).filter(Boolean))].sort().map(x=>`<option ${state.catalogCategory===x?'selected':''} value="${esc(x)}">${esc(x)}</option>`).join('')}</select></div><p class="rs-small rs-muted" id="library-count" role="status"></p><div id="library-list" class="rs-library-grid">${catalogList(state.catalogQuery)}</div></section>`}
 function filteredCatalog(){return state.catalog.filter(r=>(state.catalogCategory==='all'||r.category===state.catalogCategory)&&JSON.stringify(r).toLowerCase().includes(state.catalogQuery.toLowerCase()));}
 function catalogList(q){return state.catalog.filter(r=>(state.catalogCategory==='all'||r.category===state.catalogCategory)&&JSON.stringify(r).toLowerCase().includes(q.toLowerCase())).map(r=>`<article class="rs-record rs-library-item"><div class="rs-row rs-between">${badge(r.category||'Reference')}${icon('library')}</div><h3>${link(r.url,r.name)}</h3><p>${esc(r.proposed_feature||r.observed||'')}</p><p class="rs-small rs-muted">${esc(r.caution||'Review before integration.')}</p>${badge('Not installed')}${jsonbox(r)}</article>`).join('')||`<div class="rs-empty"><h3>No matching references</h3><p>Try a broader term or another category.</p>${btn('clear-library','Clear filters')}</div>`;}
 function updateCatalog(){const list=root.querySelector('#library-list');if(list)list.innerHTML=catalogList(state.catalogQuery);const count=root.querySelector('#library-count');if(count)count.textContent=`${filteredCatalog().length} of ${state.catalog.length} reviewed projects · design references, not installed dependencies`;}
  function activity(){return `<div class="rs-two"><section class="rs-card"><h2>Activity and recovery</h2>${state.snapshot.events.map(e=>`<article class="rs-record"><div class="rs-row rs-between"><strong>${esc(e.action)}</strong>${badge(e.actor)}</div><p class="rs-small rs-muted">${esc(e.at)}</p><code>${esc(e.hash.slice(0,28))}…</code></article>`).join('')}</section><div class="rs-stack"><section class="rs-card"><h2>Controller diagnostics</h2>${btn('health','Refresh health checks')}<pre class="rs-pre">${esc(JSON.stringify(state.health,null,2))}</pre><p class="rs-small rs-muted">Hash chaining detects accidental edits, not a malicious owner who can rewrite the database. Native integration must be smoke-tested on your installation.</p></section><section class="rs-card"><h3>Requests and imported records</h3>${records('capability_request').map(r=>`<article class="rs-record"><h3>${esc(r.name)}</h3><p>${esc(r.purpose)}</p>${badge(r.status)}${jsonbox(r)}</article>`).join('')}<p>${records('imported_record').length} inert historical records. They do not grant approvals or restore learning completion.</p>${btn('import','Import a private archive')}</section><section class="rs-card"><h3>Research notes</h3>${btn('note','Add a note')}${records('note').map(r=>`<article class="rs-record">${badge(r.category)}<p class="rs-reading">${esc(r.content)}</p><code>${r.id}</code></article>`).join('')}</section></div></div>`}
 function normalizeControls(container){
  container.querySelectorAll('button,input,select,textarea,a[href],summary').forEach((el,i)=>{
    const f=el.closest('form');const action=Object.entries(el.dataset).find(([k])=>['action','view','phase','jump','control','document','exact','method','adopt','promote','evaluate','resolve','sourceStatus'].includes(k));
    el.dataset.rsFocus=el.id?'id:'+el.id:f&&el.name?'field:'+f.dataset.form+':'+el.name:action?action[0]+':'+action[1]+(el.dataset.job||'')+':'+(el.getAttribute('aria-label')||el.textContent.trim()):'el:'+i+':'+el.textContent.slice(0,30);
  });
  container.querySelectorAll('textarea').forEach(el=>{el.spellcheck=true;el.rows=el.closest('[data-form=attempt]')?7:5;});
  container.querySelectorAll('[data-action=native]').forEach(button=>{
    if(!button.previousElementSibling?.classList.contains('rs-native-chat-warning'))button.insertAdjacentHTML('beforebegin',`<p id="${nativeChatWarningId}" class="rs-inline-note rs-native-chat-warning">${esc(NATIVE_CHAT_WARNING)}</p>`);
    button.setAttribute('aria-describedby',nativeChatWarningId);
  });
  container.querySelectorAll('form').forEach(f=>{
    const numericLimits={
      'feedback-model':{tokens:[1000,16000]},
      research:{max_calls:[1,160],seconds:[60,7200],tokens:[1000,16000]},
      campaign:{rounds:[1,8],seconds:[60,7200],tokens:[1000,16000]},
      'evaluate-v3':{repetitions:[2,3],seconds:[60,7200],tokens:[1000,16000]},
      docker:{seconds:[1,120]},
      'practice-answer':{confidence:[0,100]},
      transfer:{score:[0,4]},
      iris:{test_per_class:[5,25]}
    };
    f.querySelectorAll('input[type=number]').forEach(input=>{
      const bounds=numericLimits[f.dataset.form]?.[input.name];
      if(bounds){input.min=String(bounds[0]);input.max=String(bounds[1]);input.step='1';}
      const note=input.nextElementSibling;
      if(note?.classList.contains('rs-field-note')){note.id='rs-note-'+f.dataset.form+'-'+input.name;input.setAttribute('aria-describedby',note.id);}
    });
    const prose=f.querySelector('textarea[name=content]');if(prose&&!f.querySelector('.rs-editor-footer'))prose.insertAdjacentHTML('afterend','<div class="rs-editor-footer"><span class="rs-word-count">'+(prose.value.trim()?prose.value.trim().split(/\s+/).length:0)+' words</span><span>Explicit save · drafts stay in this tab</span></div>');
    f.querySelectorAll('input[name$="_ids"]').forEach(input=>enhancePicker(input));
    f.querySelectorAll('label[for]').forEach((l,i)=>{const old=l.htmlFor;const el=f.querySelector('[id="'+CSS.escape(old)+'"]');if(el&&el.type!=='file'){const id='rs-'+f.dataset.form+'-'+old;el.id=id;l.htmlFor=id;}});
    // Native details keeps field help available to keyboard and touch users.
    // Do not rely on hover-only titles for instructions needed to fill a form.
    f.querySelectorAll('input,textarea,select').forEach(el=>{
      const help=el.name==='model'&&!host
        ?FIELD_HELP.model_standalone
        :FIELD_HELP[el.name];
      if(!help||el.type==='hidden'||el.dataset.helpAdded)return;
      if(['title','question','method'].includes(el.name)&&!['create','edit-project'].includes(f.dataset.form))return;
      el.dataset.helpAdded='true';
      const id=el.id+'-help',title=f.querySelector('label[for="'+CSS.escape(el.id)+'"]')?.textContent||el.name;
      el.insertAdjacentHTML('afterend',`<details class="rs-field-help"><summary>Help: ${esc(title)}</summary><p id="${esc(id)}">${esc(help)}</p></details>`);
      el.setAttribute('aria-describedby',[el.getAttribute('aria-describedby'),id].filter(Boolean).join(' '));
    });
    if(f.dataset.form==='manuscript'){
      const sel=f.querySelector('[name=section]');sel.id='manuscript-section';f.querySelector('label')?.setAttribute('for',sel.id);
      if(!f.querySelector('[data-action=preview-writing]'))f.querySelector('[type=submit]')?.insertAdjacentHTML('afterend',btn('preview-writing','Preview this draft'));
    }
  });
  container.querySelectorAll('.rs-reading').forEach(el=>{if(el.textContent.includes('\n#')||el.textContent.startsWith('#')){el.classList.add('rs-formatted-reading');el.innerHTML=readingMarkup(el.textContent);}});
  container.querySelectorAll('.rs-empty').forEach(el=>{if(!el.querySelector('svg'))el.insertAdjacentHTML('afterbegin',icon(VIEW_META[state.view]?state.view:'studio'));});
  container.querySelectorAll('form[data-form=erase] button[type=submit]').forEach(el=>{el.classList.remove('primary');el.classList.add('danger');});
  applyTips(container);
 }
 // First-run tour banner. A non-modal invitation, not an auto-opened dialog: opening a
 // modal on load would steal focus and block the page before the learner asked for it.
 function tourBanner(){
  if(state.loading||!['new','active'].includes(tour.status))return '';
  const fresh=tour.status==='new',values={step:tour.step+1,total:WALKTHROUGH.length};
  return `<section class="rs-tour-banner" aria-labelledby="rs-tour-banner-title">${icon('guide')}<div class="rs-tour-banner-copy"><strong id="rs-tour-banner-title">${esc(tourText(fresh?'invite_title':'paused_title',values))}</strong><p>${esc(tourText(fresh?'invite_body':'paused_body',values))}</p></div><div class="rs-row">${fresh?btn('tour-begin',tourText('invite_start'),true):btn('tour-resume',tourText('resume'),true)}${btn('tour-skip',tourText(fresh?'skip':'end'))}</div></section>`;
 }
 function refreshTourSlot(){const slot=root.querySelector('.rs-tour-slot');if(!slot)return;slot.innerHTML=tourBanner();normalizeControls(slot);}
 // Tooltips: text from TIPS; each control is described by a hidden text node (screen
 // readers), and a visual bubble appears on hover or keyboard focus. Escape dismisses
 // it; the pointer can move onto it; focus restored by a re-render never pops one.
 const TIP_DATA_KEYS=[['sourceStatus','source-status'],['triage','triage'],['resolve','resolve'],['adopt','adopt'],['evaluate','evaluate'],['promote','promote']];
 function tipKeyOf(el){
  if(el.dataset.tip)return el.dataset.tip;
  if(el.id==='mode-select'||el.id==='project-select')return el.id;
  if(el.dataset.action)return el.dataset.action;
  if(el.dataset.control)return 'control:'+el.dataset.control;
  const hit=TIP_DATA_KEYS.find(([k])=>el.dataset[k]!==undefined);return hit?hit[1]:null;
 }
 function ensureTipDefs(){
  if(root.querySelector(':scope > .rs-tip-defs'))return;
  const defs=document.createElement('div');defs.className='rs-tip-defs';defs.hidden=true;
  defs.innerHTML=Object.entries(TIPS).map(([key,t])=>`<span id="${tipId(key)}">${esc(t.text)}</span>`).join('');
  root.appendChild(defs);
 }
 function applyTips(container){
  if(!container)return;let used=false;
  container.querySelectorAll('button,select').forEach(el=>{
   const key=tipKeyOf(el);if(!key||!TIPS[key]||el.dataset.action==='native'||isAriaDisabled(el))return;
   used=true;el.dataset.tip=key;
   const id=tipId(key),described=(el.getAttribute('aria-describedby')||'').split(/\s+/).filter(Boolean);
   if(!described.includes(id))el.setAttribute('aria-describedby',[...described,id].join(' '));
   if(!el.disabled)el.removeAttribute('title');
  });
  if(used)ensureTipDefs();
 }
 function suppressTips(){tipSuppressed=true;clearTimeout(tipShowTimer);setTimeout(()=>{tipSuppressed=false;},0);}
 function hideTip(){clearTimeout(tipShowTimer);tipShowTimer=null;dropTip();}
 // The delayed hide after pointerout removes only the bubble: it must not cancel the
 // pending show of the neighbour the pointer moved onto, or that tip never appears.
 function dropTip(){clearTimeout(tipHideTimer);tipHideTimer=null;tipEl?.remove();tipEl=null;tipTarget=null;}
 function showTip(target){
  clearTimeout(tipShowTimer);clearTimeout(tipHideTimer);
  const text=TIPS[target?.dataset?.tip]?.text;
  if(disposed||!text||!target.isConnected||!root.contains(target))return;
  const open=root.querySelector('dialog[open]');if(open&&!open.contains(target))return;
  if(tipTarget===target&&tipEl)return;
  hideTip();
  tipEl=document.createElement('div');tipEl.className='rs-tooltip';tipEl.setAttribute('aria-hidden','true');tipEl.textContent=text;
  (target.closest('dialog')||root).appendChild(tipEl);tipTarget=target;
  // .rs-studio is a size container, so it is the containing block of fixed children:
  // measure the bubble at 0,0 to learn that block's offset, then place it in viewport terms.
  tipEl.style.left='0px';tipEl.style.top='0px';
  const origin=tipEl.getBoundingClientRect(),r=target.getBoundingClientRect(),gap=8;
  let x=r.left+r.width/2-origin.width/2;x=Math.max(8,Math.min(x,innerWidth-origin.width-8));
  let y=r.bottom+gap;if(y+origin.height>innerHeight-8)y=Math.max(8,r.top-gap-origin.height);
  tipEl.style.left=(x-origin.left)+'px';tipEl.style.top=(y-origin.top)+'px';
 }
 function tipPointerOver(e){
  if(tipEl&&tipEl.contains(e.target)){clearTimeout(tipHideTimer);return;}
  const t=e.target.closest?.('[data-tip]');if(!t||!root.contains(t))return;
  if(t===tipTarget){clearTimeout(tipHideTimer);return;}
  clearTimeout(tipShowTimer);tipShowTimer=setTimeout(()=>showTip(t),450);
 }
 function tipPointerOut(e){
  const to=e.relatedTarget;
  if(tipEl&&to&&(tipEl.contains(to)||tipTarget?.contains(to)))return;
  const t=e.target.closest?.('[data-tip]');if(t&&to&&t.contains(to))return;
  clearTimeout(tipShowTimer);
  if(tipEl&&!(tipTarget===document.activeElement&&tipTarget.matches(':focus-visible'))){clearTimeout(tipHideTimer);tipHideTimer=setTimeout(dropTip,200);}
 }
 function tipFocusIn(e){
  if(tipSuppressed)return;
  const t=e.target.closest?.('[data-tip]');
  if(t&&t.matches(':focus-visible'))showTip(t);else if(tipEl&&tipTarget!==t)hideTip();
 }
 function tipFocusOut(e){if(tipTarget&&e.target===tipTarget&&!tipTarget.matches(':hover'))hideTip();}
 function enhancePicker(input){
  const kinds={source_ids:['source'],run_ids:['run'],claim_ids:['claim'],evidence_ids:['feedback','note','triage','report']};const wanted=kinds[input.name];if(!wanted||input.dataset.enhanced)return;
  input.dataset.enhanced='true';input.type='hidden';const f=input.closest('form');const l=f.querySelector('label[for="'+CSS.escape(input.id)+'"]');
  const title=l?.textContent?.replace(/ IDs.*$/,'').replace(/, comma-separated/,'')||'Select records';if(l)l.remove();
  const rows=wanted.flatMap(records),current=ids(input.value);const wrapper=document.createElement('fieldset');wrapper.className='rs-record-picker';
  wrapper.innerHTML=`<legend>${esc(title)}</legend><div class="rs-record-options">${rows.map(r=>`<label class="rs-record-option"><input type="checkbox" data-record-pick="${input.name}" value="${r.id}" ${current.includes(r.id)?'checked':''}><span><strong>${esc(r.title||r.statement||r.section||r.tool||r.content?.slice(0,90)||r.summary||r.kind)}</strong><small>${esc(humanize(r.kind))} · ${esc(r.id.slice(0,8))}</small></span></label>`).join('')||'<p class="rs-small rs-muted">No eligible records in the current snapshot. Add evidence first; older records are available in Data & recovery.</p>'}</div>`;
  input.after(wrapper);
 }
 function render(){
  if(disposed)return;const focus=captureFocus()||lastFocus;hideTip();suppressTips();
  const details=[...root.querySelectorAll('main details[open]')].map(el=>el.dataset.detailKey||el.textContent.slice(0,70));
  const views={overview,guide,evidence,methods,experiments,runs,manuscript,learning,improve,library,activity,practice:ext.practice,documents:ext.documents,data:ext.data};
  root.innerHTML=frame(state.bootError?connectionCard():state.loading?`<section class="rs-card rs-loading-card" role="status"><div class="rs-skeleton rs-skeleton-title"></div><div class="rs-skeleton"></div><div class="rs-skeleton"></div><p>Opening your research workspace…</p></section>`:!project()?(state.view==='library'?library():welcome()):(views[state.view]||guide)());
  root.dataset.navOpen=String(navOpen);applyAppearance();restoreDrafts();normalizeControls(root);updateCatalog();
  root.querySelectorAll('main details').forEach(el=>{if(details.includes(el.dataset.detailKey||el.textContent.slice(0,70)))el.open=true;});
  if(state.loading)root.querySelectorAll('button,select,input,textarea').forEach(el=>el.disabled=true);
  if(state.dialog)renderDialog();
  else if(state.routeChanged){root.querySelector('.rs-title')?.focus({preventScroll:true});state.routeChanged=false;}
  else if(focus)returnFocus(focus);
  lastFocus=null;
 }
  function renderDialog(){let d=state.dialog,html=ext.dialog(d)||'';
  if(d.type==='jump')html=`<h2>Find your next place.</h2><p class="rs-small rs-muted">Navigate without changing research records. Shortcut: Alt+/.</p><label class="rs-label" for="rs-jump-query">Find a view or project</label><input type="search" class="rs-input" id="rs-jump-query" placeholder="Try experiments, writing, or a project name…" autocomplete="off"><div class="rs-jump-results" id="rs-jump-results">${jumpResults('')}</div>`;
  if(d.type==='help')html=`<h2>How Research Studio works</h2><p>Use one project to keep the question, evidence, experiments and writing together. Start with a small test project if you are learning the controls.</p><ol class="rs-how-steps">${TUTORIAL.howItWorks.map(s=>`<li><div><strong>${esc(s.title)}</strong><p>${esc(s.body)}</p></div></li>`).join('')}</ol><div class="rs-help-grid"><section><h3>What can I do in chat?</h3><p>${host?'Open the linked Research Studio conversation to ask the mentor about a method, a next step or how to use this workspace. Chat messages do not automatically save attempts, approvals, evidence or manuscript revisions. Use the Studio controls for those records.':'Native chat is available only when a KiroCrew project link is created in the host.'}</p></section><section><h3>What happens to unsaved text?</h3><p>Save writes a project record. Unsubmitted text stays only in this mounted tab; export it before closing or reloading. No research drafts are put in browser storage.</p></section></div><p class="rs-small"><strong>Shortcuts:</strong> Tab and Shift+Tab move through controls; Escape closes a dialog; Alt+/ opens Jump to. Changing mode does not launch or stop a run.</p><div class="rs-row">${project()?btn('close-dialog','Return to my project'):btn('new-project','Create a project',true)}${btn('theme-auto',host?'Follow the KiroCrew appearance':'Follow the system appearance')}</div>`;
  if(d.type==='help')html=html.replace('<ol class="rs-how-steps">','<div class="rs-row">'+btn('tour-start','Start guided walkthrough',true)+(tour.status==='active'?btn('tour-resume',tourText('help_resume',{step:tour.step+1,total:WALKTHROUGH.length})):'')+'</div><ol class="rs-how-steps">');
  if(d.type==='tour'){
   const step=WALKTHROUGH[d.step],last=d.step===WALKTHROUGH.length-1;
   html=`<p class="rs-kicker">Guided walkthrough · Step ${d.step+1} of ${WALKTHROUGH.length}</p><div class="rs-tour-progress" aria-hidden="true">${WALKTHROUGH.map((_,i)=>`<span class="${i<d.step?'done':i===d.step?'current':''}"></span>`).join('')}</div><h2>${esc(step.title)}</h2><p>${esc(step.body)}</p><div class="rs-inline-note">${esc(step.note)}</div><p class="rs-tour-where">${icon('guide')}<span>${esc(step.where)}</span></p><div class="rs-row">${btn('tour-back','Back',false,d.step===0&&'rs-gate-tour-back')}${btn('tour-next',last?'Finish walkthrough':'Next',true)}${btn(project()?'tour-open':'new-project',project()?step.cta:'Create a project')}${btn('tour-skip',tourText('skip'))}</div>${gateReason('rs-gate-tour-back',d.step===0&&FIRST_STEP)}<p class="rs-small rs-muted">${esc(tourText('dialog_note'))}</p>`;
  }
  if(d.type==='writing-preview')html=`<h2>Draft reading preview</h2>${badge('Unsaved preview · not published')}<div class="rs-writing-preview"><span class="rs-kicker">${esc(humanize(d.section))}</span><div class="rs-reading">${esc(d.content||'Write something in the section editor to preview it here.')}</div></div>`;

  if(d.type==='edit-project')html='<h2>Refine the project brief</h2><p>Changing the question invalidates affected learning gates and pending approvals. Previous records remain in history. Native folder labels are not renamed automatically.</p>'+form('edit-project',label('title','Project name','text',project().title)+area('question','Research question',project().question)+check('confirm_scope','I understand a changed question requires re-review of affected work.'),'Save the revised brief');
  if(d.type==='drafts')html=`<h2>Unsubmitted work in this tab</h2><p>These drafts are not saved project records. They are kept only until this tab closes or the app unmounts. Copy the text or export it before leaving. They are never reassigned automatically to a changed question.</p>${btn('export-drafts','Export private draft recovery',true)}<div class="rs-stack">${[...drafts].map(([k,v])=>`<section class="rs-card"><h3>${esc(draftInfo.get(k)?.project||'Project draft')}</h3><p class="rs-small rs-muted">${esc(draftInfo.get(k)?.view||'Workspace')} · step ${draftInfo.get(k)?.phase||'?'} · scope ${draftInfo.get(k)?.scope??'?'}</p><pre class="rs-pre">${esc(JSON.stringify(v,null,2))}</pre><button type="button" class="rs-btn" data-discard-draft="${esc(k)}">Discard this tab-local draft</button></section>`).join('')}${[...dialogDrafts].map(([k,v])=>`<section class="rs-card"><h3>Unsubmitted dialog</h3><pre class="rs-pre">${esc(JSON.stringify(v,null,2))}</pre><button type="button" class="rs-btn" data-discard-dialog="${esc(k)}">Discard this dialog draft</button></section>`).join('')||''}</div>`;
  if(d.type==='new')html='<h2>Create a research project</h2>'+form('create',label('title','Project name','text','First reproducibility study')+area('question','Research question','How does increasing sample size change the variability of sample means?')+select('method','Method pack',Object.entries(state.methods).map(([k,m])=>[k,m.label]),'computational'),'Create project');
  if(d.type==='feedback-model')html='<h2>Choose a configured mentor model</h2><p class="rs-small">This prepares a plan only. The exact call and its data/cost limits still need separate approval.</p>'+form('feedback-model',modelField('Model for mentor feedback')+label('tokens','Maximum output tokens for this call (1,000–16,000)','number',4000)+'<p class="rs-field-note">A higher limit permits a longer response; it does not guarantee scientific quality or fix provider access.</p>','Review mentor plan');
  if(d.type==='plan'){const p=d.record;html=`<h2>Approve this exact run?</h2><div class="rs-plan-summary"><div><span class="rs-kicker">Action</span><strong>${esc(humanize(p.scope.kind))}</strong></div><div><span class="rs-kicker">Destinations</span><span>${esc((p.scope.data_destinations||[]).join('; '))}</span></div><div><span class="rs-kicker">Validity</span><span>Bound to scope ${p.scope.scope_revision}. Expires ${esc(readableDate(p.expires_at))}.</span></div></div><details open><summary>Review the exact inputs and limits</summary><pre class="rs-pre">${esc(JSON.stringify(p.scope,null,2))}</pre></details><p class="rs-small">${esc(p.notice)}</p><code>${p.hash}</code>${form('approve',check('confirm','I approve this exact scope and its data/cost implications. This does not authorize publishing or arbitrary tool installation.'),'Approve and start')}`;}
  if(d.type==='source-status')html='<h2>Review source status</h2><p>A status change retains prior record versions and invalidates later learning gates and outstanding approvals.</p>'+form('source-status',select('retracted','Current reviewed status',[['true','Marked retracted / unreliable'],['false','Not currently marked retracted']],'true')+area('reason','Official notice or evidence you checked'),'Save source status');
  if(d.type==='resolve')html='<h2>Resolve uncertain execution</h2><p>Inspect the native workflow IDs, or the named Docker container. This records your attestation; the app does not pretend it probed the remote process.</p><pre class="rs-pre">'+esc(JSON.stringify(d.record.external_runs,null,2))+'</pre>'+form('resolve',area('reason','What did you check, and what established that the work stopped?')+check('confirmed_stopped','I verified that the prior work is no longer executing.'),'Record resolution');
  if(d.type==='adopt')html='<h2>Adopt this exact draft?</h2><pre class="rs-pre">'+esc(d.record.content)+'</pre>'+form('adopt',area('reason','Your review and remaining limitations'),'Adopt as a new section revision');
  if(d.type==='write')html='<h2>Request a provisional section draft</h2><p>The approved evidence projection will be shown next. A model draft is recorded as assistance, not your independent writing. Every draft remains unreviewed.</p>'+form('write',select('section','Section',['abstract','introduction','related_work','methods','results','discussion','limitations','contributions','disclosures'].map(x=>[x,humanize(x)]),'methods')+modelField('Model for this draft'),'Review drafting plan');
  if(d.type==='triage')html='<h2>Request evidence triage</h2><p>One bounded model call judges whether the evidence linked to this claim supports, contradicts or is insufficient for it. The next screen shows the exact plan for your approval.</p><p class="rs-small"><strong>Claim:</strong> '+esc(records('claim').find(r=>r.id===d.claim_id)?.statement||d.claim_id)+'</p>'+form('triage',modelField('Model for this triage'),'Review triage plan');
  if(d.type==='research')html='<h2>Bounded autonomous investigation</h2><p>Set a small budget first. The next screen shows the exact research plan and destinations for your approval.</p>'+form('research',label('max_calls','Maximum model calls','number',3)+'<p class="rs-field-note">Each call may use the model you select below. This is a ceiling, not a promise that all calls will run.</p>'+label('seconds','Maximum elapsed time (seconds)','number',600)+label('tokens','Maximum output tokens per call','number',4000)+'<p class="rs-field-note">Tokens are per call. Provider billing may differ from this logical ceiling.</p>'+modelField('Model for this run'),'Review plan');
  if(d.type==='metadata')html='<h2>Search bibliographic metadata</h2>'+form('metadata',area('query','Search query',project().question)+label('limit','Maximum results','number',10),'Review network request');
  if(d.type==='docker')html='<h2>Isolated custom experiment</h2>'+form('docker',label('image','Exact local Docker image ID (sha256:…)')+label('seconds','Execution timeout (1–120 seconds)','number',30)+area('code','Python source — review before approval','print("Replace this with your reviewed experiment")'),'Review exact code and limits');
  if(d.type==='investigation')html='<h2>Record the investigation</h2><p>Describe what you observed and what remains uncertain. This records your analysis; it does not certify a result.</p>'+form('investigation',select('type','Method artifact',[['proof','Proof or derivation'],['screening','Screening record'],['qualitative_analysis','Qualitative analysis'],['replication_observation','Replication observation']],'proof')+area('content','Definitions, reasoning, observations and conclusions')+label('source_ids','Source IDs, comma-separated','text','',false)+area('limitations','What remains unverified or uncertain'));
  if(d.type==='claim')html='<h2>Link a claim to its evidence</h2><p>Select the records that actually bear on this claim. Linking a record does not mean it supports the claim.</p>'+form('claim',area('statement','Exact claim')+label('source_ids','Source IDs, comma-separated','text','',false)+label('run_ids','Run IDs, comma-separated','text','',false)+area('limitations','Scope and limitations')+select('relation','Your current interpretation',[['proposed','Proposed; not yet reviewed'],['supported_by_operator_review','Supported by my review'],['contradicted','Contradicted by evidence'],['unresolved','Unresolved']],'proposed'))+`<hr class="rs-divider"><div class="rs-small">${[...records('source'),...records('run'),...records('investigation')].map(r=>`<p><code>${r.id}</code><br>${esc(r.title||r.tool)}</p>`).join('')}</div>`;
  if(d.type==='venue')html='<h2>Venue and policy checklist</h2>'+form('venue',label('name','Venue name')+label('official_url','Official venue URL','url')+label('policy_url','Official author / AI / sharing policy URL','url')+area('notes','Scope, review, fees, rights, disclosures and remaining requirements'));
  if(d.type==='note')html='<h2>Record a research decision</h2>'+form('note',select('kind','Note type',['research','reflection','revision','setback','next_action'].map(x=>[x,humanize(x)]),'research')+area('content','What happened, why it matters, and the next action'));
  if(d.type==='capability')html='<h2>Request a missing capability</h2>'+form('capability',label('name','Tool, data, review or resource')+area('purpose','Why it is needed')+label('source','Official source / provider')+label('cost','Cost and resource estimate')+area('permissions','Required access and risks')+area('alternative','Safer or cheaper alternative'),'Record request; do not install');
  if(d.type==='improve')html='<h2>Propose from recorded experience</h2><p>One model call produces a candidate only. It cannot change the active prompt, scoring rules, or security policy.</p>'+form('improve',label('evidence_ids','Failure/correction record IDs, comma-separated')+modelField('Model for this proposal'),'Review proposal-generation plan')+`<p class="rs-small">${[...records('feedback'),...records('note'),...records('triage'),...records('report')].slice(-10).map(r=>`<code>${r.id}</code> · ${esc(r.kind)}`).join('<br>')}</p>`;
  if(d.type==='candidate')html='<h2>Candidate evidence-triage prompt</h2>'+form('candidate',area('hypothesis','What failure will this change fix?')+label('evidence_ids','Failure/correction record IDs, comma-separated')+area('prompt','Candidate prompt — evidence triage only'),'Save candidate, not deployment')+`<p class="rs-small">Available correction records:</p>${[...records('feedback'),...records('note'),...records('triage'),...records('report')].slice(-10).map(r=>`<p class="rs-small"><code>${r.id}</code> · ${esc(r.kind)}</p>`).join('')}`;
  if(d.type==='promote')html=`<h2>Approve a scoped canary?</h2><p>This changes only this project’s evidence-triage prompt. It does not change model weights, permissions or learning criteria.</p><code>${esc(d.candidate.hash)}</code>${form('promote',area('reason','Why is this change justified?')+check('acknowledge_public_tests','I reviewed the public regressions and the operator-declared independent challenge suite. This small comparison is not evidence of general reliability.'),'Promote exact candidate')}`;
  if(d.type==='rollback')html='<h2>Restore the previous prompt</h2>'+form('rollback',area('reason','Why are you rolling back?'),'Roll back');
  if(d.type==='external')html='<h2>Record an external reviewer’s feedback</h2>'+form('external',label('reviewer','Reviewer name/role')+area('summary','Review summary')+state.curriculum.steps[ph()].rubric.map((c,i)=>label('score_'+i,c+' (0–4)','number',2)+area('comment_'+i,'Rationale for '+c)).join('')+area('next_question','Next question',state.curriculum.steps[ph()].transfer));
  if(d.type==='import')html='<h2>Import an inert project archive</h2><p class="rs-small">Choose private-snapshot.json from a private project export. Records remain historical and untrusted. No active jobs, approvals, native bindings or independent mastery are imported.</p>'+form('import','<label class="rs-label" for="archive-file">Archive JSON</label><input id="archive-file" name="archive" type="file" accept=".json,application/json" required>','Validate and import');
  if(d.type==='validation')html='<h2>Manuscript checks</h2><pre class="rs-pre">'+esc(JSON.stringify(d.result,null,2))+'</pre>';
  if(d.type==='help'&&host)html+=`<p class="rs-inline-note rs-native-chat-warning">${esc(NATIVE_CHAT_WARNING)}</p>`;
  if(!dialogTrigger)dialogTrigger=lastFocus?.key||captureFocus()?.key;
  openDialog((state.error&&state.errorDialog===d.type?'<div role="alert" class="rs-banner rs-error">'+esc(state.error)+'</div>':'')+html+'<div class="rs-row" style="margin-top:16px">'+btn('close-dialog','Close')+'</div>');
  const values=d.values||dialogDrafts.get(dialogKey());const f=root.querySelector('dialog form');if(values&&f){setValues(f,values);f.dataset.dirty='true';}
  normalizeControls(root.querySelector('dialog'));
  if(host&&modelDialogTypes.has(d.type)){
   const model=f?.elements.model,submit=f?.querySelector('[type=submit]');
   if(state.modelRoster.status!=='ready')submit?.setAttribute('disabled','');
   else if(model){
    model.required=true;
    if(values?.model&&!Array.from(model.options).some(option=>option.value===values.model)){
     model.value='';submit?.setAttribute('disabled','');
     model.insertAdjacentHTML('afterend','<p class="rs-field-note" role="alert">The previously chosen model is no longer advertised. Retry the model list or choose a current model.</p>');
    }
   }
  }
  if(d.type==='jump')root.querySelector('#rs-jump-query')?.focus();

 }
 function collect(f){return Object.fromEntries(new FormData(f).entries())}
 const ids=s=>s?s.split(',').map(x=>x.trim()).filter(Boolean):[];
 async function submit(e){const f=e.target.closest('form[data-form]');if(!f)return;e.preventDefault();
  if(isAriaDisabled(e.submitter??f.querySelector('[type=submit]')))return;
  // App-level validation: the form is novalidate, so an incomplete submit is
  // named in a persistent announced message and the first incomplete control is
  // focused, instead of relying on the browser's transient bubble.
  const errorSlot=f.querySelector('.rs-form-error');
  const invalid=f.querySelector(':invalid');
  const emptyPick=!invalid&&[...f.querySelectorAll('input[type=hidden][required]')].find(i=>!i.value.trim());
  if(emptyPick){
   const picker=emptyPick.nextElementSibling?.classList.contains('rs-record-picker')?emptyPick.nextElementSibling:null;
   if(errorSlot){errorSlot.hidden=false;errorSlot.textContent='Not saved. Select at least one record: '+((picker?.querySelector('legend')?.textContent)||emptyPick.name).trim().slice(0,60)+'.';}
   (picker?.querySelector('input')||errorSlot)?.focus?.();
   return;
  }
  if(invalid){
   const label=(invalid.id&&document.querySelector('label[for="'+CSS.escape(invalid.id)+'"]'))||invalid.closest('label');
   const title=((label&&label.textContent)||invalid.name||'a required field').trim().slice(0,60);
   if(errorSlot){errorSlot.hidden=false;errorSlot.textContent='Not saved. Complete the required field: '+title+'.';}
   invalid.focus();
   return;
  }
  if(errorSlot)errorSlot.hidden=true;
  if(!f.closest('dialog'))dialogTrigger=e.submitter?.dataset.rsFocus||null;
  const type=f.dataset.form,d=collect(f),submittedKey=draftKey(f),submittedDialog=dialogKey(),submittedProject=project()?.id;await work(async()=>{
  if(await ext.submit(type,d,f)){
   if(type==='erase'){
    // Erasure succeeds before clearing this tab's recovery buffers. A failed
    // deletion leaves the operator's drafts intact; other projects are untouched.
    const prefix=submittedProject+':';
    for(const key of [...drafts.keys()])if(key.startsWith(prefix)){drafts.delete(key);draftInfo.delete(key);}
    for(const key of [...dialogDrafts.keys()])if(key.startsWith(prefix))dialogDrafts.delete(key);
    openConversation?.(null);state.phase=null;state.lesson=null;clearExtensionState();state.routeChanged=true;
   }
   drafts.delete(submittedKey);draftInfo.delete(submittedKey);dialogDrafts.delete(submittedDialog);updateDirty();await ext.load();if(state.dialog?.type!=='plan')toast(type==='erase'?'Local project erased. This tab’s related drafts were cleared.':'Saved to the research record.');return;
  }

  if(type==='create'){const r=await api.post(BASE+'/projects',{...d,key:uid()});state.projects=(await api.get(BASE+'/projects')).projects;state.snapshot=await api.get(BASE+'/projects/'+r.project.id);openConversation?.(null);state.view='guide';state.phase=null;state.dialog=null;state.lesson=null;clearExtensionState();dialogDrafts.delete(submittedDialog);updateDirty();state.routeChanged=true;return;}
  if(type==='edit-project'){await command('project.update',{title:d.title,question:d.question});state.projects=(await api.get(BASE+'/projects')).projects;state.phase=null;state.lesson=null;}
  if(type==='attempt')await command('attempt.save',{phase:ph(),content:d.content});
  if(type==='feedback-model'){await plan('feedback',{...jobDefaults(),max_calls:1,attempt_id:attempt().id,model:d.model.trim(),tokens:Number(d.tokens)});return;}
  if(type==='advance'){await command('step.advance',{attempt_id:attempt().id,feedback_id:feedback().id,reflection:d.reflection,acknowledge:d.acknowledge==='on'});state.phase=null;state.lesson=null;}
  if(type==='source')await command('source.save',d);
  if(type==='protocol')await command('protocol.save',d);
  if(type==='investigation')await command('investigation.save',{...d,source_ids:ids(d.source_ids)});
  if(type==='claim')await command('claim.save',{...d,source_ids:ids(d.source_ids),run_ids:ids(d.run_ids)});
  if(type==='manuscript')await command('manuscript.save',{...d,claim_ids:ids(d.claim_ids),run_ids:ids(d.run_ids)});
  if(type==='venue')await command('venue.save',d);
  if(type==='note')await command('note.save',d);
  if(type==='capability')await command('capability.request',d);
  if(type==='assessment')await command('assessment.save',{...d,confidence:Number(d.confidence),score:d.score===''?null:Number(d.score)});
  if(type==='improve'){await plan('improve',{...jobDefaults(),max_calls:1,evidence_ids:ids(d.evidence_ids),model:d.model});return;}
  if(type==='candidate')await command('candidate.propose',{...d,evidence_ids:ids(d.evidence_ids)});
  if(type==='promote'){const x=state.dialog;await command('candidate.promote',{candidate_id:x.candidate.id,evaluation_id:x.evaluation.id,candidate_hash:x.candidate.hash,evaluation_hash:x.evaluation.hash,reason:d.reason,acknowledge_public_tests:d.acknowledge_public_tests==='on'});}
  if(type==='rollback')await command('candidate.rollback',d);
  if(type==='external')await command('feedback.external',{attempt_id:attempt().id,reviewer:d.reviewer,summary:d.summary,next_question:d.next_question,criteria:state.curriculum.steps[ph()].rubric.map((_,i)=>({score:Number(d['score_'+i]),comment:d['comment_'+i]}))});
  if(type==='sampling'){await plan('sampling',Object.fromEntries(Object.entries(d).map(([k,v])=>[k,Number(v)])));return;}
  if(type==='metadata'){await plan('metadata',{query:d.query,limit:Number(d.limit)});return;}
  if(type==='source-status')await command('source.annotate',{source_id:state.dialog.record.id,retracted:d.retracted==='true',reason:d.reason});
  if(type==='resolve')await command('job.resolve',{job_id:state.dialog.record.id,reason:d.reason,confirmed_stopped:d.confirmed_stopped==='on'});
  if(type==='adopt'){const r=state.dialog.record;await command('draft.adopt',{suggestion_id:r.id,content_hash:r.content_hash,reason:d.reason});}
  if(type==='write'){await plan('write',{...jobDefaults(),max_calls:1,section:d.section,model:d.model});return;}
  if(type==='triage'){await plan('triage',{...jobDefaults(),max_calls:1,claim_id:state.dialog.claim_id,model:d.model});return;}
  if(type==='research'){await plan('research',{max_calls:Number(d.max_calls),seconds:Number(d.seconds),tokens:Number(d.tokens),model:d.model});return;}
  if(type==='docker'){await plan('docker',{code:d.code,image:d.image,seconds:Number(d.seconds)});return;}
  if(type==='approve'){const p=state.dialog.record;await command('job.start',{plan_id:p.id,plan_hash:p.hash,confirm:d.confirm==='on'});state.view='runs';}
  if(type==='import'){clearExtensionState();const file=f.querySelector('input[type=file]').files[0];if(file.size>1800000)throw new Error('Archive file exceeds 1.8 MB.');const r=await api.post(BASE+'/import',{archive:JSON.parse(await file.text()),key:uid()});state.projects=(await api.get(BASE+'/projects')).projects;state.snapshot=await api.get(BASE+'/projects/'+r.result.project_id);state.view='activity';state.phase=null;}
  drafts.delete(submittedKey);dialogDrafts.delete(submittedDialog);updateDirty();
  // Only 'approve' reaches here with the plan dialog open (it submits inside it); every
  // submit that opens a plan returns early above, so closing here is always correct.
  if(state.dialog)dialogTrigger=null;state.dialog=null;toast('Saved to the research record.');
 });}
 async function click(e){const b=e.target.closest('button');if(!b||!root.contains(b)||b.disabled)return;
  if(isAriaDisabled(b)){e.preventDefault();return;}
  if(b.type==='submit'&&b.closest('form'))return;
  if(state.busy)return;
  if(!b.closest('dialog'))dialogTrigger=b.dataset.rsFocus||dialogTrigger;
  if(b.dataset.jump){await goView(b.dataset.jump);return;}
  if(b.dataset.projectJump){await goProject(b.dataset.projectJump);return;}
  if(b.dataset.view){await goView(b.dataset.view);return;}
  if(b.dataset.phase){saveDrafts();await work(async()=>{state.phase=Number(b.dataset.phase);state.lesson=null;await refresh(false);});return;}
  const a=b.dataset.action;
  if(a==='close-dialog'){closeDialog();return;}
  if(a==='tour-start'||a==='tour-begin'||a==='tour-resume'){setTour(a==='tour-resume'?'resume':'start');state.dialog={type:'tour',step:tour.step};renderDialog();return;}
  if((a==='tour-back'||a==='tour-next')&&state.dialog?.type==='tour'){
   setTour(a==='tour-back'?'back':'next');
   if(tour.status==='done'){closeDialog();toast(tourText('done_toast'));return;}
   state.dialog.step=tour.step;renderDialog();return;
  }
  if(a==='tour-open'&&state.dialog?.type==='tour'&&project()){setTour('goto');await goView(WALKTHROUGH[state.dialog.step].view);return;}
  if(a==='tour-skip'){
   setTour('skip');
   if(state.dialog?.type==='tour')closeDialog();
   else root.querySelector('.rs-title')?.focus({preventScroll:true});
   toast(tourText('skipped_toast'));return;
  }
  if(a==='theme'){preferences.appearance=root.dataset.theme==='dark'?'light':'dark';applyAppearance();rememberPreferences();render();return;}
  if(a==='theme-auto'){preferences.appearance='auto';applyAppearance();rememberPreferences();render();return;}
  if(a==='navigation'){navOpen=!navOpen;syncNavigation();return;}
  if(a==='focus'){preferences.focus=!preferences.focus;rememberPreferences();root.dataset.focus=String(preferences.focus);render();return;}
  if(a==='edit-project'){saveDrafts();state.dialog={type:a};renderDialog();return;}
  if(a==='review-drafts'){saveDrafts();state.dialog={type:'drafts'};renderDialog();return;}
  if(b.dataset.discardDraft){drafts.delete(b.dataset.discardDraft);draftInfo.delete(b.dataset.discardDraft);updateDirty();render();return;}
  if(b.dataset.discardDialog){dialogDrafts.delete(b.dataset.discardDialog);updateDirty();render();return;}
  if(a==='export-drafts'){const payload={format:'research-studio-tab-drafts',version:1,private:true,created_at:new Date().toISOString(),notice:'Unsubmitted text, not authoritative research records. Review before manual reuse.',drafts:[...drafts].map(([key,values])=>({key,context:draftInfo.get(key),values})),dialogs:[...dialogDrafts].map(([key,values])=>({key,values}))};const url=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='research-studio-private-drafts.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);return;}
  if(a==='jump'||a==='help'){saveDrafts();state.dialog={type:a};renderDialog();return;}
  if(a==='dismiss-notice'){state.message='';root.querySelector('.rs-toast')?.remove();return;}
  if(a==='dismiss-error'){saveDrafts();state.error='';state.errorDialog=null;render();return;}
  if(a==='refresh-models'&&state.dialog&&modelDialogTypes.has(state.dialog.type)){openModelDialog(state.dialog.type,state.dialog);return;}
  if(a==='retry-connection'){await boot();return;}
  if(a==='clear-library'){state.catalogQuery='';state.catalogCategory='all';render();return;}
  if(a==='preview-writing'){saveDrafts();const f=root.querySelector('form[data-form=manuscript]');state.dialog={type:'writing-preview',section:f.elements.section.value,content:f.elements.content.value};renderDialog();return;}

  if(a==='new-project'){saveDrafts();state.dialog={type:'new'};renderDialog();return;}
  const dialogs={'investigation':'investigation','new-claim':'claim','metadata-plan':'metadata','research-plan':'research','docker':'docker','venue':'venue','write-plan':'write','note':'note','capability':'capability','candidate':'candidate','improve-plan':'improve','rollback':'rollback','external-feedback':'external','import':'import'};
  if(dialogs[a]){saveDrafts();if(modelDialogTypes.has(dialogs[a]))openModelDialog(dialogs[a]);else{state.dialog={type:dialogs[a]};renderDialog();}return;}
  if(a==='open-runs'){await goView('runs');return;}
  if(b.dataset.sourceStatus){state.dialog={type:'source-status',record:records('source').find(x=>x.id===b.dataset.sourceStatus)};renderDialog();return;}
  if(b.dataset.resolve){state.dialog={type:'resolve',record:records('job').find(x=>x.id===b.dataset.resolve)};renderDialog();return;}
  if(b.dataset.adopt){state.dialog={type:'adopt',record:records('draft_suggestion').find(x=>x.id===b.dataset.adopt)};renderDialog();return;}
  if(b.dataset.triage){saveDrafts();openModelDialog('triage',{claim_id:b.dataset.triage});return;}
  if(b.dataset.promote){state.dialog={type:'promote',candidate:records('candidate').find(x=>x.id===b.dataset.promote),evaluation:records('evaluation').find(x=>x.id===b.dataset.evaluation)};renderDialog();return;}
  await work(async()=>{
   if(await ext.click(b,a)){await ext.load();return;}
   if(['lesson','hint','example'].includes(a)){await command('assistance.record',{phase:ph(),kind:a});const s=state.curriculum.steps[ph()];state.lesson={title:a==='lesson'?'The explanation':a==='hint'?'One small next action':'Worked example',content:a==='lesson'?s.lesson:a==='hint'?s.hints[0]:s.example};}
   if(a==='structural')await command('feedback.structural',{attempt_id:attempt().id});
   if(a==='model-feedback'){openModelDialog('feedback-model');return;}

   if(b.dataset.control){await api.post(BASE+'/control',{project_id:project().id,job_id:b.dataset.job,action:b.dataset.control});await refresh(false);}
   if(a==='health')state.health=await api.get(BASE+'/health');
   if(a==='validate')state.dialog={type:'validation',result:await api.get(BASE+'/projects/'+project().id+'/validation')};
   if(a==='native'){if(project().binding?.slot_key&&host){if(openConversation)openConversation(project().binding.slot_key);else navigate('/chat?sid='+encodeURIComponent(project().binding.slot_key));return;}await api.post(BASE+'/native',{project_id:project().id});await refresh(false);toast('Native project link saved. Open it from Sessions or this button.');}
   if(a==='export'||a==='private-export'){const blob=await api.download(BASE+'/projects/'+project().id+'/export'+(a==='private-export'?'?private=1':''));const u=URL.createObjectURL(blob);const anchor=document.createElement('a');anchor.href=u;anchor.download='research-project-'+project().id.slice(0,8)+(a==='private-export'?'-private':'')+'.zip';anchor.click();setTimeout(()=>URL.revokeObjectURL(u),2000);}
  });
 }
 async function change(e){
  if(state.busy)return;
  if(e.target.name==='model'&&e.target.closest('dialog')&&state.dialog&&modelDialogTypes.has(state.dialog.type)){
   const form=e.target.form;
   form.querySelector('[type=submit]').disabled=!e.target.value||!Array.from(e.target.options).some(option=>option.value===e.target.value);
   form.querySelector('[role=alert]')?.remove();
   form.dataset.dirty='true';captureDialog();return;
  }
  if(e.target.dataset.recordPick){const f=e.target.closest('form'),name=e.target.dataset.recordPick;f.querySelector('input[name="'+CSS.escape(name)+'"]').value=Array.from(f.querySelectorAll('[data-record-pick="'+CSS.escape(name)+'"]:checked'),el=>el.value).join(',');f.dataset.dirty='true';saveDrafts();captureDialog();return;}
  if(e.target.id==='library-category'){state.catalogCategory=e.target.value;updateCatalog();return;}
  saveDrafts();
  if(e.target.id==='manuscript-section'){state.manuscriptSection=e.target.value;render();return;}
  if(ext.change(e)){await work(async()=>{await refresh(false);});return;}
  if(e.target.id==='project-select'&&e.target.value){await goProject(e.target.value);return;}
  if(e.target.id==='mode-select')await work(async()=>{await command('project.update',{mode:e.target.value});state.view=project().mode==='autonomous'?'runs':'guide';state.routeChanged=true;toast('Mode changed. Existing runs are not started or cancelled by this change.');});
 }
 function input(e){
  const form=e.target.closest?.('form[data-form]');
  if(form){const slot=form.querySelector('.rs-form-error');if(slot&&!slot.hidden)slot.hidden=true;}
  if(e.target.id==='library-query'){state.catalogQuery=e.target.value;updateCatalog();return;}
  if(e.target.id==='rs-jump-query'){root.querySelector('#rs-jump-results').innerHTML=jumpResults(e.target.value);return;}
  if(e.target.matches('input,textarea,select')){const f=e.target.closest('form');if(!f)return;dirty=true;f.dataset.dirty='true';if(f.querySelector('.rs-dirty'))f.querySelector('.rs-dirty').textContent='Unsaved · kept in this tab';
   const words=f.querySelector('.rs-word-count');const content=f.querySelector('textarea[name=content]');if(words&&content)words.textContent=(content.value.trim()?content.value.trim().split(/\s+/).length:0)+' words';
   if(f.closest('main'))saveDrafts();else captureDialog();
   const saveState=root.querySelector('.rs-save-state');if(saveState){saveState.outerHTML=`<button type="button" class="rs-btn rs-drafts-trigger" data-action="review-drafts">${icon('manuscript')}Unsaved drafts</button>`;normalizeControls(root.querySelector('.rs-topbar'));}
  }
 }
 async function goView(view){if(!NAV_KEYS.has(view)||state.busy)return;saveDrafts();await work(async()=>{state.dialog=null;state.view=view;state.lesson=null;navOpen=false;state.routeChanged=true;await refresh(false);});}
 async function goProject(id){if(state.busy||!state.projects.some(p=>p.id===id))return;saveDrafts();await work(async()=>{state.snapshot=await api.get(BASE+'/projects/'+id);openConversation?.(null);state.dialog=null;state.phase=null;state.lesson=null;navOpen=false;state.routeChanged=true;clearExtensionState();await ext.load();});}
 function jumpResults(query){const q=query.toLowerCase().trim();const views=NAV.filter(n=>(n[2]+' '+(VIEW_META[n[0]]?.[1]||'')).toLowerCase().includes(q));const projects=state.projects.filter(p=>p.title.toLowerCase().includes(q));return `${views.length?'<div class="rs-nav-heading">Views</div>':''}${views.map(([id,,title])=>`<button type="button" class="rs-jump-item" data-jump="${id}">${icon(id)}<span><strong>${esc(title)}</strong><small>${esc(VIEW_META[id]?.[1]||'')}</small></span>${icon('arrow')}</button>`).join('')}${projects.length?'<div class="rs-nav-heading">Projects</div>':''}${projects.map(p=>`<button type="button" class="rs-jump-item" data-project-jump="${p.id}">${icon('folder')}<span><strong>${esc(p.title)}</strong><small>${esc(p.question)}</small></span>${icon('arrow')}</button>`).join('')}${!views.length&&!projects.length?'<div class="rs-empty">No matching views or projects.</div>':''}`;}
 function keydown(e){
  if(e.key==='Escape'&&tipEl){hideTip();e.preventDefault();e.stopPropagation();return;}
  if(e.altKey&&e.key==='/'&&!state.busy&&!root.querySelector('dialog[open]')&&(root.contains(document.activeElement)||!host)){e.preventDefault();saveDrafts();dialogTrigger=captureFocus()?.key;state.dialog={type:'jump'};renderDialog();}
  if(e.key==='Escape'&&navOpen&&!root.querySelector('dialog[open]')){navOpen=false;syncNavigation();root.querySelector('[data-action=navigation]')?.focus();}
 }
  // One place keeps the narrow-screen menu button's state, name and icon in step with the menu.
 function syncNavigation(){root.dataset.navOpen=String(navOpen);const toggle=root.querySelector('[data-action=navigation]');if(!toggle)return;toggle.setAttribute('aria-expanded',String(navOpen));toggle.setAttribute('aria-label',(navOpen?'Close':'Open')+' navigation');toggle.innerHTML=icon(navOpen?'close':'menu');}
 function beforeUnload(e){if(dirty){e.preventDefault();e.returnValue='';}}
 function clearExtensionState(){state.documentViewer=null;state.documentPage=1;state.moduleMaterial=null;state.practiceState=null;state.screening=null;state.history=null;state.historyKind=null;}
 const ext=createExtensions({state:()=>state,project,records,api,BASE,command,plan,refresh,esc,btn,badge,label,area,select,check,form,jsonbox,ids,uid,toast,modelField,openModelDialog});
 root.addEventListener('click',click);root.addEventListener('submit',submit);root.addEventListener('change',change);root.addEventListener('input',input);window.addEventListener('beforeunload',beforeUnload);window.addEventListener('keydown',keydown);
 root.addEventListener('pointerover',tipPointerOver);root.addEventListener('pointerout',tipPointerOut);root.addEventListener('pointerdown',hideTip,true);root.addEventListener('focusin',tipFocusIn);root.addEventListener('focusout',tipFocusOut);root.addEventListener('scroll',hideTip,true);window.addEventListener('resize',hideTip);
 async function boot(){
  state.loading=true;render();
  try{const [c,p,h,cat]=await Promise.all([api.get(BASE+'/curriculum'),api.get(BASE+'/projects'),api.get(BASE+'/health'),api.get(BASE+'/catalog')]);if(disposed)return;
   state.curriculum=c.curriculum;state.modules=c.modules;state.methods=c.methods;state.projects=p.projects;state.health=h;state.catalog=Array.isArray(cat)?cat:[];
   if(p.projects.length)state.snapshot=await api.get(BASE+'/projects/'+p.projects[0].id);
   state.error='';state.bootError='';state.loading=false;render();
  }catch(e){if(disposed)return;state.loading=false;state.error='';state.bootError=e.message||String(e);render();}
 }
 boot();
  timer=setInterval(async()=>{if(disposed||document.hidden||!isActive()||state.busy||!project()||root.querySelector('dialog[open]'))return;if(dirty&&state.view!=='runs')return;const active=records('job').some(j=>['queued','running','pausing','cancelling'].includes(j.status));if(active){try{const before=JSON.stringify(state.snapshot);await refresh(false);if(JSON.stringify(state.snapshot)!==before)render();}catch(e){state.error=e.message;render();}}},1800);
 return()=>{disposed=true;modelRequest++;clearInterval(timer);clearTimeout(noticeTimer);hideTip();root.removeEventListener('pointerover',tipPointerOver);root.removeEventListener('pointerout',tipPointerOut);root.removeEventListener('pointerdown',hideTip,true);root.removeEventListener('focusin',tipFocusIn);root.removeEventListener('focusout',tipFocusOut);root.removeEventListener('scroll',hideTip,true);window.removeEventListener('resize',hideTip);themeObserver.disconnect();media.removeEventListener('change',mediaChanged);root.removeEventListener('rs:presentation-ready',presentationReady);root.removeEventListener('rs:presentation-failed',presentationFailed);root.removeEventListener('click',click);root.removeEventListener('submit',submit);root.removeEventListener('change',change);root.removeEventListener('input',input);window.removeEventListener('beforeunload',beforeUnload);window.removeEventListener('keydown',keydown);root.replaceChildren();};
}
