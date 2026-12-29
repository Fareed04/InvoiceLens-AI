const src=require('fs').readFileSync('assets/work.js','utf8')
const calculate=new Function(src.slice(src.indexOf('function calculate'),src.indexOf('function render'))+';return calculate')()
const assert=require('node:assert/strict')
const doc={vendor:'Atlas',number:'042',date:'29/12/2026',items:[['Paper','4','12500','50000'],['Toner','2','7500','15000']],tax:'4875',total:'71875'}
for(const total of ['71875','69875','67875','69875.01']){
 const result=calculate({...doc,total})
 assert.equal(result.issues.length,0)
 assert.equal(result.difference,Math.round((Number(total)-69875)*100)/100)
}
assert.ok(calculate({...doc,tax:''}).issues.length)
doc.items[0][3]='40000'
assert.ok(calculate(doc).issues.length)
console.log('6 checks passed')
