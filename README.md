# 🔍 OCR Agent

A local application for extracting text and math formulas from images using OCR models, with a Word-like editor for editing and exporting.

## Features

- **Image Upload & Selection**: Upload images and select regions using rectangle tools
- **Text OCR**: Extract text using PaddleOCR or EasyOCR
- **Formula OCR**: Extract LaTeX formulas using pix2tex
- **Multiple Output Formats**: View results as plain text, LaTeX, MathML, or rendered preview
- **Rich Text Editor**: MS Word-like editor with full formatting support
- **Page Management**: Create, edit, reorder, and delete pages
- **PDF Export**: Export all pages as a formatted PDF
- **Dark/Light Mode**: Toggle between themes

## Tech Stack

### Backend
- Python 3.9
- FastAPI + Uvicorn
- PaddleOCR (text recognition)
- EasyOCR (alternative text recognition)
- pix2tex (formula/LaTeX recognition)
- PostgreSQL + SQLAlchemy
- ReportLab (PDF generation)

### Frontend
- React 18 + TypeScript
- Vite
- TipTap (rich text editor)
- Fabric.js (canvas/image selection)
- Tailwind CSS
- KaTeX (math rendering)
- Zustand (state management)

## Prerequisites

- Python 3.9 (required for OCR library compatibility)
- Node.js 18+
- Docker (for PostgreSQL)

## Installation

### 1. Clone and setup Python environment

```bash
# Create virtual environment with Python 3.9
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install Python dependencies
pip install -e .
```

### 2. Start PostgreSQL

```bash
docker-compose up -d
```

### 3. Install Frontend dependencies

```bash
cd frontend
npm install
```

## Running the Application

### Start Backend

```bash
# From project root
cd backend
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at http://localhost:8000
- API Docs: http://localhost:8000/docs

### Start Frontend

```bash
# From project root
cd frontend
npm run dev
```

The application will be available at http://localhost:5173

## Usage

1. **Upload an Image**: Click "Upload Image" to load an image with text or formulas
2. **Select Tool**: Choose "Text" for regular text or "Formula" for math equations
3. **Draw Selection**: Draw a rectangle around the content you want to extract
4. **View Result**: See the extracted content in the bottom panel
5. **Toggle Format**: For formulas, switch between Text, LaTeX, MathML, or Preview
6. **Insert to Editor**: Click "Insert to Editor" to add content to the right panel
7. **Edit & Format**: Use the toolbar to format your content
8. **Save Pages**: Create and save multiple pages
9. **Export PDF**: Export all pages as a PDF document

## OCR Models

| Model | Purpose | Accuracy | Speed |
|-------|---------|----------|-------|
| PaddleOCR | Text recognition | Excellent | Fast |
| EasyOCR | Text recognition (alternative) | Very Good | Medium |
| pix2tex | LaTeX formula recognition | Good | Medium |

## API Endpoints

### OCR
- `POST /api/ocr/extract` - Extract text or formula from image region
- `GET /api/ocr/models` - Get available OCR models

### Documents
- `POST /api/documents/` - Create new document
- `GET /api/documents/` - List all documents
- `GET /api/documents/{id}` - Get document by ID
- `PUT /api/documents/{id}` - Update document name
- `DELETE /api/documents/{id}` - Delete document

### Pages
- `POST /api/documents/{id}/pages` - Create new page
- `GET /api/documents/{id}/pages` - List document pages
- `PUT /api/documents/{id}/pages/{page_id}` - Update page
- `DELETE /api/documents/{id}/pages/{page_id}` - Delete page
- `POST /api/documents/{id}/pages/reorder` - Reorder pages

### Export
- `POST /api/export/` - Export document to PDF or text
- `GET /api/export/download/{filename}` - Download exported file

## Storage Estimates

| Component | Size |
|-----------|------|
| PaddleOCR models | ~150-200 MB |
| pix2tex models | ~400-500 MB |
| EasyOCR models | ~100 MB |
| Python dependencies | ~500 MB - 1 GB |
| Frontend (node_modules) | ~200 MB |
| **Total** | **~1.5 - 2 GB** |

## Environment Variables

Copy `.env.example` to `.env` and modify as needed:

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ocr_agent
HOST=0.0.0.0
PORT=8000
DEBUG=True
```

## Troubleshooting

### OCR models not loading
- Ensure Python 3.9 is being used (some OCR libraries have compatibility issues with newer versions)
- First extraction may take time as models are loaded on demand

### Database connection issues
- Ensure Docker is running: `docker-compose ps`
- Check PostgreSQL logs: `docker-compose logs postgres`

### Frontend not connecting to backend
- Ensure backend is running on port 8000
- Check CORS settings in backend config

## License

MIT
