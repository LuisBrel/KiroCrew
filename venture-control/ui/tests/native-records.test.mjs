import test from 'node:test';import assert from 'node:assert/strict'
import {readback,artifactHref,recordPath,newGenerationGuard} from '../src/native-records.mjs'
const live={status:'live',items:[{id:'real'}],origin:'native-artifacts',observed_at:'2026-01-01T00:00:00Z'}
test('actual native rows pass without invented state',()=>assert.equal(readback(live),live))
test('empty is a successful native result, not unknown',()=>assert.equal(readback({...live,status:'empty',items:[]}).status,'empty'))
for(const v of [null,[],{}, {...live,items:null},{...live,status:'empty'}, {...live,observed_at:null},{status:'unavailable',items:[]}])test('invalid data refuses: '+JSON.stringify(v),()=>assert.throws(()=>readback(v)))
test('explicit unavailable and unconfigured states are not zero counts',()=>{assert.equal(readback({status:'unavailable',items:null}).items,null);assert.equal(readback({status:'unconfigured',items:null}).items,null)})
for(const slug of ['../x','x/y','https://host','<script>','',null])test('unsafe artifact link '+slug,()=>assert.throws(()=>artifactHref(slug)))
test('artifact link constructed from bounded native identity',()=>assert.equal(artifactHref('saved-report'),'/artifacts/saved-report'))
test('scope values are encoded, not injected',()=>assert.equal(recordPath('knowledge',{source_id:'a&b'}),'/api/apps/venture-control/records/knowledge?source_id=a%26b'))
test('unknown service path refused',()=>assert.throws(()=>recordPath('delete')))
test('stale responses ignored after change/deselect/unmount',()=>{const g=newGenerationGuard(),one=g.begin();assert.equal(g.accepts(one),true);const two=g.begin();assert.equal(g.accepts(one),false);assert.equal(g.accepts(two),true);g.invalidate();assert.equal(g.accepts(two),false);const three=g.begin();g.dispose();assert.equal(g.accepts(three),false);assert.throws(()=>g.begin())})
