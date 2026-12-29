// Offline controls. State changes require an explicit, authenticated CLI operation.
const jump=(name,label)=>'<button data-view="'+name+'">'+esc(label)+'</button>';
const previousOverview=views.Overview;
const refreshHint='<p class="hint">Run the dashboard command and reload this page to refresh worker metrics and release checks.</p>';
function overview(){
 const ops=p.operations, gate=ops?.release_check;
 const panel=ops?'<section class="pulse"><div><em>'+ (ops.healthy?'Healthy':'Attention required')+'</em> '+esc(ops.active_leases)+' active leases · '+esc(ops.devices_reserved)+' devices reserved'+
 (ops.faults.length?'<p class="warning">'+list(ops.faults)+'</p>':'')+'</div><div><b>'+(gate.ready?'Local release checks passed':'Release pending')+'</b><p>'+esc(gate.reason)+'</p></div></section>':(p.trace?refreshHint:'');
 return panel+'<div class="tools">'+jump('Dependencies','Explore dependencies')+
 (p.trace?jump('Performance','Compare runtimes')+jump('Recovery','Recovery · '+Object.keys(p.recovery||{}).length):'')+
 jump('Kanban','Open Kanban')+'</div><h2>Milestones</h2>'+previousOverview();
}
views.Overview=overview;
views.Dependencies=()=>'<h2>Task dependencies</h2><div class="tools"><label>Focus task<select id="focus"><option value="">All tasks</option>'+
 tasks.map(t=>'<option value="'+esc(t.id)+'">'+esc(t.id)+' · '+esc(t.title)+'</option>').join('')+
 '</select></label><label><input id="critical" type="checkbox"> Milestone critical paths</label><button id="fit" aria-pressed="false">Fit to width</button><small>Prerequisites flow left to right. Select a task to trace its dependencies and dependents.</small></div>'+
 '<div class="map" tabindex="0"><div id="canvas"></div></div><div id="inspector" aria-live="polite"></div>';
function graph(){
 const depth=new Map(), children=new Map(tasks.map(t=>[t.id,[]]));
 const pending=new Map(tasks.map(t=>[t.id,t.deps.length]));
 const queue=tasks.filter(t=>!t.deps.length).map(t=>t.id);
 tasks.forEach(t=>t.deps.forEach(id=>children.get(id).push(t.id)));
 for(const id of queue){
   let rank=0;
   for(const dep of p.tasks[id].deps) rank=Math.max(rank,1+depth.get(dep));
   depth.set(id,rank);
   for(const next of children.get(id)){
     pending.set(next,pending.get(next)-1);
     if(!pending.get(next)) queue.push(next);
   }
 }
 const critical=new Set(Object.values(p.milestones).flatMap(m=>m.path));
 function draw(){
   const id=$('focus').value, visible=new Set();
   if(id){
     for(const neighbors of [key=>p.tasks[key].deps,key=>children.get(key)]){
       const branch=new Set([id]);
       for(const key of branch){
         visible.add(key);
         neighbors(key).forEach(v=>branch.add(v));
       }
     }
   }
   const columns=new Map(), coords=new Map();
   for(const task of tasks){
     if(id&&!visible.has(task.id)) continue;
     if(!id&&$('critical').checked&&!critical.has(task.id)) continue;
     const col=depth.get(task.id);
     if(!columns.has(col)) columns.set(col,[]);
     columns.get(col).push(task);
   }
   const groups=[...columns.keys()].sort((a,b)=>a-b).map(k=>columns.get(k));
   const height=Math.max(1,...groups.map(g=>g.length))*114+12;
   const width=Math.max(260,groups.length*266-32);
   const extra=groups.length>2?40:0;
   groups.forEach((group,i)=>group.forEach((t,j)=>coords.set(t.id,{x:16+i*266,y:extra+16+j*114+(height-12-group.length*114)/2})));
   let lines='',nodes='',lane=0;
   for(const [key,b] of coords){
     const t=p.tasks[key];
     for(const dep of t.deps){
       const a=coords.get(dep);
       if(!a) continue;
       const x=a.x+202, y=a.y+46, end=b.y+46, mid=(x+b.x)/2;
       let curve='M'+x+' '+y+' C'+mid+' '+y+' '+mid+' '+end+' '+(b.x-5)+' '+end;
       if(b.x-a.x>266){
         const top=10+8*(lane++%5), left=x+16+top/3, right=b.x-16-top/3;
         curve=['M',x,y,'H',left-8,'q',8,0,8,-8,'V',top+8,'q',0,-8,8,-8,'H',right-8,
                'q',8,0,8,8,'V',end-8,'q',0,8,8,8,'H',b.x-5].join(' ');
       }
       lines+='<path d="'+curve+'" marker-end="url(#tip)"/>';
     }
     nodes+='<button class="node '+esc(t.status)+'" data-task="'+esc(key)+'" style="left:'+b.x+'px;top:'+b.y+'px" aria-pressed="'+(id===key)+'" title="'+esc(t.title)+'"><b>'+esc(key)+'</b> · '+esc(t.status)+'<span>'+esc(t.title)+'</span></button>';
   }
   const canvas=$('canvas');
   canvas.style.width=width+'px';canvas.style.height=(height+extra)+'px';
   canvas.style.zoom=$('fit').getAttribute('aria-pressed')==='true'?Math.min(1,(canvas.parentElement.clientWidth-2)/width):1;
   canvas.innerHTML=nodes?'<svg aria-hidden="true" width="'+width+'" height="'+(height+extra)+'"><defs><marker id="tip" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path fill="#527c90" d="M0 0L6 3L0 6Z"/></marker></defs><g fill="none" stroke="#527c90" stroke-width="1.6">'+lines+'</g></svg>'+nodes:'<p>No tasks in this view</p>';
   $('inspector').innerHTML=id?'<section><b>'+esc(id)+'</b> · '+esc(p.tasks[id].title)+'<p>Requires '+list(p.tasks[id].deps)+'</p><p>Direct dependents '+list(children.get(id))+'</p>'+card(p.tasks[id])+'</section>':'<p>'+coords.size+' tasks shown</p>';
   canvas.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest',inline:'center'});
 }
 $('fit').onclick=()=>{
   $('fit').setAttribute('aria-pressed',String($('fit').getAttribute('aria-pressed')!=='true'));
   draw();
 };
 $('focus').onchange=()=>{$('critical').checked=false;draw()};
 $('critical').onchange=()=>{$('focus').value='';draw()};
 $('canvas').onclick=e=>{
   const button=e.target.closest('[data-task]');
   if(button){$('focus').value=button.dataset.task;$('focus').onchange();$('canvas').querySelector('[aria-pressed=true]')?.focus({preventScroll:true})}
 };
 draw();
}

const units={acceptance_rate:'Acceptance rate',median_execution_seconds:'Median execution',median_dispatch_to_acceptance_seconds:'Median time to acceptance',total_tokens:'Total tokens'};
function formatMetric(key,value){
 if(value==null)return 'Unavailable';
 if(key==='acceptance_rate')return (100*value).toFixed(1)+'%';
 if(key.endsWith('seconds'))return value.toFixed(2)+' s';
 return value.toLocaleString();
}
function charts(){
 const key=$('metric').value, rows=Object.entries(p.performance.runtimes);
 rows.sort((a,b)=>key==='acceptance_rate'?(b[1][key]??-1)-(a[1][key]??-1):(a[1][key]??Infinity)-(b[1][key]??Infinity));
 const max=key==='acceptance_rate'?1:Math.max(0.01,...rows.map(([,v])=>v[key]??0));
 $('chart').innerHTML=rows.map(([name,v])=>'<div class="bar"><b>'+esc(name)+'</b><div><i style="width:'+100*(v[key]??0)/max+'%"></i></div><span>'+esc(formatMetric(key,v[key]))+'</span></div>').join('');
 $('byRuntime').innerHTML=rows.map(([name,v])=>'<section><em>'+esc(name)+'</em><h3>'+v.attempts+' attempts · '+v.submitted+' submitted</h3><p>'+pairs(v.outcomes)+'</p><p>'+v.resolved+' resolved · '+v.timed_attempts+' timed · '+v.attempts_with_tokens+' with token usage</p></section>').join('');
}
if(p.trace){
 views.Performance=()=>{
   if(!p.performance)return refreshHint;
   const all=p.performance.overall;
   if(!all.attempts)return '<section>No dispatches recorded in this cycle.</section>';
   return '<h2>Runtime comparison</h2><p>Current cycle · '+all.attempts+' attempts · '+all.resolved+' resolved</p><section><label>Compare by<select id="metric">'+Object.entries(units).map(([key,label])=>'<option value="'+key+'">'+label+'</option>').join('')+'</select></label><div id="chart" aria-live="polite"></div></section><div id="byRuntime" class="grid"></div><p class="hint">Acceptance uses resolved attempts only. Token totals require complete coverage. Workloads may differ between runtimes.</p>';
 };
 views.Recovery=()=>'<h2>Worker recovery</h2><p>Confirm worker status outside the dashboard. Review the worktree and any remote side effects before preparing a request.</p><div id="cases"></div>';
}
function recovery(){
 const items=tasks.filter(t=>t.lease&&(['Running','Paused'].includes(t.state)||t.pending_handoff));
 $('cases').innerHTML=items.map(t=>{
   const request=p.recovery?.[t.id], saved=t.checkpoint?.snapshot, observed=p.latest?.[t.id];
   const stop=request?.action==='recover';
   return '<section><em>'+list([t.id,t.status])+'</em><h3>'+esc(t.title)+'</h3><p>'+list([t.worker,observed?.runtime,observed?.outcome,'Attempt '+t.attempt+' / '+t.budget.attempts])+'</p><p>Lease '+esc(t.lease.id)+' · expires '+esc(t.lease.expires)+'</p><code>'+esc(t.lease.path)+'</code>'+
   (saved?'<p>Saved '+esc(saved.at)+' · '+list(saved.paths)+'</p><code>'+esc(saved.sha256)+'</code>':'<p>No saved snapshot</p>')+
   (request?'<form data-request="'+esc(t.id)+'"><label>'+(stop?'Recovery reason':'Handoff note for the next worker')+'<textarea required maxlength="2000"></textarea></label><label><input type="checkbox" required> '+(stop?'I confirmed the worker stopped and inspected side effects.':'I reviewed this saved patch and its input revision.')+'</label><p><button>Prepare '+(stop?'recovery':'handoff')+' request</button></p><div class="preview"></div></form>':
    '<p>'+(t.pending_handoff?'Owner handoff queued.':'No snapshot handoff available. Inspect the task with runtime diagnose.')+'</p>')+'</section>';
 }).join('')||'<section>No active leases, paused workers or queued handoffs.</section>';
 for(const form of $('cases').querySelectorAll('form')){
   const preview=form.querySelector('.preview');
   form.oninput=()=>preview.replaceChildren();
   form.onsubmit=e=>{
     e.preventDefault();
     const note=form.querySelector('textarea').value.trim();
     if(!note){preview.textContent='Enter a nonempty note.';return}
     const data={...p.recovery[form.dataset.request],confirmed:true,note};
     const text=JSON.stringify(data,null,2),pre=document.createElement('pre'),link=document.createElement('a');
     pre.textContent=text;
     link.href='data:application/json;charset=utf-8,'+encodeURIComponent(text);
     link.download='request-'+data.lease+'.json';
     link.textContent='Download reviewed request';
     const tip=document.createElement('p');
     tip.textContent='No changes made. Check the downloaded JSON, then use the owner CLI with apply-recovery and the file path. Refresh the dashboard after applying.';
     preview.replaceChildren(pre,link,tip);
   };
 }
}
