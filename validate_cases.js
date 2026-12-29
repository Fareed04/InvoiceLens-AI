const fs=require('fs'),assert=require('assert/strict')
const src=fs.readFileSync('assets/work.js','utf8')
const calc=new Function(src.slice(src.indexOf('function calculate'),src.indexOf('function render'))+';return calculate')()
const expected=require('./InvoiceTests/expected.json')
for(const [file,doc] of Object.entries(require('./actual.json'))){
 const d=calc(doc), w=expected[file]
 assert.equal(d.printedSubtotal,w.printedSubtotal)
 if(file==='CM-475.pdf'){
  assert.equal(d.printedSubtotal,21000)
  assert.equal(d.subtotal,20000)
  assert.equal(d.expected,21500)
 }
 assert.equal(d.difference,w.difference)
 assert.equal(d.issues.length,file.startsWith('CM')?1:0)
 console.log(file,d.difference,d.issues)
}
