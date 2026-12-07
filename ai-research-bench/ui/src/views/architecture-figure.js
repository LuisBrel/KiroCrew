/* Shared, offline renderer for the Harkness terminal window and AI Research Workbench. */
(function registerArchitectureFigure() {
  'use strict';
  if (customElements.get('harkness-architecture')) return;
  const NS = 'http://www.w3.org/2000/svg';
  function tag(name, attrs = {}, parent, text, svg = false) {
    const element = svg ? document.createElementNS(NS, name) : document.createElement(name);
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, String(value));
    if (text !== undefined) element.textContent = String(text);
    if (parent) parent.append(element);
    return element;
  }
  const draw = (parent, name, attrs, text) => tag(name, attrs, parent, text, true);
  const fonts = 'ui-sans-serif,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif';
  const face = 'Georgia,"Times New Roman",serif';
  const style = [
    ':host{display:block;color-scheme:light;container-type:inline-size;color:#2d2937;line-height:1.45;--violet:#65508e;--ink:#38343d;--teal:#347369;--clay:#9b592d}',
    '*{box-sizing:border-box}.paper{font-family:'+fonts+';border:1px solid #ccc5b5;border-radius:12px;background:#faf7ed;overflow:hidden}',
    'header{padding:18px 22px 14px;display:flex;align-items:end;justify-content:space-between;gap:12px;border-bottom:1px solid #d6cebc}',
    'h2,h3,p{margin:0}h2{font:normal clamp(22px,4cqw,35px)/1.07 '+face+';letter-spacing:-.03em;overflow-wrap:anywhere}',
    '.family,.eyebrow,.small{font:600 10px/1.5 '+fonts+';letter-spacing:.11em;text-transform:uppercase}.family{color:#665b72}.mark{width:37px;flex-shrink:0;color:var(--violet)}',
    '.atlas{display:grid;grid-template-columns:minmax(0,.82fr) minmax(0,1.18fr);background-image:radial-gradient(#dcd5c3 .7px,transparent .8px);background-size:12px 12px}',
    '.panel{min-width:0;padding:16px 13px 10px}.panel+.panel{border-left:1px solid #d6cebc}.heading{display:flex;gap:9px;align-items:baseline;margin:0 6px 6px}.letter{font:italic 20px '+face+';color:var(--violet)}h3{font:normal 19px/1.1 '+face+'}',
    'svg.figure{width:100%;height:auto;max-height:430px;display:block}.figure text{font-family:'+fonts+';fill:var(--ink);pointer-events:none}.figure .label{font-weight:650;font-size:13px}.figure .micro{font-size:10px;fill:#635d66}.figure .over{font-size:9px;font-weight:650;letter-spacing:.8px;fill:#766d78}',
    '.node{cursor:pointer;outline:none}.node .shape{stroke-width:1.45}.node:hover .shape,.node:focus-visible .shape,.node[aria-pressed=true] .shape{stroke:#3c245c;stroke-width:2.8}.node[aria-pressed=true] .label{fill:#4a2d68}',
    '.wire{fill:none;stroke:#675d75;stroke-width:1.35;stroke-linecap:round;stroke-linejoin:round}.path{stroke:#477c73;stroke-dasharray:4 3}.branch{stroke:#927247}.halo{fill:#f4efe4;stroke:#d2c5ad;stroke-dasharray:3 4}.rules{display:flex;gap:13px;flex-wrap:wrap;padding:6px 18px 10px;color:#62586c;font:11px '+fonts+'}.rules span{display:inline-flex;align-items:center;gap:5px}.line{width:19px;border-top:2px solid #675d75}.line.alt{border-color:#477c73;border-top-style:dashed}',
    '.read{background:#eee8f5;border-top:1px solid #cbbfd7;padding:13px 21px 16px}.read .eyebrow{color:#6b537d}.read h3{margin:3px 0 4px;color:#3e2e4c}.read p{font-size:13px;max-width:83ch}.read code{display:block;margin-top:8px;color:#615465;overflow-wrap:anywhere;font:11px/1.5 ui-monospace,Menlo,monospace}.layers{display:flex;align-items:baseline;gap:9px;padding:0 18px 13px;font-size:12px;color:#645a68}.layers select{max-width:70%;color:#362b40;background:#faf8f3;border:1px solid #bab0be;border-radius:4px;padding:3px 6px;font:inherit}',
    '@container(max-width:610px){.atlas{grid-template-columns:1fr}.panel{padding:10px 12px}.panel+.panel{border-left:0;border-top:1px solid #d6cebc}svg.figure{max-height:315px}header{padding:14px}.heading{margin-bottom:4px}.read{padding:12px 15px}}',
    '.edge[data-purpose=weights] .wire{stroke:#396e9c;stroke-dasharray:1 3.4;stroke-width:1.75}.edge[data-purpose=reuse] .wire{stroke:#8c587e;stroke-dasharray:6 2 1 2}.line{position:relative}.rules .weight-line{border-color:#396e9c;border-top-style:dotted}.weight-line:after{content:"";position:absolute;right:-1px;top:-3px;width:3px;height:3px;background:#fff;border:1px solid #396e9c}.rules .reuse-line{border-color:#8c587e;border-top-style:dashed}.reuse-line:after{content:"»";position:absolute;right:-3px;top:-8px;color:#8c587e;font:bold 12px sans-serif}',
    '.journey{background:#e8e4f0;border-block:1px solid #d5cfdf;padding:14px 21px;display:grid;grid-template-columns:1fr auto;gap:4px 14px;align-items:center}.journey .eyebrow{color:#665378}.journey h3{font-size:21px}.journey p{font-size:13px}.journey .selection{grid-column:1/-1}.controls{grid-column:2;grid-row:1/3;display:flex;gap:5px}.controls button,.rules button{border:1px solid #bfb3c7;background:#f8f6fa;color:#4d3c60;border-radius:6px;cursor:pointer;font:600 12px '+fonts+';padding:6px 9px}.controls button:disabled{opacity:.42;cursor:default}button:focus-visible,select:focus-visible{outline:2px solid #624687;outline-offset:2px}.path-read{margin:8px 0;display:grid;grid-template-columns:1fr 1fr;gap:9px}.path-read p{padding:6px 9px;background:#ffffff75;border-left:2px solid #ab99bc}.path-read b{display:block;color:#624e76;font-size:10px;text-transform:uppercase;letter-spacing:.08em}.rules button{display:inline-flex;align-items:center;gap:6px;background:#f6f1e7;border-color:#d6ccba;font-size:11px}.rules .branch-line{border-color:#927247}.rules button[aria-pressed=true]{border-color:#71518f}.edge{cursor:pointer;outline:none}.edge .hit{fill:none;stroke:transparent;stroke-width:11;pointer-events:stroke}.edge[aria-pressed=true] .wire,.edge:hover .wire,.edge:focus .wire{stroke-width:3}.node[aria-pressed=true] .shape{filter:drop-shadow(0 1px 2px #5d437453)}.read .basis{font:600 10px '+fonts+';color:#64506f;margin-left:8px}.panel-note{margin:0 6px 6px;color:#625b66;font-size:12px;line-height:1.35}.legend-title{margin:6px 18px;font:600 11px '+fonts+';color:#5d5060}.read .observation{margin-top:5px}.read .observation summary{font:600 12px '+fonts+';cursor:pointer}.scope{font-size:11px;margin:0 18px 10px;color:#615967}@container(max-width:440px){.journey{padding:10px 13px}.controls button{padding:6px}.path-read{grid-template-columns:1fr}.rules{gap:5px;padding-inline:12px}.panel-note{font-size:11px}}',
    '@media(prefers-reduced-motion:no-preference){.node .shape{transition:stroke .12s,stroke-width .12s}}'
  ].join('');
  const colors = {signal:['#e8e1f3','#806a9d'],memory:['#e0eee8','#598076'],expert:['#f3e5cd','#aa8150'],neutral:['#f1ede2','#928579']};
  function shape(g,name,attrs,tone='signal') {
    return draw(g,name,{fill:colors[tone][0],stroke:colors[tone][1],class:'shape',...attrs});
  }
  function text(g,x,y,value,cls='label',align='middle') {
    return draw(g,'text',{x,y,class:cls,'text-anchor':align},value);
  }
  function canvas(parent,w,h,title) {
    const svg=draw(parent,'svg',{viewBox:'0 0 '+w+' '+h,role:'group','aria-label':title,class:'figure'});
    draw(svg,'title',{},title);
    const defs=draw(svg,'defs',{});
    for(const [id,color] of [['signal','#675d75'],['path','#477c73'],['branch','#927247']]) {
      const marker=draw(defs,'marker',{id:'arrow-'+w+'-'+id,viewBox:'0 0 8 8',refX:6.8,refY:4,markerWidth:6,markerHeight:6,orient:'auto'});
      draw(marker,'path',{d:'M1 1L7 4L1 7',fill:'none',stroke:color,'stroke-width':1.4});
    }
    const weight=draw(defs,'marker',{id:'arrow-'+w+'-weights',viewBox:'0 0 8 8',refX:6,refY:4,markerWidth:6,markerHeight:6,orient:'auto'});
    draw(weight,'rect',{x:2,y:2,width:4,height:4,fill:'#fff',stroke:'#396e9c','stroke-width':1.4});
    const reused=draw(defs,'marker',{id:'arrow-'+w+'-reuse',viewBox:'0 0 10 8',refX:8,refY:4,markerWidth:7,markerHeight:6,orient:'auto'});
    draw(reused,'path',{d:'M1 1L4 4L1 7M5 1L8 4L5 7',fill:'none',stroke:'#8c587e','stroke-width':1.3});
    return svg;
  }
  const relations={
    signal:['State flow','The hidden vector at this position','Pass the current representation to the next operation.','Input for the next operation'],
    residual:['Residual path','The incoming state','Keep a path for earlier information alongside the update. The merge combines them as specified by this decoder.','A state containing earlier information and the update'],
    reuse:['Weight reuse','Two visits to one physical block','These visits read the same weights. Each visit receives a different place in the sequence of hidden states.','Two visits, one stored parameter set'],
    loop:['Recurrent path','The state after one core pass','Feed the updated state through the same physical core again as specified in the checkpoint configuration.','The state supplied on the next visit'],
    weights:['Stored weights','A parameter in the checkpoint','Read the learned parameter for the indicated operation. This link identifies stored data.','Parameters used by the operation'],
    branch:['Expert branch','The state entering the expert mixture','Route contributions through the indicated networks and combine their outputs. The drawing shows possible paths, not which experts fired for a particular token.','A combined expert update']
  };
  function relationRow(purpose) {
    const [label,input,change,output]=relations[purpose];
    return {id:'flow-'+purpose,label,value:'Diagram key',explanation:change,evidence:'Diagram convention · '+label,input,change,output,basis:'How to read the figure'};
  }
  function wire(svg,d,kind='signal',purpose=kind==='path'?'residual':kind) {
    const row=relationRow(purpose),g=draw(svg,'g',{class:'edge',role:'button',tabindex:'-1','data-id':row.id,'data-purpose':purpose,'data-kind':kind,'aria-label':row.label,'aria-pressed':'false'});
    draw(g,'title',{},row.label);
    const marker=purpose==='weights'||purpose==='reuse'?purpose:kind;
    draw(g,'path',{class:'wire '+kind,d,'marker-end':'url(#arrow-'+svg.viewBox.baseVal.width+'-'+marker+')'});
    draw(g,'path',{class:'hit',d});
    g.addEventListener('click',()=>svg.selectPart(row,true));
    return g;
  }
  function interactive(svg,row,select) {
    const g=draw(svg,'g',{class:'node',role:'button',tabindex:'0','data-id':row.id,'aria-label':row.label+' · '+row.value,'aria-pressed':'false'});
    draw(g,'title',{},row.label+' · '+row.value);
    g.addEventListener('click',()=>select(row,true,g));
    g.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select(row,true,g);}});
    return g;
  }
  function box(svg,row,select,x,y,w,label,subtitle,tone='signal') {
    const g=interactive(svg,row,select);
    shape(g,'rect',{x,y,width:w,height:40,rx:9},tone);
    text(g,x+w/2,y+17,label);text(g,x+w/2,y+31,subtitle,'micro');
    return g;
  }
  function landmark(parent,title,letter) {
    const panel=tag('section',{class:'panel'},parent);
    const h=tag('div',{class:'heading'},panel);
    tag('span',{class:'letter','aria-hidden':'true'},h,letter);tag('h3',{},h,title);return panel;
  }
  function overview(parent,v,R,select) {
    const panel=landmark(parent,'Decoder anatomy','a');
    tag('p',{class:'panel-note'},panel,'A decoder reads earlier tokens to score the next one. Follow one position from top to bottom.');
    const svg=canvas(panel,284,316,'Physical decoder from input embeddings to output scores');
    svg.selectPart=select;
    if(R.input){
      svg.setAttribute('viewBox','0 -53 284 369');
      const inlet=interactive(svg,R.input,select);
      shape(inlet,'rect',{x:92,y:-46,width:88,height:26,rx:13},'neutral');
      text(inlet,136,-29,'Token ID');
      wire(svg,'M136 -19V11');
    }
    const stages=v.stages.filter(s=>['embedding','backbone','final_mix','norm','head'].includes(s.id));
    const both=R.final_mix&&R.norm;
    const Y={embedding:37,backbone:129,final_mix:both?207:218,norm:both?257:218,head:both?318:279};
    const port={embedding:[17,60],backbone:[86,179],final_mix:[200,234],norm:[200,234],head:[257,303]};
    if(both){
      port.final_mix=[190,223];port.norm=[240,274];port.head=[296,342];
      svg.setAttribute('viewBox',R.input?'0 -53 284 410':'0 0 284 357');
    }
    for(let i=1;i<stages.length;i++)wire(svg,'M136 '+(port[stages[i-1].id][1]+1)+'V'+(port[stages[i].id][0]-3));
    for(const stage of stages) {
      const g=interactive(svg,stage,select),y=Y[stage.id];
      if(stage.id==='embedding'){
        shape(g,'rect',{x:76,y:21,width:120,height:31,rx:6},'memory');
        for(let i=0;i<8;i++)draw(g,'rect',{x:85+i*13,y:29,width:10,height:14,rx:2,fill:['#5c897c','#a0bfb0','#76a493','#c4d6c6'][i%4]});
        text(g,136,68,'Token embeddings');
      }else if(stage.id==='backbone'){
        for(let i=3;i>=0;i--){const a=y-30+i*12;shape(g,'path',{d:'M65 '+a+'l79 -18 66 20 -78 19z',fill:i===0?'#d4c2ed':colors.signal[0]});}
        text(g,135,159,'Decoder stack');text(g,135,174,stage.value,'micro');
      }else if(stage.id==='norm'||stage.id==='final_mix'){
        shape(g,'rect',{x:77,y:y-17,width:118,height:33,rx:17},'neutral');
        text(g,136,y+4,stage.id==='norm'?'Output norm':'Final stream mix');
      }else{
        g.setAttribute('transform','translate(0 '+(y-279)+')');
        shape(g,'rect',{x:82,y:258,width:110,height:40,rx:5},'memory');
        [9,20,13,28,15,23,11,18,24,8].forEach((height,i)=>draw(g,'rect',{x:92+i*9,y:291-height,width:5,height,rx:1,fill:'#658b7c'}));
        text(g,137,313,'Vocabulary scores');
      }
    }
    if(!stages.length)text(svg,140,130,'No physical topology inspected','micro');
    if(stages.length&&!R.embedding)svg.setAttribute('viewBox','0 66 284 250');
    const width=v.specs.find(s=>s.key==='hidden_size'||s.key==='Hidden width')?.value;
    if(width&&R.embedding){text(svg,210,46,width.toLocaleString(),'micro','start');text(svg,210,58,'channels','micro','start');}
  }
  function detail(parent,v,R,select,layerIndex) {
    const panel=landmark(parent,'Inside the stack','b');
    tag('p',{class:'panel-note'},panel,v.order?'Read the recorded block visits in order.':R.loop?'Follow the repeated section and the state it carries.':'Inspect the transformations inside a physical layer.');
    const svg=canvas(panel,382,316,'Internal components and state paths of the selected checkpoint');
    svg.selectPart=select;
    if(!R.backbone)return;
    const custom=v.family==='harkness.custom-decoder/v1', loop=R.loop, router=R.router;
    if(custom){
      const ids=v.order, max=6, shown=ids.slice(0,max);
      if(!shown.length)return;
      const spacing=Math.min(46,233/Math.max(1,shown.length-1));
      text(svg,192,21,ids.length+' MEASURED BLOCK VISITS','over');
      const last=new Map();
      text(svg,84,38,'EXECUTION ORDER','over');
      shown.forEach((id,i)=>{
        const y=55+i*spacing, row=R['block-'+id];
        if(!row)return;
        if(i)wire(svg,'M85 '+(y-spacing+32)+'V'+(y-3));
        if(last.has(id)){const prev=last.get(id);wire(svg,'M152 '+(prev+15)+'H168V'+(y+15)+'H156','path','reuse');}
        const g=interactive(svg,row,select);
        g.dataset.visit=String(i);
        const kind=v.layers[id].kind;
        shape(g,'rect',{x:18,y,width:134,height:31,rx:7},kind==='moe'?'expert':kind==='ffn'?'memory':'signal');
        text(g,85,y+20,'Block '+id+' · '+({attention:'Attention',moe:'MoE',ffn:'FFN'}[kind]));text(svg,13,y+20,String(i+1),'micro','end');last.set(id,y);
      });
      const blockDiagram=draw(svg,'g',{'data-block-anatomy':''});
      const showBlock=index=>{
        const layer=v.layers[index];if(!layer)return;
        blockDiagram.replaceChildren();
        blockDiagram.selectPart=select;
        draw(blockDiagram,'rect',{x:182,y:36,width:193,height:225,rx:13,class:'halo'});
        text(blockDiagram,277,56,'INSIDE BLOCK '+index,'over');
        const base=R['block-'+index];
        const node=(key,label,value,explanation)=>({id:'anatomy-'+index+'-'+key,label,value,explanation,evidence:'Custom decoder · Block.forward · '+layer.kind,basis:'Model implementation'});
        const norm=node('norm','Layer normalization','Stabilize the input','Rescale the token’s channels before computing the block update.');
        const add=node('add','Residual addition','Incoming state + update','Add the block update to the incoming state, keeping an uninterrupted path for the earlier information.');
        const op={attention:['Causal attention','Read earlier tokens'],ffn:['Feed-forward','Transform channels'],moe:['Expert mixture','Route, then combine']}[layer.kind];
        const midpoint=272;
        const path=(d,kind='signal')=>{const edge=wire(svg,d,kind);blockDiagram.append(edge);};
        path('M272 69V79');path('M272 123V147');path('M272 191V213');
        path('M272 69H357V226H304','path');
        box(blockDiagram,norm,select,209,82,126,'Normalize','Token channels','neutral');
        box(blockDiagram,base,select,209,150,126,op[0],op[1],layer.kind==='moe'?'expert':'signal');
        const join=interactive(blockDiagram,add,select);shape(join,'rect',{x:244,y:215,width:57,height:23,rx:10},'memory');text(join,midpoint,230,'⊕ Add','micro');
        text(blockDiagram,277,252,'Updated token state','micro');
      };
      svg.setAttribute('data-custom','');svg.dataset.layer=String(layerIndex);svg.showPhysicalBlock=showBlock;showBlock(layerIndex);
      text(svg,192,306,ids.length>max?'First '+max+' visits shown · '+ids.length+' total':'Visit order from the saved forward trace','micro');
      return;
    }
    if(loop){
      const m=/core_start=(\d+), core_end=(\d+)/.exec(loop.evidence);
      const n=v.layers.length;
      const segment=(key,label,explanation)=>({id:key,label,value:'Physical layer group',explanation,evidence:loop.evidence,basis:'Checkpoint configuration'});
      const prefix=segment('prefix','Prefix','Run the physical layers before the recurrent core once, preparing the token state for its first shared-core visit.');
      const suffix=segment('suffix','Suffix','After the final core visit, run the remaining physical layers once to prepare the token for readout.');
      const groups=m?[[prefix,'Prefix',Number(m[1])+' physical layers'],[loop,'Shared core',loop.value],[suffix,'Suffix',(n-Number(m[2]))+' physical layers']]:[[R.backbone,'Decoder stack',R.backbone.value],[loop,'Recurrent core',loop.value]];
      const ys=[38,132,227];
      for(let i=1;i<groups.length;i++)wire(svg,'M168 '+(ys[i-1]+41)+'V'+(ys[i]-5));
      wire(svg,'M244 162H287Q300 162 300 149V105Q300 96 288 96H170V125','path','loop');
      groups.forEach(([row,title,val],i)=>box(svg,row,select,91,ys[i],155,title,val,i===1?'memory':'signal'));
      text(svg,309,134,'repeat','micro','start');text(svg,192,299,'Configured schedule · shared physical weights','micro');return;
    }
    const selectedLayer=v.layers[layerIndex],mix=selectedLayer&&R[selectedLayer.kind];
    if(router){
      const area=draw(svg,'rect',{x:7,y:19,width:367,height:272,rx:15,class:'halo'});
      draw(area,'title',{},'Illustrative decoder block');
      text(svg,21,37,'PHYSICAL LAYER '+(selectedLayer?.index??0),'over','start');
      const mixer=mix||R.backbone;
      box(svg,mixer,select,85,54,170,mix?mix.label:'Decoder mixer',mix?mix.value:'Physical layer');
      const merge=R.hyper;
      const inlet=111;
      wire(svg,'M169 94V'+inlet);
      if(merge) {
        wire(svg,'M170 44V51');wire(svg,'M170 44H330V122H210','path');
        draw(svg,'circle',{cx:170,cy:44,r:2.5,fill:'#477c73'});
        const g=interactive(svg,merge,select);shape(g,'rect',{x:135,y:inlet,width:70,height:23,rx:11},'memory');text(g,170,127,'Mix','micro');
        text(svg,292,38,'residual state','micro');
      }
      const start=merge?'M170 134':'M169 112';
      if(R.shared){
        wire(svg,start+'V145H95V160','branch');wire(svg,start+'V145H246V160','branch');
        box(svg,router,select,23,164,144,'Routed experts',router.value,'expert');
        box(svg,R.shared,select,180,164,139,'Shared expert','Gated branch','expert');
        wire(svg,'M95 205V222H161V230','branch');wire(svg,'M248 205V222H181V230','branch');
      }else{
        wire(svg,start+'V158','branch');box(svg,router,select,92,164,157,'Routed experts',router.value,'expert');wire(svg,'M170 205V229','branch');
      }
      const target=merge||router;
      box(svg,target,select,103,233,135,merge?'Stream update':'Expert mixture',merge?merge.value:'Weighted outputs',merge?'memory':'expert');
      if(merge)wire(svg,'M207 122H345V252H241','path');
      const tensor=selectedLayer?.example;
      if(tensor){
        const parameter={id:'tensor-'+selectedLayer.index,label:'Stored layer tensor',value:tensor.dtype,
          explanation:'This checkpoint stores '+tensor.dtype+' values with dimensions ['+tensor.shape.join(' × ')+']. Quantized shapes describe the packed representation.',
          evidence:'Layer '+selectedLayer.index+' · '+tensor.name};
        const g=interactive(svg,parameter,select);
        const trackedMix=merge&&tensor.name.startsWith('attn_hyper_connection.');
        for(let i=2;i>=0;i--)shape(g,'path',{d:'M23 '+(108+i*4)+'l17 -7 18 7 -17 7z'},'memory');
        text(g,41,138,'weights','micro');
        if(trackedMix)wire(svg,'M58 115H87V122H131','path','weights');
      }
      return;
    }
    if(R.qwen2_residual&&R.qwen2_attn&&R.qwen2_ffn){
      const merge=R.qwen2_residual;
      draw(svg,'rect',{x:18,y:23,width:347,height:264,rx:14,class:'halo'});
      text(svg,33,43,'DECODER BLOCK','over','start');
      for(const [y,row,title] of [[61,R.qwen2_attn,'Causal attention'],[175,R.qwen2_ffn,'Gated feed-forward']]){
        wire(svg,'M184 '+(y-12)+'V'+(y-3));
        wire(svg,'M184 '+(y-12)+'H300V'+(y+70)+'H215','path');
        wire(svg,'M184 '+(y+40)+'V'+(y+55));
        box(svg,row,select,99,y,170,title,'Pre-normalized input');
        const g=interactive(svg,merge,select);shape(g,'rect',{x:154,y:y+57,width:58,height:25,rx:12},'memory');text(g,183,y+74,'⊕ Add','micro');
      }
      wire(svg,'M184 144V160');text(svg,199,302,'Two residual additions per decoder block','micro');
      if(R.schedule)text(svg,186,315,R.schedule.value+' in the saved loop experiment','micro');return;
    }
    const rows=v.details.filter(s=>s.id!=='schedule').slice(0,4);
    if(!rows.length){box(svg,R.backbone,select,78,87,224,'Physical decoder',R.backbone.value);text(svg,190,166,'Select a layer for stored tensor evidence.','micro');}
    rows.forEach((row,i)=>box(svg,row,select,92,39+i*62,195,row.label,row.value,i%2?'memory':'signal'));
    if(R.schedule)box(svg,R.schedule,select,85,253,212,'Measured layer path',R.schedule.value,'memory');
  }
  class ArchitectureFigure extends HTMLElement {
    constructor(){super();this.attachShadow({mode:'open'});this.layerIndex=0;}
    set model(v){this.view=v;if(!v)return;this.layerIndex=0;this.stepIndex=0;this.choice=v.walkthrough?.steps?.[0]||'backbone';this.render();}
    standaloneHTML(){
      const safe=JSON.stringify(this.view).replace(/</g,'\\u003c');
      return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src &apos;none&apos;; script-src &apos;unsafe-inline&apos;; style-src &apos;unsafe-inline&apos;; base-uri &apos;none&apos;"><title>Checkpoint architecture</title><style>body{margin:clamp(8px,3vw,40px) auto;padding:0 10px;max-width:1080px;background:#ede9de}</style><harkness-architecture></harkness-architecture><script type="application/json" id="model">'+safe+'<'+ '/script><script>('+registerArchitectureFigure.toString()+')();document.querySelector("harkness-architecture").model=JSON.parse(document.getElementById("model").textContent);<'+ '/script></html>';
    }
    render(){
      const v=this.view, root=this.shadowRoot;
      root.replaceChildren();tag('style',{},root,style);
      const paper=tag('article',{class:'paper'},root);
      const header=tag('header',{},paper),heading=tag('div',{},header);
      tag('p',{class:'family'},heading,v.family);tag('h2',{},heading,v.name);
      const mark=draw(header,'svg',{viewBox:'0 0 36 35',class:'mark','aria-hidden':'true'});
      for(let i=0;i<3;i++)draw(mark,'path',{d:'M3 '+(11+i*6)+'L18 '+(4+i*6)+'L33 '+(11+i*6)+'L18 '+(18+i*6)+'Z',fill:'none',stroke:'currentColor','stroke-width':1.5});
      const guide=v.walkthrough||{steps:[],components:{}};
      const R=Object.fromEntries([...v.stages,...v.details].map(row=>[row.id,row]));
      if(guide.components.input)R.input={id:'input',label:'Token ID',value:'One sequence position',explanation:guide.components.input.change,evidence:'Conceptual input for this architecture'};
      let followStep=()=>{};
      if(guide.steps.length){
        const journey=tag('section',{class:'journey','aria-label':'Token walkthrough'},paper);
        const counter=tag('p',{class:'eyebrow'},journey);
        const heading=tag('h3',{},journey),controls=tag('div',{class:'controls'},journey);
        const prev=tag('button',{type:'button','aria-label':'Previous token step'},controls,'← Back');
        const next=tag('button',{type:'button','aria-label':'Next token step'},controls,'Next →');
        const sentence=tag('p',{class:'selection','aria-live':'polite'},journey);
        const stepAt=i=>{
          this.stepIndex=i;const id=guide.steps[i],item=R[id];
          counter.textContent='Follow one token · '+(i+1)+' / '+guide.steps.length;
          heading.textContent=item.label;
          if(id.startsWith('block-')){
            const visit=i-guide.steps.indexOf('backbone');
            heading.textContent+=' · visit '+visit+' of '+v.order.length;
          }
          sentence.textContent=guide.components[id].change;
          prev.disabled=i===0;next.disabled=i===guide.steps.length-1;
        };
        followStep=id=>{const i=guide.steps.indexOf(id);if(i>=0)stepAt(id===guide.steps[this.stepIndex]?this.stepIndex:i);};
        const move=delta=>{stepAt(this.stepIndex+delta);choose(R[guide.steps[this.stepIndex]]);};
        prev.onclick=()=>move(-1);next.onclick=()=>move(1);stepAt(this.stepIndex);
      }
      const atlas=tag('div',{class:'atlas'},paper);
      let read;
      const choose=(row,follow=false,origin)=>{
        this.choice=row.id;
        if(origin?.hasAttribute('data-visit')){
          const visit=Number(origin.dataset.visit),ordinal=guide.steps.indexOf('backbone')+1+visit;
          if(guide.steps[ordinal]===row.id)this.stepIndex=ordinal;
        }
        followStep(row.id);
        if(row.id.startsWith('block-')){
          const index=Number(row.id.slice(6)),diagram=atlas.querySelector('svg[data-custom]');
          if(diagram&&diagram.dataset.layer!==String(index)){
            diagram.dataset.layer=String(index);diagram.showPhysicalBlock(index);this.layerIndex=index;
            const picker=root.querySelector('[aria-label="Illustrated physical layer"]');if(picker)picker.value=String(index);
          }
        }
        for(const n of root.querySelectorAll('[data-id]'))n.setAttribute('aria-pressed',String(n.dataset.id===row.id&&(!n.hasAttribute('data-visit')||Number(n.dataset.visit)===this.stepIndex-guide.steps.indexOf('backbone')-1)));
        if(!read)return;
        read.replaceChildren();const info=guide.components[row.id]||row;
        const eyebrow=tag('p',{class:'eyebrow'},read,'Component detail');
        if(info.basis)tag('span',{class:'basis'},eyebrow,info.basis);
        tag('h3',{},read,row.label);tag('p',{},read,row.explanation);
        if(info.input){
          const facts=tag('div',{class:'path-read'},read);
          for(const [key,value] of [['Receives',info.input],['Produces',info.output]]){
            const field=tag('p',{},facts);tag('b',{},field,key);field.append(value);
          }
        }
        if(row.id==='router'){
          const router=draw(read,'svg',{viewBox:'0 0 345 54',role:'img','aria-label':'Router scores flow to selected experts and a weighted output',style:'display:block;width:min(100%,400px);height:auto;margin-top:8px'});
          for(const d of ['M62 27H99','M139 27L168 11H194','M139 27L168 43H194','M232 11H243L269 27','M232 43H243L269 27'])draw(router,'path',{d,fill:'none',stroke:'#927247','stroke-width':1.4});
          for(const [x,y,w,label] of [[6,17,56,'Scores'],[99,17,43,'Top-k'],[193,1,39,'Eᵢ'],[193,33,39,'Eⱼ'],[269,17,70,'Weighted Σ']]){
            shape(router,'rect',{x,y,width:w,height:20,rx:4},'expert');
            draw(router,'text',{x:x+w/2,y:y+14,'text-anchor':'middle',fill:'#503e30','font-size':11,'font-family':fonts},label);
          }
        }
        tag('code',{},read,row.evidence);
        const detailMenu=root.querySelector('select[data-components]');
        if(detailMenu){
          if(!Object.hasOwn(R,row.id)){
            R[row.id]=row;tag('option',{value:row.id},detailMenu,row.label);
          }
          detailMenu.value=row.id;
        }
        if(follow&&this.clientWidth<611)read.scrollIntoView({block:'nearest'});
      };
      overview(atlas,v,R,choose);detail(atlas,v,R,choose,this.layerIndex);
      if(v.stages.length){
        const wrap=tag('label',{class:'layers'},paper,'Explore component ');
        const menu=tag('select',{'aria-label':'Illustrated component','data-components':''},wrap);
        for(const row of Object.values(R))tag('option',{value:row.id},menu,row.label);
        menu.addEventListener('change',()=>choose(R[menu.value],true));
      }
      if(v.layers?.length){
        const wraps=tag('label',{class:'layers'},paper,'Inspect physical layer ');
        const select=tag('select',{'aria-label':'Illustrated physical layer'},wraps);
        v.layers.forEach((l,i)=>tag('option',{value:i},select,l.index+' · '+String(l.kind).replaceAll('_',' ')));
        select.value=String(this.layerIndex);
        select.addEventListener('change',()=>{this.layerIndex=Number(select.value);this.choice='layer';this.render();this.shadowRoot.querySelector('[aria-label="Illustrated physical layer"]')?.focus();});
      }
      const edges=[...atlas.querySelectorAll('.edge')];
      if(edges.length){
        tag('p',{class:'legend-title'},paper,'Trace an arrow');
        const legend=tag('div',{class:'rules'},paper);
        for(const purpose of new Set(edges.map(edge=>edge.dataset.purpose))){
          const row=relationRow(purpose),kind=edges.find(e=>e.dataset.purpose===purpose).dataset.kind;
          const item=tag('button',{type:'button','data-id':row.id,'aria-pressed':'false'},legend);
          tag('i',{class:'line '+(purpose==='weights'?'weight-line':purpose==='reuse'?'reuse-line':kind==='path'?'alt':kind==='branch'?'branch-line':'')},item);
          item.append(row.label);item.onclick=()=>choose(row,true);
        }
      }
      tag('p',{class:'scope'},paper,v.scope+(R.head?' Diagram colors and score bars are illustrative.':''));
      read=tag('aside',{class:'read','aria-live':'polite'},paper);
      const l=v.layers?.[this.layerIndex];
      if(this.choice==='layer'&&l){choose({id:'layer',label:'Layer '+l.index+' · '+l.kind,explanation:[l.feed_forward,l.visits==null?'':l.visits+' measured visits',l.tensor_count==null?'':l.tensor_count+' stored tensor headers'].filter(Boolean).join(' · '),evidence:l.example?l.example.name+' · '+l.example.dtype+' ['+l.example.shape.join(' × ')+']':v.scope});}
      else if(R[this.choice]||R.backbone)choose(R[this.choice]||R.backbone);
      else{read.textContent=v.scope;}
      if(v.comparison){
        const compare=tag('details',{class:'read'},paper);
        const changes=v.comparison.changes??[];
        tag('summary',{},compare,'Compare with '+v.comparison.base+' · '+changes.length+' changed fields');
        for(const c of changes){
          tag('p',{},compare,c.field);
          tag('code',{},compare,JSON.stringify(c.base)+' → '+JSON.stringify(c.variant));
        }
      }
      paper.onkeydown=e=>{
        if(!['ArrowDown','ArrowUp','ArrowLeft','ArrowRight'].includes(e.key)||!e.target?.matches('.node'))return;
        e.preventDefault();const nodes=[...root.querySelectorAll('.node')],index=nodes.indexOf(e.target),step=['ArrowDown','ArrowRight'].includes(e.key)?1:-1;
        const next=nodes[(index+step+nodes.length)%nodes.length];next.focus();next.dispatchEvent(new Event('click'));
      };
    }
  }
  customElements.define('harkness-architecture',ArchitectureFigure);
})();
