import app
from django.test import Client
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
from openpyxl import load_workbook
import json
c=Client(HTTP_HOST='localhost',enforce_csrf_checks=True)
assert c.get('/').status_code==200
token=c.cookies['csrftoken'].value
im=Image.new('RGB',(1300,950),'white')
ImageDraw.Draw(im).multiline_text((80,80),'Vendor: Atlas Office\nInvoice: DEMO-042\nDate: 29/12/2026\nPaper 4 12500 50000\nToner 2 7500 15000\nTax 4875\nTotal 71875',font=ImageFont.truetype('arial.ttf',48),fill='black',spacing=32)
for fmt in ['PNG','JPEG','PDF']:
    f=BytesIO()
    im.save(f,format=fmt)
    f.seek(0)
    f.name='invoice.'+fmt.lower()
    r=c.post('/extract',{'file':f},HTTP_X_CSRFTOKEN=token)
    print(fmt,r.content[:450])
    assert r.status_code==200
    d=r.json()['doc']
    assert len(d['items'])==2 and d['total']=='71875' and d['tax']=='4875'
r=c.post('/excel',json.dumps([['=1+1',69875]]),content_type='application/json',HTTP_X_CSRFTOKEN=token)
s=load_workbook(BytesIO(r.content)).active
assert s['A1'].data_type=='s' and s['B1'].value==69875
print('Excel passed')
