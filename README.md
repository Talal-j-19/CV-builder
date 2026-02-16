# CV & Resume Generator

A specialized tool for generating professional CVs and Resumes using Google's Gemini AI and LaTeX.

## Setup

1. Create a virtual environment:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set up environment variables:
   - Copy `.env.example` to `.env`
   - Add your `GEMINI_API_KEY`

## Features

### 1. Authentication (New in v2)
The API is now secured. You must register and login to get a Bearer token.
- `POST /auth/register`
- `POST /auth/login`

### 2. Structured Inputs
Avoid hallucinations by providing exact data.
- `POST /generate/structured`: Accepts JSON data + Template Name.

### 3. Resume Parsing (Import)
Upload an existing PDF to extract editable JSON data.
- `POST /parse`: Uses Gemini 2.5 Flash to extract data schemas.

### 4. Smart Compilation
Automatically picks `xelatex`, `lualatex`, or `pdflatex` based on the code content.

## Usage

### API Reference
Run the server:
```bash
uvicorn cv_generator.api:app --reload
```
Visit `http://localhost:8000/docs` for the interactive Swagger UI.

### CLI (Legacy/Admin)
The CLI tool is still available for quick generation without auth:
```bash
python -m cv_generator.cli generate "Software Engineer..."
```
