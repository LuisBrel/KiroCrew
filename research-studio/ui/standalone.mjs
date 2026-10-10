/** Standalone authenticated transport. Only appearance preferences and guided-tour
 * progress (a status and a step number, no research text) are stored in localStorage. The bearer is confined to memory / this tab's sessionStorage.
 * No automatic write retry: a lost response can mean the action was accepted.
 */
import {mountStudio} from './app.mjs';
let token='';
try {
  const hash=new URLSearchParams(location.hash.slice(1));
  token=hash.get('token')||sessionStorage.getItem('rs-local-token')||'';
  if(token)sessionStorage.setItem('rs-local-token',token);
} catch { /* A parsed URL token remains usable when storage is denied. */ }
if(location.hash)history.replaceState(null,'',location.pathname);
const api={
  get(path){return this.request(path,{method:'GET'});},
  post(path,data){return this.request(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});},
  async request(path,init={}) {
    let response;
    try {
      response=await fetch(path,{...init,redirect:'error',signal:AbortSignal.timeout(45000),headers:{...init.headers,Authorization:'Bearer '+token,'X-Studio-Client':'1'}});
    } catch {
      throw new Error(init.method==='POST'
        ? 'The request was interrupted. Its outcome may be unknown. Refresh the project and inspect its records before retrying; no automatic retry was made.'
        : 'The controller could not be reached. Check that it is running and reopen its private URL.');
    }
    let data;
    try {data=await response.json();} catch {throw new Error('The controller returned an unreadable response. Inspect the project before retrying a change.');}
    if(!response.ok)throw new Error(data.error||'Request failed: HTTP '+response.status);
    return data;
  },
  async download(path){const r=await fetch(path,{redirect:'error',signal:AbortSignal.timeout(90000),headers:{Authorization:'Bearer '+token}});if(!r.ok)throw new Error('Export failed: HTTP '+r.status);return r.blob();}
};
mountStudio(document.querySelector('#studio'),{api,host:false});
