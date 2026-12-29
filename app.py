import os,sys,secrets,subprocess,json
from io import BytesIO
from pathlib import Path
from django.conf import settings
BASE=Path(__file__).resolve().parent
LOCAL_KEY=(BASE/'.local-site-key').read_text().strip() if (BASE/'.local-site-key').exists() else ''
settings.configure(SECRET_KEY=secrets.token_hex(),ROOT_URLCONF=__name__,ALLOWED_HOSTS=['localhost','127.0.0.1']+os.getenv('APP_HOST','').split(','),MIDDLEWARE=['django.middleware.csrf.CsrfViewMiddleware'],TEMPLATES=[dict(BACKEND='django.template.backends.django.DjangoTemplates',DIRS=[BASE],OPTIONS={"loaders":["django.template.loaders.filesystem.Loader"]})],FILE_UPLOAD_MAX_MEMORY_SIZE=9000000)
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
    except (OSError,subprocess.SubprocessError,Image.DecompressionBombError,TypeError):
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

urlpatterns=[path('',home),path('extract',upload),path('excel',excel),path('assets/<str:path>',serve,{'document_root':BASE/'assets'})]
if __name__=='__main__':
    execute_from_command_line([sys.argv[0],'runserver','127.0.0.1:8091','--noreload'])
