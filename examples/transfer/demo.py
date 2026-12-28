"""Optional asynchronous transfer pilot data for init --demo."""


def populate(p,task):
    p["capacity"]["devices"]=1
    p["milestones"]["M1"]=dict(goal="Asynchronous transfer",criteria="T01–T11 accepted with device and performance evidence",due="2027-01-31",committed=True)
    p["decisions"]={
        "D-07":dict(question="Approve joint completion fallback?",owner="Runtime lead",due="Before T08",resolution=""),
        "D-08":dict(question="Approve p99 measurement contract?",owner="Performance lead",due="Before T11",resolution="")}
    for n,(title,deps,component,checks,hours) in enumerate([
        ("Define publication and visibility",[],"architecture",["contract"],3),
        ("Reject invalid traces",[1],"simulator",["negative"],4),
        ("Protect source leases",[1],"runtime",["leases"],6),
        ("Deduplicate notifications",[1],"runtime",["epochs"],3),
        ("Simulate reordered events",[2],"simulator",["interleavings"],5),
        ("Push completion",[3,4,5],"runtime",["push"],6),
        ("Pull release",[3,4,5],"runtime",["pull"],6),
        ("Gate early reuse",[6,7],"runtime",["fallback","early"],4),
        ("Randomize interleavings",[8],"simulator",["seeds"],6),
        ("Qualify device ordering",[9],"hardware",["hardware"],8),
        ("Compare bandwidth and p99",[10],"performance",["benchmark"],4)],1):
        i=f"T{n:02}"
        t=task(title,"M1",component+" lead","P0" if n==8 else "P1",
               deps=[f"T{j:02}" for j in deps],component=component,hours=hours,
               decisions={8:["D-07"],11:["D-08"]}.get(n,[]),checks=checks,
               high=n in (6,7,8,10),paths=["src/"+component+"/"+i],
               needs={"agents":1,"devices":1} if n>=10 else {"agents":1},
               epic="Transfer protocol",phase="Design" if n==1 else "Verification" if n>=9 else "Implementation")
        p["tasks"][i]=t
    p["baseline"]=list(p["tasks"])
    p["iteration"]=dict(id="Week 1",tasks=["T01","T02","T03","T04","T05"],hours=24)
    p["risks"]["R1"]="Confirm independent read completion evidence before enabling early reuse."
    p["name"]+=" · Simulated example"
