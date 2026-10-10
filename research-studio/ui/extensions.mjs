// Native application extensions. Every consequential change goes to the controller.
export const EXTRA_NAV=[['practice','◎','Foundations & practice'],['documents','▣','Documents & review'],['data','⛁','Data & recovery']];

export function createExtensions(ctx){
 const {state,project,records,api,BASE,command,plan,refresh,esc,btn,badge,label,area,select,check,form,jsonbox,ids,uid,toast,modelField,openModelDialog}=ctx;
 const mod=()=>state().modules?.find(m=>m.id===(state().practiceModule||'arithmetic'));
 const moduleStatus=()=>state().practiceState?.modules?.find(m=>m.module_id===mod()?.id);
 const options=rows=>rows.map(r=>[r.id,`${r.title||r.filename||r.name||r.section||r.tool||r.kind} · ${r.id.slice(0,8)}`]);
 const exact=rid=>api.get(BASE+'/projects/'+project().id+'/records/'+encodeURIComponent(rid));
 const multi=(name,title,rows)=>`<label class="rs-label" for="${name}">${esc(title)}</label><select class="rs-select" id="${name}" name="${name}" multiple size="5">${rows.map(([id,title])=>`<option value="${esc(id)}">${esc(title)}</option>`).join('')}</select>`;
 const values=(f,name)=>Array.from(f.elements[name]?.selectedOptions||[],o=>o.value);
 async function load(){
  const s=state();if(!project())return;
  if(s.view==='practice')s.practiceState=await api.get(BASE+'/projects/'+project().id+'/learning');
  if(s.view==='documents')s.screening=await api.get(BASE+'/projects/'+project().id+'/screening');
  if(s.view==='data'&&!Object.hasOwn(s.snapshot?.record_counts||{},s.historyKind||''))s.historyKind=Object.keys(s.snapshot?.record_counts||{})[0]||'note';
 }
 function practice(){
  const s=state(),m=mod();if(!m)return '<section class="rs-card">Curriculum is unavailable.</section>';
  const status=moduleStatus();const task=records('practice').filter(p=>p.module_id===m.id&&p.status==='awaiting_attempt').at(-1);
  const outcomes=records('practice_outcome').filter(p=>p.module_id===m.id);const last=outcomes.at(-1);
  const help=task?records('practice_help').filter(p=>p.practice_id===task.id).at(-1):null;
  return `<div class="rs-two"><section class="rs-card"><span class="rs-kicker">Prerequisites, not a global ability score</span><h2>Build the next capability.</h2>${select('practice-module','Learning module',(s.modules||[]).map(m=>[m.id,m.title]),m.id)}<p>${badge(status?.status||'Not assessed')}</p><p class="rs-small">Prerequisites: ${esc(m.prerequisites.join(', ')||'None')}. Pending: ${esc(status?.missing_prerequisites?.join(', ')||'None recorded')}.</p><div class="rs-row">${btn('module-lesson','Study the explanation')}${btn('module-example','Read the worked example')}</div>${s.moduleMaterial?`<div class="rs-reading" style="margin-top:18px">${esc(s.moduleMaterial)}</div>`:''}<hr class="rs-divider"><h3>Self-check</h3>${m.self_check.map(x=>`<p>${esc(x)}</p>`).join('')}<p class="rs-small rs-muted">Only the numerical or selected answer is automatically checked. Your reasoning is saved, not semantically graded. Assessment conditions are self-declared.</p>${btn('transfer','Record an independent-task review')} ${btn('portfolio','Review practice across my projects')}</section><section class="rs-card"><h2>${task?'Your current practice':'Try a formative task'}</h2>${task?`<p class="rs-reading">${esc(task.problem.prompt)}</p><div class="rs-row">${btn('practice-hint','Request a hint')}${btn('practice-solution','Show solution; record assistance')}</div>${help?`<div class="rs-banner">${esc(help.content)}</div>`:''}${form('practice-answer',(task.problem.type==='choice'?select('answer','Your selected answer',task.problem.options.map((o,i)=>[String(i),o]),'0'):label('answer','Your numerical answer or fraction'))+area('reasoning','Show the method, intermediate steps, and your check')+label('confidence','Confidence before checking (0–100)','number',50)+select('external_assistance','Help outside this task',[['none declared','None declared'],['used','I used external help']],'none declared'),'Submit my attempt')}<p class="rs-small">Assistance on this task: ${esc(task.assistance.join(', ')||'none recorded')}.</p>${btn('withdraw-practice','Withdraw this task')}`:form('practice-start',area('override_reason','Prerequisite override reason (only needed when prerequisites are pending)','',false),'Start a new task')}${last?`<hr class="rs-divider"><h3>Latest recorded feedback</h3>${badge(last.correct?'Limited check passed':'Revise the method',last.correct)} ${badge(last.assisted?'Assisted':'No assistance declared')}<p>${esc(last.diagnostic)}</p><div class="rs-reading">${esc(last.solution)}</div><p class="rs-small">Next heuristic review: ${esc(last.review_due)}.</p>`:''}<hr class="rs-divider"><h3>Suggested next work</h3>${(s.practiceState?.recommendations||[]).map(r=>`<p>${esc(r.module_id)} — ${esc(r.reason)}</p>`).join('')||'<p>Use the module list or review prior attempts.</p>'}<p class="rs-small rs-muted">Spacing is a transparent heuristic, not FSRS or a calibrated memory model. Choice items repeat their concept; delayed transfer still needs a new task.</p></section></div>`;
 }
 function documents(){
  const s=state(),viewer=s.documentViewer;const page=Number(s.documentPage||1);
  return `<div class="rs-two"><div class="rs-stack"><section class="rs-card"><h2>Import authorized material</h2><p>Keep bibliographic discovery separate from inspection. Files are parsed locally; importing a PDF does not inspect its tables, figures or reading order.</p>${form('document-import',select('source_id','Bibliographic source',options(records('source')),'')+'<label class="rs-label" for="docfile">UTF-8 text, Markdown, or PDF (up to 8 MB; host limits may be lower)</label><input class="rs-input" id="docfile" name="docfile" type="file" accept=".txt,.md,.pdf" required>'+area('rights','Permission, license and acquisition provenance'),'Import locally')}<p class="rs-small">Create a source under Evidence first. Image-only PDFs are not OCR processed. No links inside a document are followed.</p></section><section class="rs-card"><h2>Document versions</h2>${records('document').map(d=>`<article class="rs-source"><h3>${esc(d.filename)}</h3><p>${d.page_count??d.pages?.length} page(s) · available, not verified</p><code>${esc(d.content_sha256)}</code><p><button class="rs-btn" data-document="${d.id}">Read and select a passage</button></p></article>`).join('')||'<p>No documents imported.</p>'}</section><section class="rs-card"><h2>Screening and evidence review</h2><div class="rs-row">${btn('screen','Record a screening decision')}${btn('support','Review claim support')}</div><p class="rs-small">Disagreements stay visible; counts describe only the recorded corpus.</p>${(s.screening?.rows||[]).map(r=>`<p><code>${esc(r.source_id.slice(0,8))}</code> · ${esc(r.stage)} · ${badge(r.decision)} ${r.conflict?'conflict':''} ${r.stale?'stale':''}</p>`).join('')}</section></div><section class="rs-card"><h2>${viewer?esc(viewer.filename):'Inspect before interpreting'}</h2>${viewer?`${select('document-page','Page',viewer.pages.map((_,i)=>[String(i+1),String(i+1)]),String(page))}<pre class="rs-pre rs-document-text">${esc(viewer.pages[page-1])}</pre>${form('document-quote',area('quote','Exact passage copied from this page')+label('start','Starting character offset (leave blank to locate a unique exact match)','number','',false)+area('interpretation','Your interpretation, scope, and uncertainty'),'Save exact passage and reading record')}`:'<p>Select a document on the left. Save an exact quotation and its interpretation. The offset check establishes text provenance, not scientific entailment.</p>'}<hr class="rs-divider"><h3>Recorded passages</h3>${records('passage').slice(-8).map(r=>`<div class="rs-source"><code>${r.id}</code><blockquote>${esc(r.quote)}</blockquote><p class="rs-small">Page ${r.page}, characters ${r.start}–${r.end}</p><p>${esc(r.interpretation)}</p></div>`).join('')}</section></div>`;
 }
 function data(){
  const s=state(),p=project();
  return `<div class="rs-two"><section class="rs-card"><h2>Keep data separate from code.</h2><p>Export and backup are different. Project ZIP exports preserve selected research records. Stopped-controller backups preserve the database and workspaces; optional encrypted backup uses authenticated encryption.</p><div class="rs-row">${btn('export','Export research bundle')}${btn('private-export','Export private archive')}${btn('html-export','Export safe HTML manuscript')}${btn('import','Import a private archive')}</div><hr class="rs-divider"><h3>${p.archived_at?'This project is archived':'Archive before erasure'}</h3><p class="rs-small">Archiving stops modifications. Erasure requires a fresh preview and the exact title; unresolved work must be resolved first. Native KiroCrew sessions, existing exports and backups are not erased by this app.</p>${p.archived_at?`${btn('restore-project','Restore archived project')} ${btn('delete-preview','Preview permanent erasure')}`:btn('archive-project','Archive this project')}<hr class="rs-divider"><h3>Encrypted backup commands</h3><pre class="rs-pre">Stop the controller first.
python tools/data.py backup --home YOUR_DATA_HOME --output backup.rsb --encrypted
python tools/data.py restore --home EMPTY_TARGET_HOME --archive backup.rsb --encrypted</pre><p class="rs-small">Run <code>python tools/data.py --help</code> for the actual argument syntax. Passphrases are prompted, not saved in the command line. Backups and temporary plaintext files require appropriate local protection; this is not secure media erasure.</p>${btn('retention','Preview archived projects older than 90 days')}<hr class="rs-divider"><h3>Continue an imported project</h3><p>Selected research records can be re-linked after review. Imported sources return as metadata requiring inspection; historical runs become observations, not new executions. No learning gates, active policies or approvals are restored.</p>${btn('adopt-archive','Adopt selected historical records')}</section><section class="rs-card"><h2>Bounded history</h2><p class="rs-small">List views are bounded. Fetch exact records explicitly when you need their full inputs. A changed revision invalidates the pagination cursor.</p>${select('history-kind','Record type',Object.keys(s.snapshot?.record_counts||{}).map(x=>[x,x.replace(/_/g,' ')]),s.historyKind||'note')}${btn('history-first','Load first page')}${s.history?.next_before?btn('history-next','Next page'):''}<p class="rs-small">Snapshot: ${s.snapshot?.snapshot_revision}. ${s.snapshot?.truncated?'Older records are available through history.':'All current records fit in the list window.'}</p>${(s.history?.records||[]).map(r=>`<article class="rs-source"><p>${badge(r.kind)} <code>${r.id}</code></p>${jsonbox(r)}<button class="rs-btn" data-exact="${r.id}">Read exact record</button></article>`).join('')}</section></div>`;
 }
 function improvementPanel(){return `<section class="rs-card"><h2>Prospective challenge and semantic review</h2><p>Public checks alone cannot qualify a candidate. Freeze independently constructed cases before proposing it, then compare baseline and candidate repeatedly. A suite is reserved for one candidate. Independence is declared, not certified.</p>${btn('suite','Create a challenge suite')}<div class="rs-small">${records('challenge_suite').map(s=>`<p><code>${s.id}</code> · ${esc(s.name)} · ${s.case_count??s.cases?.length} cases</p>`).join('')}</div><hr class="rs-divider"><h3>Canary decisions waiting for judgment</h3>${records('triage').filter(t=>t.canary&&t.candidate_id===project().active_policy&&!records('canary_review').some(r=>r.triage_id===t.id)).map(t=>`<p>${esc(t.decision)}: ${esc(t.reason)}</p><button class="rs-btn" data-canary="${t.id}">Review this trial output</button>`).join('')||'<p>No current pending canary review.</p>'}<p class="rs-small">Valid JSON does not mean scientifically correct. A semantic failure rolls the prompt back; an uncertain review does not earn a successful use.</p></section>`;}
 function dialog(d){
  if(d.type==='full-record')return '<h2>Exact authenticated record</h2>'+jsonbox(d.record)+'<p class="rs-small">Private source or evaluation content may be present. Do not put challenge answers into proposal evidence.</p>';
  if(d.type==='method-content')return '<h2>Method procedure</h2><div class="rs-reading">'+esc(d.content)+'</div>';
  if(d.type==='iris')return '<h2>Reproduce the Iris holdout study</h2><p>This uses the bundled empirical dataset, train-only preprocessing and a weak majority baseline. It is an educational comparison, not a new discovery.</p>'+form('iris',label('seeds','Predeclared seeds (comma separated)','text','11,42,1936')+label('test_per_class','Test observations per class (5–25)','number',15),'Review execution plan');
  if(d.type==='campaign')return '<h2>Plan an evidence-producing campaign</h2><p>The model chooses only among approved document pages and fixed experiments. It cannot supply a URL, shell command or new tool. Reserve calls for synthesis and criticism.</p>'+form('campaign',multi('documents','Documents authorized for this run',options(records('document')))+select('experiment','Fixed experiment',['iris','sampling','none'],'iris')+label('rounds','Maximum evidence rounds (1–8)','number',3)+label('seconds','Wall-clock ceiling (seconds)','number',600)+label('tokens','Maximum output tokens per call','number',4000)+modelField('Model for this campaign'),'Review exact inventory');
  if(d.type==='suite')return '<h2>Freeze a prospective challenge suite</h2><p>Supply 4–24 independently constructed cases, including at least two answer categories and a critical case. Do not copy the public corpus. This is private evaluation material, never candidate-generation evidence.</p>'+form('suite',label('name','Suite name')+label('reviewer','Case author/reviewer')+area('independence','How were these cases constructed independently and protected from tuning?')+area('cases','JSON array of cases: claim, access, passage, expected, critical, rationale, source','[\n  {"claim":"REPLACE", "access":"provided_material", "passage":"REPLACE", "expected":"insufficient", "critical":true, "rationale":"REPLACE", "source":"REPLACE"}\n]'),'Freeze suite');
  if(d.type==='evaluate-v3')return '<h2>Compare the exact candidate</h2><p>Public-only evaluation is allowed for diagnostics, not promotion. Independent cases must predate the candidate. Expected answers are withheld from evaluated models.</p>'+form('evaluate-v3',select('suite_id','Challenge suite',[['','Public regression only'],...options(records('challenge_suite'))],'')+label('repetitions','Independent repetitions (2–3)','number',2)+label('seconds','Wall-clock ceiling (seconds)','number',1800)+label('tokens','Maximum output tokens per call','number',2000)+modelField('Model for this comparison'),'Review evaluation plan');
  if(d.type==='canary')return '<h2>Review scientific meaning, not JSON shape</h2><p>'+esc(d.record.reason)+'</p>'+form('canary',select('verdict','Your judgment',[['acceptable','Acceptable'],['semantic_failure','Semantic failure'],['uncertain','Uncertain']],'uncertain')+label('reviewer','Reviewer')+area('rationale','Compare the exact claim and evidence; explain your judgment'),'Record semantic review');
  if(d.type==='screen')return '<h2>Record a screening decision</h2><p>Full-text screening is your attestation of inspection; text extraction alone does not establish it. Existing disagreements remain in history.</p>'+form('screen',select('source_id','Source',options(records('source')),'')+select('protocol_id','Protocol',options(records('protocol')),'')+select('stage','Stage',[['title_abstract','Title and abstract'],['full_text','Full text']],'title_abstract')+select('decision','Decision',['include','exclude','uncertain'],'uncertain')+label('reviewer','Reviewer')+area('reason','Eligibility rule and reasoning'),'Save screening decision');
  if(d.type==='support')return '<h2>Review exact claim support</h2>'+form('support',select('claim_id','Claim',records('claim').map(r=>[r.id,r.statement.slice(0,100)]),'')+multi('passages','Relevant recorded passages',records('passage').map(r=>[r.id,r.quote.slice(0,100)]))+select('decision','Evidence relation',['supported','contradicted','insufficient'],'insufficient')+label('reviewer','Reviewer')+area('rationale','How does the evidence match or fail to match this exact claim?'),'Record support review');
  if(d.type==='archive-project')return '<h2>Archive this project</h2>'+form('archive-project',area('reason','Why archive this project?'),'Archive; do not delete');
  if(d.type==='erase')return '<h2>Permanent local erasure</h2><pre class="rs-pre">'+esc(JSON.stringify(d.preview,null,2))+'</pre>'+form('erase',label('confirm_title','Type the exact project title')+check('confirm','Erase these local database records and this workspace. Existing backups, exports and native sessions remain my responsibility.'),'Erase the previewed project');
  if(d.type==='retention')return '<h2>Retention preview — no automatic deletion</h2>'+jsonbox(d.result);
  if(d.type==='adopt-archive')return '<h2>Re-link selected historical research</h2><p>Select dependencies too: sources before claims, claims before manuscript. Everything is validated in one transaction. Learning and execution authority cannot be imported.</p>'+form('adopt-archive',multi('originals','Historical records',records('imported_record').filter(r=>['source','protocol','run','investigation','claim','manuscript','venue','note','report'].includes(r.original.kind)).map(r=>[r.original.id,`${r.original.kind} · ${r.original.title||r.original.section||r.original.tool||r.original.id.slice(0,8)}`]))+area('reason','Your review and intended use')+check('confirm','I understand these are unverified historical materials, not new executions or learning credit.'),'Adopt selected records');
  if(d.type==='withdraw-practice')return '<h2>Withdraw the open practice</h2>'+form('withdraw-practice',area('reason','Why withdraw this task?'),'Withdraw; retain history');
  if(d.type==='portfolio')return '<h2>Practice across retained projects</h2><p>'+esc(d.result.scope)+'</p><p>'+esc(d.result.notice)+'</p><div class="rs-stack">'+d.result.modules.filter(m=>m.attempts).map(m=>'<article class="rs-source"><h3>'+esc(m.title)+'</h3><p>'+m.attempts+' checks in '+m.project_count+' project(s); '+m.unassisted_correct_checks+' current unassisted correct checks; '+m.days_observed+' days observed.</p><p>'+m.assisted_checks+' assisted; '+m.incorrect_checks+' incorrect; '+m.stale_curriculum_checks+' on earlier curriculum.</p></article>').join('')+'</div>';
  if(d.type==='transfer')return '<h2>Record a new-task review</h2><p>A named reviewer can assess a different task. The software does not certify reviewer identity, independence, or task novelty.</p>'+form('transfer',select('module_id','Module',(state().modules||[]).map(m=>[m.id,m.title]),mod()?.id)+area('task','New task and assessment conditions')+area('answer','Learner answer')+label('reviewer','Reviewer name/role')+area('rubric','Task-specific rubric')+label('score','Rubric score (0–4)','number',0)+select('assistance','Assistance',['none declared','hint','worked example','model assisted'],'none declared')+area('rationale','Evidence supporting the assessment'),'Record the review');
  return null;
 }
 async function submit(type,d,f){
  const s=state();
  if(type==='practice-start'){await command('practice.start',{module_id:mod().id,override_reason:d.override_reason});return true;}
  if(type==='practice-answer'){
   const task=records('practice').find(p=>p.module_id===mod().id&&p.status==='awaiting_attempt');
   await command('practice.answer',{practice_id:task.id,answer:task.problem.type==='choice'?Number(d.answer):d.answer,reasoning:d.reasoning,confidence:Number(d.confidence),external_assistance:d.external_assistance});return true;
  }
  if(type==='withdraw-practice'){const task=records('practice').find(p=>p.module_id===mod().id&&p.status==='awaiting_attempt');await command('practice.withdraw',{practice_id:task.id,reason:d.reason});s.dialog=null;return true;}
  if(type==='transfer'){await command('transfer.review',{...d,score:Number(d.score)});s.dialog=null;return true;}
  if(type==='document-import'){
   const file=f.elements.docfile.files[0];if(!file||file.size>8_000_000)throw new Error('Select an authorized document no larger than 8 MB.');
   const bytes=new Uint8Array(await file.arrayBuffer());let parts=[];
   for(let i=0;i<bytes.length;i+=32768)parts.push(String.fromCharCode(...bytes.subarray(i,i+32768)));
   await api.post(BASE+'/documents',{project_id:project().id,source_id:d.source_id,filename:file.name,content_base64:btoa(parts.join('')),rights:d.rights,revision:project().revision,key:uid()});await refresh(false);return true;
  }
  if(type==='document-quote'){
   const page=Number(s.documentPage||1),value=s.documentViewer.pages[page-1];let start;
   // The controller validates offsets as Unicode CODE POINTS, while
   // String.indexOf and .length count UTF-16 code units. On a page holding any
   // non-BMP character (an emoji, or a mathematical alphanumeric such as the
   // italic n used in statistical writing) every later offset is shifted by one
   // per such character, so an exactly-copied passage was refused with
   // quote_mismatch and there was no workaround. Locate in code points instead.
   const chars=[...value],needle=[...d.quote];
   const findAt=from=>{outer:for(let i=Math.max(0,from);i<=chars.length-needle.length;i++){for(let j=0;j<needle.length;j++){if(chars[i+j]!==needle[j])continue outer;}return i;}return -1;};
   if(d.start===''){start=findAt(0);if(start<0)throw new Error('The exact passage is not on this page.');if(findAt(start+1)>=0)throw new Error('The passage occurs more than once. Specify its starting character offset.');}
   else start=Number(d.start);
   await command('document.quote',{document_id:s.documentViewer.id,page,start,end:start+needle.length,quote:d.quote,interpretation:d.interpretation});return true;
  }
  if(type==='screen'){await command('screening.save',d);s.dialog=null;return true;}
  if(type==='support'){await command('support.review',{claim_id:d.claim_id,decision:d.decision,passage_ids:values(f,'passages'),rationale:d.rationale,reviewer:d.reviewer});s.dialog=null;return true;}
  if(type==='iris'){await plan('iris',{seeds:ids(d.seeds).map(Number),test_per_class:Number(d.test_per_class)});return true;}
  if(type==='campaign'){
   const rounds=Number(d.rounds);const experiments=d.experiment==='none'?[]:[{tool:d.experiment,spec:d.experiment==='iris'?{seeds:[11,42,1936],test_per_class:15}:{n_small:25,n_large:100,repetitions:200,seed:2026}}];
   await plan('campaign',{document_ids:values(f,'documents'),experiments,rounds,max_calls:rounds+2,seconds:Number(d.seconds),tokens:Number(d.tokens),model:d.model});return true;
  }
  if(type==='suite'){let cases;try{cases=JSON.parse(d.cases);}catch{throw new Error('Cases must be a JSON array.');}await command('suite.create',{name:d.name,reviewer:d.reviewer,independence:d.independence,cases});s.dialog=null;return true;}
  if(type==='evaluate-v3'){
   const suite=records('challenge_suite').find(r=>r.id===d.suite_id),repetitions=Number(d.repetitions);const calls=16+(suite?2*(suite.case_count??suite.cases.length)*repetitions:0);
   const spec={candidate_id:s.dialog.candidate_id,max_calls:calls,seconds:Number(d.seconds),tokens:Number(d.tokens),model:d.model,repetitions};if(suite)spec.suite_id=suite.id;
   await plan('evaluate',spec);return true;
  }
  if(type==='canary'){await command('canary.review',{...d,triage_id:s.dialog.record.id});s.dialog=null;return true;}
  if(type==='archive-project'){await command('project.archive',d);s.dialog=null;return true;}
  if(type==='erase'){
   const p=s.dialog.preview;await api.post(BASE+'/erase',{project_id:p.project_id,preview_hash:p.hash,revision:p.revision,confirm_title:d.confirm_title,confirm:d.confirm==='on'});
   s.projects=(await api.get(BASE+'/projects')).projects;s.snapshot=s.projects.length?await api.get(BASE+'/projects/'+s.projects[0].id):null;s.dialog=null;s.documentViewer=null;s.history=null;return true;
  }
  if(type==='adopt-archive'){await command('archive.adopt',{original_ids:values(f,'originals'),reason:d.reason,confirm:d.confirm==='on'});s.dialog=null;return true;}
  return false;
 }
 async function click(b,a){
  const s=state();
  const dialogs={'iris-plan':'iris','campaign-plan':'campaign','suite':'suite','screen':'screen','support':'support','archive-project':'archive-project','adopt-archive':'adopt-archive','withdraw-practice':'withdraw-practice','transfer':'transfer'};
  if(dialogs[a]){if(dialogs[a]==='campaign')openModelDialog('campaign');else s.dialog={type:dialogs[a]};return true;}
  if(b.dataset.evaluate){openModelDialog('evaluate-v3',{candidate_id:b.dataset.evaluate});return true;}
  if(b.dataset.canary){s.dialog={type:'canary',record:await exact(b.dataset.canary)};return true;}
  if(b.dataset.document){s.documentViewer=await exact(b.dataset.document);s.documentPage=1;return true;}
  if(b.dataset.exact){s.dialog={type:'full-record',record:await exact(b.dataset.exact)};return true;}
  if(b.dataset.method){const r=await api.get(BASE+'/methods/'+b.dataset.method);s.dialog={type:'method-content',content:r.content};return true;}
  if(a==='module-lesson'||a==='module-example'){const r=await command('module.access',{module_id:mod().id,kind:a==='module-lesson'?'lesson':'worked_example'});s.moduleMaterial=r.content;return true;}
  if(a==='practice-hint'||a==='practice-solution'){
   const task=records('practice').find(t=>t.module_id===mod().id&&t.status==='awaiting_attempt');await command('practice.help',{practice_id:task.id,level:a==='practice-hint'?'hint':'solution'});return true;
  }
  if(a==='restore-project'){await command('project.restore',{});return true;}
  if(a==='delete-preview'){s.dialog={type:'erase',preview:await api.get(BASE+'/projects/'+project().id+'/deletion-preview')};return true;}
  if(a==='portfolio'){s.dialog={type:'portfolio',result:await api.get(BASE+'/projects/'+project().id+'/learning?portfolio=1')};return true;}
  if(a==='retention'){s.dialog={type:'retention',result:await api.get(BASE+'/retention?days=90')};return true;}
  if(a==='history-first'||a==='history-next'){
   const kind=s.historyKind||'note';
   let path=BASE+'/projects/'+project().id+'/records?kind='+encodeURIComponent(kind)+'&limit=20&revision='+project().revision;
   if(a==='history-next'&&s.history?.next_before)path+='&before='+s.history.next_before;
   s.history=await api.get(path);return true;
  }
  if(a==='html-export'){
   const blob=await api.download(BASE+'/projects/'+project().id+'/manuscript.html');const u=URL.createObjectURL(blob);const a=document.createElement('a');a.href=u;a.download='research-manuscript.html';a.click();setTimeout(()=>URL.revokeObjectURL(u),2000);return true;
  }
  return false;
 }
 function change(e){
  const s=state();if(e.target.id==='practice-module'){s.practiceModule=e.target.value;s.moduleMaterial=null;return true;}
  if(e.target.id==='document-page'){s.documentPage=Number(e.target.value);return true;}
  if(e.target.id==='history-kind'){s.historyKind=e.target.value;s.history=null;return true;}
  return false;
 }
 return {practice,documents,data,improvementPanel,dialog,submit,click,change,load};
}
