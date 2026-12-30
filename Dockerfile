FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends poppler-utils tesseract-ocr-eng tesseract-ocr && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt "gunicorn>=23,<27"
COPY app.py invoices.py workspace.html ./
COPY assets/ ./assets/
ENV HOME=/tmp OMP_THREAD_LIMIT=1
COPY InvoiceTests/ ./InvoiceTests/
COPY test_cases.py ./
USER 10001
RUN python test_cases.py --check-only
EXPOSE 8000
CMD ["sh","-c","exec gunicorn --bind 0.0.0.0:${PORT:-8000} --timeout 150 app:application"]
