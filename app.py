import os,sys,secrets,subprocess,json
from io import BytesIO
from pathlib import Path
from django.conf import settings
BASE=Path(__file__).resolve().parent
LOCAL_KEY=(BASE/'.local-site-key').read_text().strip() if (BASE/'.local-site-key').exists() else ''
HOST=os.getenv('RENDER_EXTERNAL_HOSTNAME','')
class RequestLimits:
    def __init__(self,get_response):
        self.get_response=get_response
    def __call__(self,request):
        if request.method=='POST':
            size=request.META.get('CONTENT_LENGTH') or ''
            limit=8100000 if request.path=='/extract' else 500000
            if not size.isdigit() or len(size)>9 or int(size)>limit:
                return JsonResponse({'error':'Request too large or missing content length.'},status=413)
            if HOST:
                from django.core.cache import cache
                key='demo:'+request.path
                cache.add(key,0,60)
                if cache.incr(key)>20:
                    return JsonResponse({'error':'Demo busy. Retry in one minute.'},status=429)
        return self.get_response(request)

settings.configure(SECRET_KEY=os.getenv('DJANGO_SECRET_KEY') or secrets.token_hex(),ROOT_URLCONF=__name__,ALLOWED_HOSTS=['localhost','127.0.0.1',HOST]+os.getenv('APP_HOST','').split(','),MIDDLEWARE=['django.middleware.security.SecurityMiddleware',__name__+'.RequestLimits','django.middleware.csrf.CsrfViewMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware'],DATA_UPLOAD_MAX_NUMBER_FILES=1,CSRF_COOKIE_SECURE=bool(HOST),CSRF_TRUSTED_ORIGINS=['https://'+HOST] if HOST else [],TEMPLATES=[dict(BACKEND='django.template.backends.django.DjangoTemplates',DIRS=[BASE],OPTIONS={"loaders":["django.template.loaders.filesystem.Loader"]})],FILE_UPLOAD_MAX_MEMORY_SIZE=9000000)
import django
django.setup()
from django.core.wsgi import get_wsgi_application
application=get_wsgi_application()
from django.urls import path
from django.http import JsonResponse,HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST
from django.views.static import serve
from django.core.management import execute_from_command_line
from openpyxl import Workbook
from PIL import Image
from invoices import extract,parse

def home(request):
    revision = '-'.join(str((BASE / name).stat().st_mtime_ns) for name in ('workspace.html','assets/work.js','assets/style.css'))
    return render(request,'workspace.html',{'revision':revision,'site_key':os.getenv('TENSORPASS_SITE_KEY',LOCAL_KEY)})

@require_POST
def upload(request):
    file=request.FILES.get('file')
    if not file or file.size>8000000:
        return JsonResponse({'error':'Choose a file up to 8 MB.'},status=400)
    try:
        text=extract(file.read())
        return JsonResponse({'doc':parse(text),'text':text[:30000]})
    except ValueError as e:
        msg=str(e)
    except FileNotFoundError:
        msg='Install Poppler and Tesseract and check your PATH.'
    except subprocess.TimeoutExpired as err:
        print('Invoice timeout',err.cmd[0],flush=True)
        return JsonResponse({'error':'Processing timed out. Retry with a single page or a smaller image.'},status=504)
    except subprocess.CalledProcessError as err:
        print('Invoice process failed',err.cmd[0],err.returncode,flush=True)
        msg='OCR failed. Try a clear PNG or JPG.' if err.cmd[0]=='tesseract' else 'Could not open this PDF. Try an unlocked PDF or export the page as an image.'
    except (OSError,subprocess.SubprocessError,Image.DecompressionBombError,TypeError) as err:
        print('Invoice read error',type(err).__name__,flush=True)
        msg='Could not read this file. Try a clear image or an unlocked PDF.'
    return JsonResponse({'error':msg},status=400)

@require_POST
def excel(request):
    book=Workbook()
    sheet=book.active
    sheet.title='Invoice review'
    try:
        rows=json.loads(request.body)
        if not isinstance(rows,list) or len(rows)>500: raise ValueError
        for row in rows:
            if not isinstance(row,list) or len(row)>8: raise ValueError
            for value in row:
                if type(value) not in (str,float,int): raise ValueError
            sheet.append(row)
            for cell in sheet[sheet.max_row]:
                if isinstance(cell.value,str): cell.data_type='s'
    except (ValueError,TypeError):
        return HttpResponse(status=400)
    for col in 'ABCDE': sheet.column_dimensions[col].width=34 if col=='A' else 22
    out=BytesIO()
    book.save(out)
    return HttpResponse(out.getvalue(),content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

def sample_file(request, name):
    if name not in {'CM-475.pdf','HL-204.pdf','KR-618.jpg','OD-352.png','CP-931.pdf'}:
        return HttpResponse(status=404)
    return serve(request,name,document_root=BASE/'InvoiceTests')

urlpatterns=[path('samples/<str:name>',sample_file),path('health',lambda request:JsonResponse({'status':'ok'})),path('',home),path('extract',upload),path('excel',excel),path('assets/<str:path>',serve,{'document_root':BASE/'assets'})]
if __name__=='__main__':
    execute_from_command_line([sys.argv[0],'runserver','127.0.0.1:8091','--noreload'])
