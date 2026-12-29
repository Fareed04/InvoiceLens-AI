from pathlib import Path
import json,os
os.environ['MPLCONFIGDIR']=str(Path('.mpl').resolve())
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from matplotlib import rcParams
rcParams['pdf.fonttype']=42
out=Path('InvoiceTests')
out.mkdir(exist_ok=True)
cases=[
('Harbourleaf Paper','Lagos','HL-204','pdf','Vendor','Invoice no.','Date','VAT (7.5%)','Grand total',[('Copy paper',4,12500,50000),('Toner',2,7500,15000)],4875,71875,2000),
('Orchid Desk Supply','Abuja','OD-352','png','Supplier','Invoice','Date','Tax','Total',[('Desk lamps',3,18000,54000),('Cable trays',4,4500,18000)],0,72000,0),
('Kora Ridge Services','Ibadan','KR-618','jpg','From','Invoice','Date','VAT','Amount due',[('Site visits',2,35000,70000),('Repairs',1,10000,10000)],6000,84500,-1500),
('Cedar Mile Packaging','Kano','CM-475','pdf','Seller','Invoice ref','Issued','VAT 7.5%','Balance due',[('Cartons',20,850,18000),('Tape',5,600,3000)],1500,22500,1000),
('Creekline Print','Enugu','CP-931','pdf','Supplier','Invoice number','Invoice date','Tax','Total due',[('Booklets',15,1250.50,18757.50),('Posters',3,2400,7200)],1946.81,27904.31,0)]
truth={}
for i,(name,city,num,ext,v,n,d,t,g,items,tax,total,diff) in enumerate(cases):
 f=Figure(figsize=(8,10),dpi=200);a=f.add_axes([0,0,1,1]);a.set(xlim=(0,800),ylim=(1000,0));a.axis('off')
 accent=['#086956','#324a81','#924021','#683a77','#165a75'][i]
 def rect(x,y,w,h,c):a.add_patch(Rectangle((x,y),w,h,color=c,lw=0))
 def txt(x,y,s,size=12,b=False,c='#1a3040',right=False):
  a.text(x,y,s,fontsize=size,color=c,weight='bold' if b else 'normal',ha='right' if right else 'left',va='center')
 rect(0,0,800,12,accent)
 txt(48,70,'INVOICE',26,True,accent);txt(752,70,'SYNTHETIC   /   NGN',11,True,accent,True)
 date=f'{12+i}/12/2026'
 for j,line in enumerate([v+': '+name,n+': '+num,d+': '+date]):
  txt(48,145+43*j,line,15 if j==0 else 13,j==0)
 txt(48,289,city+'  /  Nigeria     •     Bill to: Sample Operations Ltd',11)
 cols=[48,414,565,740]
 if i%2:cols[1:3]=[356,545]
 rect(36,333,728,53,accent)
 for j,s in enumerate(['Description','Qty','Unit price','Amount']):txt(cols[j],359,s,11,True,'white',j>0)
 fmt=lambda x:f'{x:,.2f}' if ext=='pdf' else str(x)
 for k,row in enumerate(items):
  y=425+64*k
  if k:rect(36,y-30,728,60,'#eff4f7')
  for j,val in enumerate(row):txt(cols[j],y,fmt(val) if j>1 else str(val),12,False,'#1a3040',j>0)
 for k,(lab,val) in enumerate([('Subtotal',sum(x[3] for x in items)),(t,tax),(g,total)]):
  y=584+60*k
  if k==2:rect(330,y-28,434,56,'#e8f0f2')
  txt(350,y,lab,13,k==2,accent);txt(740,y,fmt(val),13,k==2,accent,True)
 rect(48,849,704,1,accent)
 txt(48,889,'Training document only. No payment is due.',11,True,accent)
 txt(48,928,'Fictional supplier and customer   /   InvoiceLens AI test set',10)
 file=num+'.'+ext
 f.savefig(out/file,dpi=200)
 truth[file]=dict(vendor=name,number=num,date=date,tax=tax,total=total,items=items,printedSubtotal=sum(r[3] for r in items),difference=diff)
(out/'expected.json').write_text(json.dumps(truth,indent=2))
