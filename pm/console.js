"use strict";
const $=id=>document.getElementById(id);
let csrf="", user="", current=location.hash==="#readiness"?"Readiness":"My reviews";
function add(parent,tag,text){
  const node=document.createElement(tag);
  node.textContent=text;parent.append(node);return node;
}
async function run(fn){
  $("alert").textContent="";
  try{await fn()}catch(e){$("alert").textContent=e.message}
}
function button(parent,title,fn){
  const b=add(parent,"button",title);b.onclick=()=>run(fn);return b;
}
async function api(path,body){
  const r=await fetch("/api/v1/"+path,{method:body?"POST":"GET",
    headers:{"Content-Type":"application/json","X-Review-Token":csrf},body:JSON.stringify(body)});
  const value=await r.json();
  if(!r.ok){if(r.status===403 && csrf)location.reload();throw Error(value.error)}
  return value;
}
const json=(node,obj)=>add(node,"pre",JSON.stringify(obj,null,2));
async function inspect(key,rev,review){
  const row=await api("artifacts/"+key+"/revisions/"+rev);
  if(review && (review.sha256!==row.row.sha256 || review.revision!==row.row.revision))throw Error("Revision mismatch");
  const detail=$("detail"); detail.replaceChildren();
  add(detail,"small",key+" · REVISION "+rev+" · "+row.row.status.toUpperCase());
  add(detail,"h2",row.row.title);
  add(detail,"p",row.row.owner+" · SHA-256 "+row.row.sha256);
  const tabs=add(detail,"div",""),content=add(detail,"pre",row.document);
  for(const [label,text] of [["Document",row.document],["Diff",row.diff||"First revision"],["Inputs",JSON.stringify(row.row.dependencies,null,2)],["Specification",JSON.stringify(row.row.metadata||{},null,2)]]){
    button(tabs,label,()=>content.textContent=text);
  }
  if(!review)return;
  add(detail,"h3","Review "+review.id);
  if(review.restricted){
    add(detail,"p","Reviewer details restricted");
    return;
  }
  add(detail,"p","Required: "+review.reviewers.join(", ")+" · Approved: "+(review.approvals.join(", ")||"none")+" · Due: "+(review.due||"unscheduled"));
  const open=review.reviewers.includes(user)&&["submitted","under-review","deferred"].includes(review.status);
  async function act(action,data){
    const kind=["comment","resolve"].includes(action)?"comments":"decisions";
    const updated=await api("reviews/"+review.id+"/"+kind,{action,data,sha256:review.sha256,version:review.events.length});
    await refresh();await inspect(key,rev,updated);
  }
  for(const [id,c] of Object.entries(review.comments)){
    add(detail,"p",id+" · "+c.actor+" · "+(c.resolved?"resolved":c.blocking?"blocking":"advisory")+(c.start?" · lines "+c.start+"–"+c.end:"")+" · "+c.text);
    if(open&&!c.resolved&&c.actor===user)button(detail,"Resolve "+id,()=>act("resolve",{comment:id}));
  }
  if(open){
    const note=add(detail,"textarea","");note.placeholder="Comment or decision rationale";
    button(detail,"Comment",()=>act("comment",{text:note.value}));
    button(detail,"Block",()=>act("comment",{text:note.value,blocking:true}));
    for(const [label,action] of [["Request changes","request-changes"],["Defer","defer"],["Reject","reject"]]){
      button(detail,label,()=>act(action,{reason:note.value}));
    }
    if(!review.approvals.includes(user)){
      button(detail,"Approve revision "+rev,()=>{if(confirm("Approve "+key+" revision "+rev+"?"))return act("approve",{revision:rev})}).className="active";
    }
  }
  add(detail,"h3","History");json(detail,review.events);
}
function renderReadiness(list,detail,view){
  const {snapshot,stages,blockers,impact,coverage}=view;
  const completed=stages.filter(s=>s.status==="complete").length;
  add(list,"strong",completed+" / "+stages.length+" complete");
  for(const stage of stages){
    const row=add(list,"p",stage.id+" · "+stage.status);
    row.className="stage "+stage.status;
  }
  add(detail,"small",view.workflow+" · "+snapshot.generated_at);
  add(detail,"h2","Lifecycle readiness");
  add(detail,"p",snapshot.project_id+" · "+snapshot.head);
  const stats=add(detail,"div","");
  stats.className="readiness-stats";
  for(const [key,value] of [
    ["Checks passed",(coverage.passed??"?")+" / "+(coverage.required??"?")],
    ["Pending approvals",view.approvals.length],["Open comments",view.comments.length],
    ["Integration accepted",view.integration.accepted??"unknown"],["Production",view.production.status]
  ]){
    const metric=add(stats,"div","");add(metric,"small",key);add(metric,"strong",String(value));
  }
  function showRef(parent,ref){
    if(!ref.revision){add(parent,"span",ref.kind+" · "+ref.id);return}
    button(parent,ref.id+" v"+ref.revision+(ref.review_id?" · "+ref.review_id:""),async()=>{
      const review=ref.review_id?await api("reviews/"+encodeURIComponent(ref.review_id)):null;
      if(review && review.artifact!==ref.id)throw Error("Artifact changed. Refresh readiness.");
      await inspect(ref.id,ref.revision,review);
    });
  }
  add(detail,"h3",blockers.length?"Next actions":"No pending actions");
  for(const b of blockers){
    const card=add(detail,"section","");card.className="next-action";
    add(card,"strong",b.stage+" · "+b.action);
    add(card,"p",b.gate+" · "+b.actual+" → "+b.expected);
    add(card,"small",b.role+" · "+(Object.hasOwn(b,"assignee")?(b.assignee??"unassigned"):"restricted"));
    for(const ref of b.refs)showRef(card,ref);
  }
  if(impact.length)add(detail,"h3","Change impact");
  for(const item of impact){
    const row=add(detail,"p",item.status+" · ");
    if(item.previous){showRef(row,item.previous);add(row,"span"," → ")}
    item.path.forEach((ref,i)=>{if(i)add(row,"span"," → ");showRef(row,ref)});
  }
  for(const comment of view.comments){
    const row=add(detail,"p",comment.id+(comment.blocking?" · blocking":" · advisory"));
    showRef(row,comment.ref);
  }
  for(const defect of view.defects){
    const row=add(detail,"p",defect.status);
    for(const ref of defect.refs)showRef(row,ref);
  }
  const more=add(detail,"details","");
  add(more,"summary","Full assessment · "+view.schema);json(more,view);
}

async function refresh(){
  const list=$("list"), detail=$("detail");
  list.replaceChildren();detail.replaceChildren();$("section").textContent=current;
  for(const b of $("nav").children)b.className=b.textContent===current?"active":"";
  if(current==="My reviews"||current==="All reviews"){
    const rows=await api("reviews");
    for(const r of rows.reverse()){
      if(current==="My reviews"&&(r.restricted||!r.reviewers.includes(user)||!["submitted","under-review","deferred"].includes(r.status)))continue;
      button(list,r.artifact+" · v"+r.revision+" · "+r.status,async()=>inspect(r.artifact,r.revision,await api("reviews/"+r.id)));
    }
    add(detail,"h2",list.children.length+" reviews");
    add(detail,"p","Select a review to inspect its document and history.");
  }else if(current==="Readiness"){
    const view=await api("lifecycle/readiness");
    if(current==="Readiness")renderReadiness(list,detail,view);
  }else if(current==="Lifecycle"){
    const flow=await api("lifecycle");
    if(!flow){add(detail,"h2","No active lifecycle");return}
    const stages=Object.entries(flow.gates);
    const done=stages.filter(([k,v])=>v.status==="complete").length;
    add(detail,"h2",flow.profile.name+" · "+done+" / "+stages.length);
    for(const [stage,gate] of stages){
      add(list,"p",stage+" · "+gate.status);
      if(gate.reason)add(detail,"p",stage+" · "+gate.reason);
    }
    add(detail,"h3","Exceptions");json(detail,flow.exceptions);
  }else if(current==="Verification"){
    const report=await api("verification");
    add(detail,"h2","Check coverage");json(detail,report.coverage);
    add(detail,"h3","Gaps");json(detail,report.gaps);
    for(const [id,state] of Object.entries(report.cases)){
      button(list,id+" · "+state,()=>{detail.replaceChildren();add(detail,"h2",id);json(detail,report.history[id]||[])});
    }
  }else if(current==="Trace"){
    const {edges,gaps,holds}=await api("trace");
    function show(key){
      detail.replaceChildren();add(detail,"h2",key);
      for(const e of edges){
        if(e.source!==key && e.target!==key)continue;
        const next=e.source===key?e.target:e.source;
        button(detail,e.source+" → "+e.target+" · "+e.relation,()=>show(next));
      }
    }
    for(const key of new Set(edges.flatMap(e=>[e.source,e.target])))button(list,key,()=>show(key));
    add(detail,"h2","Trace gaps and holds");json(detail,{gaps,holds});
  }else if(current==="Design"){
    json(detail,await api("design"));
    for(const row of await api("artifacts")){
      if(["hld","lld","interface"].includes(row.type))
        button(list,row.id+" · "+row.status,()=>inspect(row.id,row.revision));
    }
  }else if(current==="Architecture"){
    json(detail,await api("architecture"));
    for(const row of await api("artifacts")){
      if(!["architecture","adr"].includes(row.type))continue;
      button(list,row.id+" · "+row.status,async()=>{
        await inspect(row.id,row.revision);
        const model=row.metadata||{};
        if(model.components){
          add(detail,"h3","Component dependencies");
          for(const c of model.components){
            const uses=(model.edges||[]).filter(e=>e.from===c.id).map(e=>e.to);
            add(detail,"p",c.id+(uses.length?" → "+uses.join(", "):"")+" · "+c.responsibility);
          }
        }
      });
    }
  }else if(current==="Requirements"){
    const view=await api("requirements");
    for(const r of view.list)button(list,r.id+" · "+r.priority,()=>inspect(r.id,r.revision));
    add(detail,"h2","Requirement coverage");json(detail,view.coverage);
    add(detail,"h3","Parent requirements");json(detail,view.tree);
  }else if(current==="Artifacts"){
    for(const r of await api("artifacts"))button(list,r.id+" · "+r.type,async()=>{
      const history=await api("artifacts/"+r.id);detail.replaceChildren();
      for(const h of history)button(detail,"Revision "+h.revision+" · "+h.status,()=>inspect(h.id,h.revision));
    });
  }else if(current==="Audit"){json(detail,await api("audit"))}
  else{
    const p=await api("project");
    if(current==="Overview"){add(detail,"h2",p.name);json(detail,{project_id:p.project_id,onboarding:p.onboarding,base:p.base,integration:p.integration,releases:p.releases})}
    else{for(const [key,t] of Object.entries(p.tasks))button(list,key+" · "+t.state,()=>{detail.replaceChildren();json(detail,t)})}
  }
}
$("login").onsubmit=e=>{
  e.preventDefault();
  run(async()=>{
    const key=$("key").value;$("key").value="";
    const auth=await api("session",{key});csrf=auth.csrf;user=auth.user;
    $("who").textContent=(await api("project")).name+" / "+user;
    $("login").hidden=true;$("main").hidden=$("logout").hidden=false;
    for(const title of ["Overview","Readiness","Lifecycle","My reviews","All reviews","Requirements","Architecture","Design","Verification","Trace","Artifacts","Tasks","Audit"]){
      button($("nav"),title,()=>{current=title;return refresh()});
    }
    button($("nav"),"Refresh",refresh);await refresh();
  });
};
$("logout").onclick=()=>run(async()=>{await api("logout",{});location.reload()});
