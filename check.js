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

const extractHelpers=new Function(src.slice(src.indexOf('function validateDraft'),src.indexOf('function showDraft'))+';return validateDraft')()
const invoice={number:'CM-475',printedSubtotal:'21,000',total:'22500',tax:'1500',items:[{description:'Cartons',quantity:'20',unitPrice:'850',printedAmount:'18000'},{description:'Tape',quantity:'5',unitPrice:'600',printedAmount:'3000'}]}
assert.equal(calculate(extractHelpers(invoice)).difference,1000)
assert.equal(extractHelpers({items:[],number:'A'}).total,'')
assert.throws(()=>extractHelpers({...invoice,total:'1e5'}))
assert.throws(()=>extractHelpers({...invoice,items:Array(101).fill({})}))
assert.throws(()=>extractHelpers({...invoice,items:[{quantity:'-3'}]}))
console.log('AI draft checks passed')
