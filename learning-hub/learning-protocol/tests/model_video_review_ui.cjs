const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const html=fs.readFileSync(process.argv[2],"utf8");
const source=html.match(/<script>([\s\S]*?)<\/script>/)[1];
class Element{
 constructor(){this.children=[];this.events={};this.attrs={};this.value="1";this.textContent="";this.currentTime=2;this.paused=true;}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this.attrs[k]=v}
 addEventListener(k,v){this.events[k]=v}
 pause(){this.paused=true} load(){this.loaded=true}
 play(){this.paused=false;return Promise.resolve()}
}
const els=new Map();
const document={getElementById:id=>{if(!els.has(id))els.set(id,new Element());return els.get(id)},createElement:()=>new Element()};
vm.runInNewContext(source,{document});
const el=id=>els.get(id);
assert.equal(el("topics").children.length,2);
const first=el("video").src;
el("variants").children[1].onclick();
assert.notEqual(el("video").src,first);
assert.match(el("review").textContent,/reverse playback/i);
el("topics").children[1].onclick();
assert.match(el("title").textContent,/German/);
el("answers").children[0].onclick();assert.match(el("feedback").textContent,/Try again/);
el("answers").children[1].onclick();assert.match(el("feedback").textContent,/Correct/);
el("speed").value="0.5";el("speed").onchange();assert.equal(el("video").playbackRate,0.5);
el("replay").onclick();assert.equal(el("video").currentTime,0);assert.equal(el("video").paused,false);
el("video").events.error();assert.match(el("review").textContent,/could not load/);
console.log("PASS: topic/outcome selection, reversal label, quiz reasoning, speed, replay and missing media handling. DOM mock only; no live browser/video acceptance.");
