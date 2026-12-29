import json,app
from pathlib import Path
from django.test import Client
from django.core.files.uploadedfile import SimpleUploadedFile
c=Client(HTTP_HOST='localhost')
p=Path('InvoiceTests')
results={}
for file,want in json.loads((p/'expected.json').read_text()).items():
 r=c.post('/extract',{'file':SimpleUploadedFile(file,(p/file).read_bytes())}).json()
 doc=r['doc']
 results[file]=doc
 def norm(x):
    if isinstance(x,list):return [norm(v) for v in x]
    try:return float(x)
    except:return x
 wrong=[k for k in doc if norm(doc[k])!=norm(want[k])]
 print(file,wrong,repr(r['text']) if wrong else 'OK',flush=True)
 assert not wrong,wrong
Path('actual.json').write_text(json.dumps(results))
