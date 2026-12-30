import json,app
from pathlib import Path
from django.test import Client
from django.core.files.uploadedfile import SimpleUploadedFile
c=Client(HTTP_HOST='localhost')
p=Path('InvoiceTests')
results={}
for file,want in json.loads((p/'expected.json').read_text()).items():
 r=c.post('/extract',{'file':SimpleUploadedFile(file,(p/file).read_bytes())}).json()
 assert 'doc' in r,(file,r.get('error'))
 doc=r['doc']
 results[file]=doc
 def norm(x):
    if isinstance(x,list):return [norm(v) for v in x]
    try:return float(x)
    except:return x
 wrong=[k for k in doc if norm(doc[k])!=norm(want[k])]
 print(file,wrong,repr(r['text']) if wrong else 'OK',flush=True)
 assert not wrong,wrong
import sys
if '--check-only' not in sys.argv:
 Path('actual.json').write_text(json.dumps(results))

# Wide table with tax-inclusive totals and metadata sharing one line.
doc=app.parse("""Supplier: Example Metals
Invoice No:EX-103  Date: 15/12/2026
Description | Qty | Unit | Unit Price | Amount | VAT | Total
Metal profiles | 10 | PCS | 1,000.00 | 10,000.00 | 750.00 | 10,750.00
Subtotal: 10,000.00 VAT (7.5%): 750.00 Grand Total: 10,750.00""")
assert doc['number']=='EX-103' and doc['date']=='15/12/2026',doc
assert doc['items']==[['Metal profiles','10','1000.00','10000.00']],doc
assert [doc[k] for k in ('printedSubtotal','tax','total')]==['10000.00','750.00','10750.00'],doc
assert not app.parse('Description Qty Price VAT Total\nProfiles 10 1000 750 10750')['items']
assert not app.parse('Example Metals\nUnreadable scan')['items']
print('Wide table and incomplete data checks passed')

for filename in results:
    response=c.get('/samples/'+filename)
    assert response.status_code==200 and b''.join(response.streaming_content)==(p/filename).read_bytes()
assert c.get('/samples/expected.json').status_code==404
print('Sample downloads passed')
