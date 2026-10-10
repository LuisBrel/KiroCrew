'use strict';
(() => {
  const node=document.getElementById('learning-audio-data'); if(!node)return;
  const data=JSON.parse(node.textContent), byId=new Map(data.studios.map(s=>[s.id,s]));
  const at=id=>data.attempts[id]||(data.attempts[id]={answers:byId.get(id).questions.map(()=>null),plays:0,transcript:false,slow:false,source:null,first:null,latest:null});
  const one=(attribute,id)=>document.querySelector(`[${attribute}="${id}"]`);
  const changed=()=>{node.textContent=JSON.stringify(data).replace(/</g,'\\u003c').replace(/>/g,'\\u003e').replace(/&/g,'\\u0026');document.dispatchEvent(new Event('lp-personal-change'));};
  function result(id) {
    const s=byId.get(id),a=data.attempts[id];
    if(!a||!a.latest)return;
    one('data-result',id).textContent=`${a.latest.correct}/${s.questions.length} · ${a.latest.condition}. First recorded attempt: ${a.first.correct}/${s.questions.length} (${a.first.condition}). `+s.questions.map((q,i)=>`${i+1}: ${q.options[q.correct]}. ${q.reason}`).join(' ');
  }
  for(const s of data.studios){
    const a=data.attempts[s.id];
    if(a)for(let i=0;i<a.answers.length;i++){
      const radio=document.querySelector(`[data-answer="${s.id}:${i}"][value="${a.answers[i]}"]`);
      if(radio){radio.checked=true;radio.setAttribute('checked','');}
    }
    const own=data.recordings[s.id];if(own)one('data-own-audio',s.id).src=own.data_url;
    const p=data.pronunciation[s.id];if(p){
      for(const [key,value] of Object.entries(p.dimensions||{})){const select=one('data-dimension',s.id+':'+key);if(select)select.value=String(value);}one('data-reviewer',s.id).value=p.reviewer||'';one('data-pronunciation-notes',s.id).value=p.notes||'';}
    result(s.id);
  }
  document.querySelectorAll('[data-answer]').forEach(input=>input.addEventListener('change',()=>{
    const [id,index]=input.dataset.answer.split(':');at(id).answers[Number(index)]=Number(input.value);
    document.querySelectorAll(`[data-answer="${input.dataset.answer}"]`).forEach(n=>n.toggleAttribute('checked',n.checked));changed();
  }));
  document.querySelectorAll('[data-listen]').forEach(audio=>{
    audio.addEventListener('play',()=>{const a=at(audio.dataset.listen);a.plays++;a.source='embedded personal recording';a.slow ||= audio.playbackRate!==1;changed();});
    audio.addEventListener('ratechange',()=>{if(audio.playbackRate!==1){at(audio.dataset.listen).slow=true;changed();}});
  });
  document.querySelectorAll('[data-speak]').forEach(button=>button.addEventListener('click',()=>{
    const id=button.dataset.speak,studio=byId.get(id),audio=one('data-listen',id);
    if(audio.getAttribute('src')){audio.currentTime=0;audio.play().catch(e=>one('data-result',id).textContent=e.message);return;}
    if(!('speechSynthesis' in window)){one('data-result',id).textContent='No local speech interface available. Use your personal prepared audio or the official listening source.';return;}
    const voice=speechSynthesis.getVoices().find(v=>v.localService&&/^de[-_]/i.test(v.lang));
    if(!voice){one('data-result',id).textContent='No on-device German voice is available. No remote voice or network fallback will be used.';return;}
    speechSynthesis.cancel();const utterance=new SpeechSynthesisUtterance(studio.transcript);
    utterance.voice=voice;utterance.lang=voice.lang;utterance.rate=1;
    utterance.onstart=()=>{const a=at(id);a.plays++;a.source='on-device voice: '+voice.name;changed();};
    utterance.onerror=e=>one('data-result',id).textContent='Local speech did not finish: '+e.error;
    speechSynthesis.speak(utterance);
  }));
  document.querySelectorAll('[data-transcript]').forEach(details=>details.addEventListener('toggle',()=>{
    if(details.open){at(details.dataset.transcript).transcript=true;changed();}
  }));
  document.querySelectorAll('[data-score]').forEach(button=>button.addEventListener('click',()=>{
    const id=button.dataset.score,a=at(id),s=byId.get(id);
    if(a.answers.some(v=>v===null)){one('data-result',id).textContent='Answer every question before checking this attempt.';return;}
    const condition=a.plays===0?'not a listening attempt':a.transcript||a.slow||a.feedback?'assisted listening/reading':'audio-only self-report';
    const score={correct:a.answers.filter((v,i)=>v===s.questions[i].correct).length,condition,plays:a.plays,source:a.source};
    if(a.first===null)a.first=structuredClone(score);a.latest=score;a.feedback=true;result(id);changed();
  }));
  for(const attr of ['data-reviewer','data-pronunciation-notes'])document.querySelectorAll('['+attr+']').forEach(input=>input.addEventListener('input',()=>{
    const id=input.getAttribute(attr);
    data.pronunciation[id]={...(data.pronunciation[id]||{}),reviewer:one('data-reviewer',id).value,notes:one('data-pronunciation-notes',id).value,
      audio_available:!!data.recordings[id],status:'listener/self-report; not automatic proficiency scoring'};changed();
  }));
  document.querySelectorAll('[data-own-audio]').forEach(audio=>audio.addEventListener('play',()=>{
    const id=audio.dataset.ownAudio;if(!data.recordings[id])return;
    data.pronunciation[id]={...(data.pronunciation[id]||{}),recording_played:true,status:'listener/self-report only'};changed();
  }));
  document.querySelectorAll('[data-dimension]').forEach(select=>select.addEventListener('change',()=>{
    const [id,key]=select.dataset.dimension.split(':'),value=Number(select.value);
    if(!data.recordings[id]||!data.pronunciation[id]?.recording_played){select.value='0';one('data-result',id).textContent='Attach and listen to the recording before rating pronunciation. Text alone is not evidence.';return;}
    if(!Number.isInteger(value)||value<0||value>3){select.value='0';return;}
    const review=data.pronunciation[id];review.dimensions={...(review.dimensions||{}),[key]:value};changed();
  }));
  document.querySelectorAll('[data-recording]').forEach(input=>input.addEventListener('change',()=>{
    const id=input.dataset.recording,file=input.files[0];input.value='';if(!file)return;
    if(!/\.(wav|mp3|m4a)$/i.test(file.name)||file.size>4*1024*1024){one('data-result',id).textContent='Use a local WAV, MP3 or M4A recording no larger than 4 MB.';return;}
    const reader=new FileReader();reader.onload=()=>{
      const value=String(reader.result);
      const retained=Object.entries(data.recordings).filter(([key])=>key!==id).reduce((n,[,r])=>n+r.data_url.length,0);
      if(retained+value.length>16*1024*1024){one('data-result',id).textContent='Personal-recording budget exceeded. Keep long recordings separately.';return;}
      if(!/^data:(audio\/[a-z0-9.+-]+|application\/octet-stream);base64,/i.test(value)){one('data-result',id).textContent='Unsupported recording MIME type.';return;}
      data.recordings[id]={name:file.name,size:file.size,data_url:value,scope:'personal learner-supplied recording; not uploaded'};
      one('data-own-audio',id).src=value;
      if(data.pronunciation[id])data.pronunciation[id]={...data.pronunciation[id],audio_available:true,recording_played:false,dimensions:{},status:'Recording changed; prior notes are not a current pronunciation assessment.'};
      document.querySelectorAll('[data-dimension]').forEach(n=>{if(n.dataset.dimension.startsWith(id+':'))n.value='0';});
      changed();one('data-result',id).textContent='Local recording attached. A listener must actually hear it before recording pronunciation observations.';
    };reader.onerror=()=>one('data-result',id).textContent='The local recording could not be read.';reader.readAsDataURL(file);
  }));
})();
