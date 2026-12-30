# Reproducible fictional scan with a multi-column table and a review stamp.
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
import app
from django.test import Client
from django.core.files.uploadedfile import SimpleUploadedFile
im=Image.new('RGB',(1800,2300),'white')
d=ImageDraw.Draw(im)
def write(x,y,s,size=34,color='black'):
    d.text((x,y),s,fill=color,font=ImageFont.truetype('arial.ttf',size))
write(95,90,'Supplier: Sunpeak Workshop',46)
write(95,220,'Invoice No: SP-452                Date: 14/12/2026')
write(95,335,'Bill to: Sample Manufacturing Ltd')
for y in (480,600,775,950):
    d.line((75,y,1730,y),fill='#b9c5cc',width=2)
for y,values in [(510,['Description','Qty','Unit','Unit price','Amount','VAT','Total']),
 (640,['Aluminium rails','12','PCS','2,500.00','30,000.00','2,250.00','32,250.00']),
 (810,['Corner brackets','10','PCS','500.00','5,000.00','375.00','5,375.00'])]:
    for x,val in zip([95,510,630,790,1020,1270,1490],values):write(x,y,val,32)
write(95,700,'Satin finish',26)
write(95,875,'Boxed in pairs',26)
write(950,1100,'Subtotal: 35,000.00')
write(950,1190,'VAT (7.5%): 2,625.00')
write(950,1280,'Grand Total: 37,625.00')
d.rectangle((130,1470,630,1600),outline='darkgreen',width=6)
write(175,1515,'SAMPLE REVIEW',42,'darkgreen')
write(95,1930,'Fictional training document. No payment due.')
buf=BytesIO()
im.save(buf,'PDF',resolution=160)
r=Client(HTTP_HOST='localhost').post('/extract',{'file':SimpleUploadedFile('sample.pdf',buf.getvalue())}).json()
doc=r['doc']
assert doc['number']=='SP-452' and doc['date']=='14/12/2026'
assert doc['items']==[['Aluminium rails Satin finish','12','2500.00','30000.00'],['Corner brackets Boxed in pairs','10','500.00','5000.00']],doc
assert doc['printedSubtotal']=='35000.00' and doc['tax']=='2625.00' and doc['total']=='37625.00'
print('Synthetic scan passed')
