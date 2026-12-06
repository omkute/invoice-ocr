# DocuGrid OCR — PDF to Structured Excel

A web application that scans digital or scanned PDFs using **Docling** (OCR, layout analysis, and table extraction), structures varied layouts into user-selected schemas using **Google Gemini** (with a deterministic local rule-based fallback when no API key is configured), lets you review and edit the extracted data side-by-side with the PDF, and exports clean `.xlsx` workbooks.

## Features

- **Hybrid Extraction Pipeline**:
  - **Docling** handles OCR, layout detection, Markdown export, and structured table parsing.
  - **Google Gemini API** maps varied document layouts (invoices, receipts, bank statements, custom forms) into the chosen Excel schema.
  - **Local Fallback Mode**: Works offline without an API key by matching key-value pairs and Docling tables deterministically.
- **Preset & Custom Templates**:
  - Built-in presets: `Invoice`, `Receipt`, `Bank Statement`, `General Document / Auto-Table`.
  - Create, edit, and save custom header fields + line-item columns in browser `localStorage` (stateless backend, no database or login required).
- **Side-by-Side Review UI**:
  - Interactive PDF page preview + page-range selection (`From Page` / `To Page`).
  - Inline-editable Summary fields and Line Items grid (add/delete rows, add columns).
  - Toggleable **Docling Markdown** and **Raw Tables** verification tabs.
- **Excel (`.xlsx`) Export**:
  - **Multi-sheet** (`Summary` + `Line Items`) by default, or **Single flat sheet** export.
  - Styled headers, frozen header rows, auto-fitted columns, and numeric/currency coercion.

## Local Development

### 1. Backend (FastAPI)

```bash
cp .env.example .env
# Optional: add GEMINI_API_KEY=... in .env (or configure it in the web UI Settings modal)

cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run backend tests:

```bash
cd backend
pytest
```

### 2. Frontend (React + Vite + TypeScript)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.

## Docker Deployment

```bash
cp .env.example .env
docker compose up --build
```

Then open `http://localhost:3000`.
