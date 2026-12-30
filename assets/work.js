const $=s=>document.querySelector(s), key=document.currentScript.dataset.siteKey
const money=n=>n.toLocaleString('en-NG',{minimumFractionDigits:2,maximumFractionDigits:2})
const sample={vendor:'Atlas Office · Demo',number:'DEMO-042',date:'29/12/2026',printedSubtotal:65000,tax:4875,total:71875,items:[['Paper',4,12500,50000],['Toner',2,7500,15000]]}
function add(values=[]){
 const row=document.createElement('div')
 row.className='line'
 row.innerHTML='<input aria-label="Description" placeholder="Description">'+['Qty','Unit price','Printed amount'].map(name=>'<label><span>'+name+'</span><input inputmode="decimal" aria-label="'+name+'"></label>').join('')+'<button aria-label="Remove item">×</button>'
 row.querySelectorAll('input').forEach((el,i)=>el.value=values[i]??'')
 row.querySelector('button').onclick=()=>{row.remove();render()}
 $('#items').append(row)
}
if(!$('#printedSubtotal')) $('#subtotal').parentElement.insertAdjacentHTML('afterend','<label class="bar">Printed subtotal<input id="printedSubtotal" placeholder="Optional"></label>')
function load(doc,text='',source='Synthetic demo'){
 for(const id of ['vendor','number','date','tax','total','printedSubtotal']) $('#'+id).value=doc[id]??''
 $('#source').textContent=source
 $('#items').replaceChildren()
 ;(doc.items.length?doc.items:[[]]).forEach(add)
 $('#raw').open=false
 $('#raw').hidden=!text
 $('pre').textContent=text
 render()
}
function calculate(doc){
 const issues=[]
 const cents=s=>/^(?:\d{1,9}|\d{1,3}(?:,\d{3}){1,2})(?:\.\d{1,2})?$/.test(s)?Math.round(Number(s.replaceAll(',',''))*100):NaN
 let subtotal=0
 if(!doc.vendor||!doc.number||!doc.date)issues.push('Check supplier, number and date.')
 if(!doc.items.length)issues.push('Add a line item.')
 const items=doc.items.map(([description,q,p,a],i)=>{
  const qty=/^\d{1,5}$/.test(q)?Number(q):0,price=cents(p),amount=qty*price
  if(!description||!qty||!Number.isSafeInteger(amount)||amount>99999999999) issues.push('Check item '+(i+1)+'.')
  if(a&&cents(a)!==amount)issues.push('Check printed amount on item '+(i+1)+'.')
  subtotal+=amount
  return {description,qty,price:price/100,printed:a?cents(a)/100:'',amount:amount/100}
 })
 const printed=doc.printedSubtotal?cents(doc.printedSubtotal):null
 if(printed!==null&&!Number.isFinite(printed))issues.push('Check printed subtotal.')
 const tax=cents(doc.tax),total=cents(doc.total),expected=subtotal+tax
 if(!Number.isFinite(total+tax))issues.push('Enter total and tax (0 if none).')
 if(!Number.isSafeInteger(subtotal)&&!issues.length)issues.push('Check subtotal.')
 return {...doc,currency:'NGN',items,printedSubtotal:printed===null?null:printed/100,subtotal:subtotal/100,tax:tax/100,total:total/100,expected:expected/100,difference:(total-expected)/100,issues}
}
function render(){
 const fields=Object.fromEntries(['vendor','number','date','tax','total','printedSubtotal'].map(id=>[id,$('#'+id).value.trim()]))
 const d=calculate({...fields,items:Array.from(document.querySelectorAll('#items .line'),row=>Array.from(row.querySelectorAll('input'),el=>el.value.trim()))})
 for(const id of ['subtotal','expected']) $('#'+id).textContent=Number.isFinite(d[id])?money(d[id]):'—'
 const valid=!d.issues.length
 document.querySelectorAll('#items .line').forEach((row,i)=>{
  const item=d.items[i]
  const input=row.querySelectorAll('input')[3]
  const mismatch=d.issues.includes('Check printed amount on item '+(i+1)+'.')
  input.setAttribute('aria-invalid',String(mismatch))
  input.title=mismatch?'Calculated amount: '+money(item.amount):''
  row.querySelector('.hint')?.remove()
  if(mismatch&&Number.isFinite(item.amount)){
   const hint=document.createElement('div')
   hint.className='hint'
   hint.textContent='Quantity × unit price = ₦'+money(item.amount)
   row.append(hint)
  }
 })
 for(const id of ['vendor','number','date','tax','total','printedSubtotal']){
  const missing=id==='printedSubtotal'?Number.isNaN(d.printedSubtotal):!fields[id]||(['tax','total'].includes(id)&&!Number.isFinite(d[id]))
  $('#'+id).setAttribute('aria-invalid',String(missing))
 }
 const mismatch=Number.isFinite(d.printedSubtotal)&&Number.isFinite(d.subtotal)&&d.printedSubtotal!==d.subtotal
 $('#flag').className=!mismatch&&valid&&!d.difference?'ok':''
 $('#flag').textContent=[...d.issues,...(mismatch?['Printed subtotal differs from calculated subtotal.']:[]),Number.isFinite(d.difference)&&d.items.length&&d.items.every(i=>i.qty&&Number.isFinite(i.amount))?(d.difference?'₦'+money(Math.abs(d.difference))+(d.difference>0?' above':' below')+' expected':'Totals match'):''].join('\n')
 $('#xlsx').disabled=$('#csv').disabled=!valid
 return d
}
const post=(path,body,signal)=>fetch(path,{signal,method:'POST',body,headers:{'X-CSRFToken':$('[name=csrfmiddlewaretoken]').value}})
$('#upload').onclick=()=>$('#file').click()
// Older running Django processes can serve the previous template with current assets.
if(!$('#drop')) {
 const grid=$('.grid')
 const editor=document.createElement('div')
 editor.className='editor'
 editor.append($('#flag'),...Array.from(grid.children))
 grid.append(editor)
 grid.insertAdjacentHTML('afterbegin','<div class="original"><div class="bar"><h2>Original invoice</h2><button id="expand" aria-expanded="false">Expand</button></div><button id="drop">Drop a PDF or image here, or browse files</button><div id="preview"></div></div>')
}
$('#drop').onclick=()=>$('#file').click()
const original=$('.original')
for(const event of ['dragover','drop','dragleave']){
 original.addEventListener(event,e=>{
  e.preventDefault()
  original.classList.toggle('over',event==='dragover')
  if(event==='drop')importInvoice(e.dataTransfer.files[0])
 })
}
$('#expand').onclick=()=>{
 const expanded=$('.grid').classList.toggle('wide')
 $('#expand').textContent=expanded?'Side by side':'Expand'
 $('#expand').setAttribute('aria-expanded',String(expanded))
}
let url
function preview(file){
 const box=$('#preview')
 box.replaceChildren()
 if(url)URL.revokeObjectURL(url)
 url=null
 if(!file){
  box.innerHTML='<article><small>ATLAS OFFICE &nbsp; / &nbsp; DEMO</small><h2>Invoice DEMO-042</h2><p>29 December 2026 · NGN</p><hr><div>Paper · 4 × 12,500 <b>50,000</b></div><div>Toner · 2 × 7,500 <b>15,000</b></div><div>Tax <b>4,875</b></div><hr><div>Invoice total <b>71,875</b></div></article>'
  return
 }
 const pdf=file.type==='application/pdf'||/\.pdf$/i.test(file.name)
 const el=document.createElement(pdf?'iframe':'img')
 el.alt=el.title=file.name
 url=URL.createObjectURL(new Blob([file],{type:pdf?'application/pdf':/\.png$/i.test(file.name)?'image/png':'image/jpeg'}))
 el.src=url+(pdf?'#view=FitH&navpanes=0':'')
 box.append(el)
}
$('#file').onchange=e=>{
 const file=e.target.files[0];if(!file)return
 e.target.value=''
 importInvoice(file)
}
async function importInvoice(file){
 if(!file||$('#upload').disabled)return
 if(!['localhost','127.0.0.1'].includes(location.hostname)&&!confirm('This demo uploads the file to a public server for processing. Use fictional invoices only. Continue with a synthetic file?'))return
 const data=new FormData();data.append('file',file)
 $('#upload').disabled=$('#demo').disabled=$('#drop').disabled=true
 $('.editor').inert=true
 $('#notice').textContent='Reading invoice on the server. Scans may take a minute…'
 try{
  if(file.size>8000000)throw Error('Choose a file up to 8 MB.')
  const res=await post('/extract',data,AbortSignal.timeout(145000))
  if(!res.headers.get('content-type')?.includes('application/json'))throw Error('Server unavailable. Refresh the page and retry.')
  const payload=await res.json()
  if(!res.ok)throw Error(payload.error)
  preview(file)
  const doc=payload.doc
  const missing=['vendor','number','date','tax','total'].filter(k=>!doc[k]).map(k=>({vendor:'supplier',number:'invoice number'}[k]||k))
  if(!doc.items.length) missing.push('line items')
  load(doc,payload.text,missing.length?'Partial import':'Imported invoice')
  if(missing.length){
   $('#notice').textContent='Could not identify '+missing.join(', ')+'. Compare with the original and enter missing details manually.'
   $('#raw').open=Boolean(payload.text)
   return
  }
  $('#notice').textContent=file.name+' · Compare every field and item with the original. Extraction may miss lines.'
 }catch(err){$('#notice').textContent='Import failed. Previous invoice retained. '+err.message}
 finally{$('#upload').disabled=$('#demo').disabled=$('#drop').disabled=false;$('.editor').inert=false}
}
function rows(d){
 return [['Supplier',d.vendor],['Invoice',d.number],['Date',d.date],['Currency','NGN'],['Description','Qty','Unit price','Printed amount','Calculated'],...d.items.map(i=>Object.values(i)),['Printed subtotal',d.printedSubtotal??''],['Calculated subtotal',d.subtotal],...['tax','expected','total','difference'].map(k=>[k,d[k]])]
}
async function download(ext){
 const d=render();if(d.issues.length)return
 const data=rows(d)
 let blob
 if(ext==='xlsx'){
  const res=await post('/excel',JSON.stringify(data))
  if(!res.ok)throw Error('Excel export failed')
  blob=await res.blob()
 }else{
  const escape=v=>'"'+(typeof v==='string'&&/^\s*[=+@-]/.test(v)?"'":'')+String(v).replaceAll('"','""')+'"'
  blob=new Blob(['\ufeff'+data.map(r=>r.map(escape).join(',')).join('\r\n')],{type:'text/csv'})
 }
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='invoice-review.'+ext;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
for(const ext of ['xlsx','csv']) $('#'+ext).onclick=()=>download(ext).catch(e=>$('#notice').textContent=e.message)
$('#add').onclick=()=>{add();render()}
$('#demo').onclick=()=>{preview();load(sample);$('#notice').textContent='Synthetic example loaded.'}
$('main').oninput=render
$('#enable').onclick=()=>{
 const chat=$('#assistant').content.firstElementChild.cloneNode(true)
 chat.tools={
  async listTools(){return [{name:'review_invoice',description:'Read current invoice and signed variance in NGN',inputSchema:{type:'object',properties:{}}}]},
  async callTool(name){if(name!=='review_invoice')throw Error('Unknown tool');const {subtotal,total,expected,...rest}=render();return JSON.stringify({...rest,calculatedSubtotal:subtotal,printedTotal:total,calculatedTotal:expected})}
 }
 document.body.append(chat)
 const sdk=document.createElement('script')
 sdk.dataset.siteKey=key
 sdk.src='https://cdn.jsdelivr.net/npm/@tensorpass/aiconnect-elements@0.1.30/dist/aiconnect-elements.js'
 $('#enable').disabled=true
 $('#status').textContent='Loading AI Connect…'
 sdk.onload=()=>$('#status').textContent='Open chat and ask “Why was this invoice flagged?”'
 sdk.onerror=()=>{$('#status').textContent='Unable to load chat. Check your connection.';chat.remove();$('#enable').disabled=false}
 document.body.append(sdk)
}
load(sample)

preview()
