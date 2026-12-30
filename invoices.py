import re
import os
import time
import subprocess
from io import BytesIO
from PIL import Image, ImageOps

def ocr(data):
    with Image.open(BytesIO(data)) as im:
        if im.width * im.height > 24000000:
            raise ValueError('Image exceeds 24 megapixels.')
        image = ImageOps.exif_transpose(im).convert('L')
        image.thumbnail((3000,3000))
        buf=BytesIO()
        image.save(buf,'PPM')
    return run(buf.getvalue(),'tesseract','stdin','stdout','--psm','6').decode('utf8','replace')

def run(data,*args):
    started=time.monotonic()
    try:
        return subprocess.run(args,input=data,capture_output=True,check=True,
                              env={**os.environ,'OMP_THREAD_LIMIT':'1'},
                              timeout=65 if args[0]=='tesseract' else 20).stdout
    finally:
        print(f'Invoice stage {args[0]} {time.monotonic()-started:.2f}s',flush=True)

def extract(data):
    if data.startswith(b'%PDF-'):
        info=run(data,'pdfinfo','-')
        pages=int(re.search(rb'Pages:\s+(\d+)',info)[1])
        if pages>5:
            raise ValueError('Use a PDF of up to five pages.')
        chunks=[]
        for page in range(1,pages+1):
            n=str(page)
            text=run(data,'pdftotext','-layout','-f',n,'-l',n,'-','-').decode('utf8','replace')
            if len(text.strip())<20:
                text=ocr(run(data,'pdftoppm','-f',n,'-l',n,'-singlefile','-scale-to','2200','-png','-'))
            chunks.append(text)
        return '\n'.join(chunks)
    if not data.startswith((b'\x89PNG',b'\xff\xd8')):
        raise ValueError('Choose a PNG, JPEG or PDF.')
    return ocr(data)
def parse(text):
    doc=dict(vendor='',number='',date='',printedSubtotal='',tax='',total='',items=[])
    money=r'([\d,]+(?:\.\d{1,2})?)'
    for raw in text.splitlines():
        line=re.sub(r'(?i)\bNGN\b|₦','',raw.strip()).strip()
        if not line: continue
        for key,label in [('date',r'(?:invoice\s+)?date|issued'),('number',r'invoice(?:\s*(?:no\.?|number|ref|id|#))?'),('vendor',r'vendor|supplier|from|seller')]:
            m=re.fullmatch('(?:'+label+r')\s*[:#-]?\s+(.+)',line,re.I)
            if m:
                doc[key]=m[1]
                break
        else:
            m=re.fullmatch(r'(vat|tax|stated tax|grand total|total(?: due)?|amount due|balance due|invoice total|sub\s*total)(?:\s*\(?[\d.]+%\)?)?\s*:?\s*'+money,line,re.I)
            if m:
                if m[1].lower().startswith('sub'):
                    doc['printedSubtotal']=m[2].replace(',','')
                else:
                    doc['tax' if re.search('tax|vat',m[1],re.I) else 'total']=m[2].replace(',','')
                continue
            m=re.fullmatch(r'(.+?)\s+(\d+)\s+(?:[x×]\s*)?'+money+r'(?:\s+'+money+r')?',line)
            if m:
                doc['items'].append([v.replace(',','') if i else v for i,v in enumerate(m.groups())])
            elif not doc['vendor'] and line.lower()!='invoice' and not re.search(r'\d',line):
                doc['vendor']=line
    return doc
