const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert');
const data=JSON.parse(fs.readFileSync(0,'utf8'));
function node(tag){return {tag,children:[],append(n){this.children.push(n)}}}
const document={createElement:node,getElementById:node};
const ctx={document,location:{hash:''}};
vm.runInNewContext(fs.readFileSync('pm/console.js','utf8'),ctx);
const list=node('aside'),detail=node('article');
ctx.renderReadiness(list,detail,data);
assert.equal(list.children.length,data.stages.length+1);
assert.equal(detail.children.filter(n=>n.className==='next-action').length,data.blockers.length);
assert.deepStrictEqual(JSON.parse(detail.children.at(-1).children.at(-1).textContent),data);
