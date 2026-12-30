# InvoiceLens AI

Review an invoice alongside its original document, check line arithmetic and ask TensorPass AI Connect to explain discrepancies or draft a supplier query.

## Try the demo

[Open InvoiceLens AI](https://invoicelens-ai.onrender.com/) and click **Run sample**. The default fictional PDF has an incorrect carton amount. Compare the printed and calculated figures, then enable AI review and ask which item caused the discrepancy. Choose **Download sample** to try the same document in **Extract with AI**. No personal or company files are needed.

## Run locally

Use Python 3.13 with Poppler (pdfinfo, pdftotext, pdftoppm) and Tesseract with English data on PATH. From the project directory in PowerShell run

    python -m pip install -r requirements.txt
    $env:TENSORPASS_SITE_KEY = "your-public-site-key"
    python app.py

Open http://127.0.0.1:8091/ and import InvoiceTests/CM-475.pdf. The review and exports work without AI. Use synthetic files only.

| Check | Printed | Calculated |
| --- | ---: | ---: |
| Cartons, 20 at NGN 850 | 18,000 | 17,000 |
| Tape, 5 at NGN 600 | 3,000 | 3,000 |
| Subtotal | 21,000 | 20,000 |
| Total including supplied NGN 1,500 tax | 22,500 | 21,500 |

Select Enable AI review and ask "Compare the printed and calculated subtotals. Which line explains the difference? Draft a supplier query." No email is sent.

## How it works

Django extracts embedded PDF text or runs OCR on images and pages with little text. English label patterns identify candidate fields. Compare them with the document and edit as needed. JavaScript checks whole quantities and computes amounts in kobo. Correct invalid line amounts before exporting. The printed subtotal stays separate from the calculated subtotal. Unavailable printed subtotals are null in the AI tool.

The TensorPass web component loads on demand. Its review_invoice tool returns the current editable fields, calculated totals, signed difference and issues. The provider can receive those fields. Reload between invoices to start a fresh review. The server processes uploads without a database. A hosted deployment sends files to that server. Use fictional data.

## Limits and tests

NGN only. Up to 8 MB and five PDF pages. Rows should contain description, integer quantity, unit price and optionally printed amount. Complex layouts, discounts, multi-page subtotals and OCR errors require manual checking. Tax is taken as supplied. A match does not validate the supplier or authorise payment.

Run in order with Node.js 22 and Python dependencies installed.

    python test_cases.py
    node validate_cases.js
    node check.js

Five synthetic invoices cover PDF, JPEG, PNG, zero tax, decimal prices and discrepancies. The optional generate_cases.py requires matplotlib. The separate verify.py uses Windows Arial.

## Container demo

    docker build -t invoicelens-ai .
    docker run --rm -p 127.0.0.1:8000:8000 -e TENSORPASS_SITE_KEY invoicelens-ai

For hosting, set APP_HOST to the exact hostname without scheme or path and register a TensorPass site key for it. PORT defaults to 8000. Put upload size limits, rate limiting and HTTPS in front of the service before opening it to public traffic. The development server is for local testing only.

## Render quick start

[Deploy on Render](https://render.com/deploy?repo=https://github.com/Fareed04/InvoiceLens-AI)

Use the free Docker web service defined in render.yaml. After the service starts, register its exact hostname with TensorPass and set TENSORPASS_SITE_KEY in the service environment. Redeploy and test the chat. No portfolio key is included. The health endpoint is /health. Auto-deploys are disabled. The demo limits requests per endpoint per worker, so use synthetic documents only.

## Optional AI extraction

Choose **Extract with AI**. Attach one fictional NGN invoice (PDF, PNG or JPEG) to the TensorPass chat and ask "Extract this invoice." If the provider cannot read a scan, import it first, then use **Copy OCR text** and review the text before pasting into chat. Providers may process or train on submitted content. Never use confidential invoices.

The propose_invoice tool stages a candidate without changing the editor. Compare every value with the original, then discard or check the confirmation box and apply. Applying replaces all editor fields and removes the previous preview. Keep your source open separately. The calculator uses quantities and prices independently of printed amounts. Model support varies and a text response alone does not populate the editor.
