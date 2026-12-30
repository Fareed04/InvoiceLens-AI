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

# Keep amounts as strings until the editor validates them in kobo.
PRICE = r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?'
DATE = r'(?:\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})'
META = re.compile(
    rf'\b(?P<date>(?:invoice\s+date|date\s+issued|issued|date)\s*[:#-]?\s*{DATE})'
    r'|\b(?P<number>(?:invoice|inv\.?)\s*(?:no\.?|number|ref\.?|id|#|:)\s*[:#-]?\s*[A-Za-z0-9][\w./-]*)',re.I)
SUMMARY = re.compile(
    rf'\b(?P<label>sub[\s-]*total|grand total|total payable|total due|amount due|balance due|invoice total|net total|total|stated tax|vat|tax)'
    rf'(?:\s*\(?\s*(?:@|at)?\s*[\d.]+\s*%\s*\)?)?\s*[:=-]?\s*(?P<amount>{PRICE})(?![\d.,%])',re.I)

def parse(text):
    doc=dict(vendor='',number='',date='',printedSubtotal='',tax='',total='',items=[])
    columns=None
    continuation=False
    for raw in text.splitlines():
        line=re.sub(r'(?i)\bNGN\b|₦|[|¦]',' ',raw).strip()
        line=re.sub(r'\s+',' ',line)
        if not line: continue
        if continuation and re.fullmatch(r'[A-Za-z][A-Za-z /-]{2,70}',line) and not line.isupper() and not re.match(r'(notes?|payment|bank|terms|total|vat|tax|delivery|discount|subtotal|amount|signature|prepared|approved|invoice|page)\b',line,re.I):
            doc['items'][-1][0]+=' '+line
            continuation=False
            continue
        continuation=False
        tags=list(META.finditer(line))
        if tags:
            for tag in tags:
                if tag.lastgroup=='number':
                    doc['number']=re.sub(r'^(?:invoice|inv\.?)\s*(?:no\.?|number|ref\.?|id|#|:)\s*[:#-]?\s*','',tag[0],flags=re.I)
                elif not re.search(r'(due|delivery|order)\s+$',line[:tag.start()],re.I):
                    doc['date']=re.search(DATE+r'$',tag[0])[0]
            line=line[:tags[0].start()].strip()
            if not line: continue
        header=re.search(r'\b(?:qty|quantity)\b(.*)',line,re.I)
        if header and re.search(r'price|rate',header[1],re.I):
            columns=[x.lower() for x in re.findall(r'unit price|unit rate|price|rate|vat|tax|amount|total|discount',header[1],re.I)]
            continue
        summaries=list(SUMMARY.finditer(line))
        if summaries and summaries[0].start()==0:
            for m in summaries:
                label=m['label'].lower()
                key='printedSubtotal' if label.startswith('sub') else 'tax' if re.search('tax|vat',label) else 'total'
                doc[key]=m['amount'].replace(',','')
            columns=None
            continue
        label=re.fullmatch(r'(?:vendor|supplier|from|seller)(?: name)?\s*[:#-]?\s+(.+)',line,re.I)
        if label:
            doc['vendor']=label[1]
            continue
        if re.fullmatch(r'invoice\s+\S*\d\S*',line,re.I):
            doc['number']=line.split()[1]
            continue
        row=re.fullmatch(rf'(.+?)\s+(\d+)(?:\.00)?\s+(?:(?:pcs?|units?|kg|nos?\.?|sets?|bags?|boxes|ea|each|rolls?|x|×)\s+)?({PRICE}(?:\s+{PRICE})*)',line,re.I)
        if row and re.search('[a-z]',row[1],re.I):
            desc,qty,values=row.groups()
            nums=values.replace(',','').split()
            if columns and len(columns)>2:
                if len(nums)!=len(columns) or columns[0] not in ('price','rate','unit price','unit rate') or columns[1]!='amount':
                    continue
            elif len(nums)>2:
                continue
            continuation=bool(columns and len(columns)>2)
            doc['items'].append([desc,qty,nums[0],nums[1] if len(nums)>1 else ''])
        elif not doc['vendor'] and not re.match(r'^(?:tax )?invoice\b',line,re.I) and not re.search(r'\d',line):
            doc['vendor']=line
    return doc
