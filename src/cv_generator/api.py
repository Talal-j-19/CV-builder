import os
import shutil
from contextlib import asynccontextmanager
from typing import Optional, List
import uuid

import uvicorn
from fastapi import FastAPI, HTTPException, Depends, status, UploadFile, File, Form
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from sqlmodel import Session, select
from pydantic import BaseModel
from jinja2 import Template as JinjaTemplate

from .db import create_db_and_tables, get_session
from .models import User, CV, Template
from .auth import (
    get_password_hash, 
    verify_password, 
    create_access_token, 
    get_current_user,
    ACCESS_TOKEN_EXPIRE_MINUTES
)
from .client import CVClient
from .compiler import CVCompiler
from .templates import seed_templates

# --- Schemas ---

class Token(BaseModel):
    access_token: str
    token_type: str

class UserCreate(BaseModel):
    email: str
    password: str
    full_name: Optional[str] = None

class UserRead(BaseModel):
    id: int
    email: str
    full_name: Optional[str] = None

class CVRequest(BaseModel):
    description: str
    context: str = None

class CVResponse(BaseModel):
    latex_code: str
    pdf_url: str = None
    logs: str = None

class CVData(BaseModel):
    basics: dict
    work: List[dict]
    education: List[dict]
    # Add other fields as loosely typed dicts for flexibility

class StructuredCVRequest(BaseModel):
    template_name: str = "Basic"
    data: CVData

# --- App ---

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    with next(get_session()) as session:
        seed_templates(session)
    yield


os.makedirs("static/uploads", exist_ok=True)
os.makedirs("output/cvs", exist_ok=True)
os.makedirs("output/parsed", exist_ok=True)

app = FastAPI(title="CV Generator API", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")



# --- Auth ---

@app.post("/auth/register", response_model=UserRead)
def register(user: UserCreate, session: Session = Depends(get_session)):
    existing_user = session.exec(select(User).where(User.email == user.email)).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    print(f"DEBUG: Registering {user.email}, password len={len(user.password)}")
    hashed_pw = get_password_hash(user.password)
    db_user = User(email=user.email, password_hash=hashed_pw, full_name=user.full_name)
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    return db_user

@app.post("/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == form_data.username)).first()
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/auth/me", response_model=UserRead)
def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user

# --- Core Features ---

@app.post("/generate", response_model=CVResponse)
async def generate_cv(req: CVRequest, current_user: User = Depends(get_current_user)):
    try:
        client = CVClient()
        latex = client.generate_cv(req.description, req.context)
        
        compiler = CVCompiler()
        file_id = str(uuid.uuid4())[:8]
        pdf_path = os.path.join("output", "cvs", f"cv_{file_id}.pdf")
        
        pdf_file, logs = compiler.compile_latex_to_pdf(latex, output_path=pdf_path)
        
        return CVResponse(latex_code=latex, pdf_url=f"/files/cv_{file_id}.pdf", logs=logs)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generate/structured", response_model=CVResponse)
async def generate_structured(req: StructuredCVRequest, session: Session = Depends(get_session), current_user: User = Depends(get_current_user)):
    # 1. Fetch Template
    template = session.exec(select(Template).where(Template.name == req.template_name)).first()
    if not template:
        raise HTTPException(404, "Template not found")
    
    # 2. Render Jinja
    try:
        jinja_template = JinjaTemplate(template.latex_source)
        # Pass Pydantic model as dict
        latex = jinja_template.render(**req.data.dict())
    except Exception as e:
        raise HTTPException(500, f"Template rendering failed: {e}")
        
    # 3. Compile
    try:
        compiler = CVCompiler()
        file_id = str(uuid.uuid4())[:8]
        pdf_path = os.path.join("output", "cvs", f"cv_{file_id}.pdf")
        pdf_file, logs = compiler.compile_latex_to_pdf(latex, output_path=pdf_path)
        
        return CVResponse(latex_code=latex, pdf_url=f"/files/cv_{file_id}.pdf", logs=logs)
    except Exception as e:
        raise HTTPException(500, f"Compilation failed: {e}")

@app.post("/upload/photo")
async def upload_photo(file: UploadFile = File(...), current_user: User = Depends(get_current_user)):
    file_ext = os.path.splitext(file.filename)[1]
    filename = f"{current_user.id}_{uuid.uuid4()}{file_ext}"
    path = os.path.join("static", "uploads", filename)
    
    with open(path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    return {"url": f"/static/uploads/{filename}", "local_path": path}

@app.post("/parse")
async def parse_cv(file: UploadFile = File(...), current_user: User = Depends(get_current_user)):
    # 1. Save file temporarily
    file_ext = os.path.splitext(file.filename)[1]
    filename = f"parse_{uuid.uuid4()}{file_ext}"
    path = os.path.join("output", "parsed", filename)
    
    with open(path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # 2. Extract Text (Simplified: For now, assuming basic text extraction or rely on Gemini Vision if image)
    # Ideally, we used a PDF parser here. For this MVP, we will try to read text if it's text-based, or error.
    # IMPROVEMENT: Use pypdf to extract text
    
    import PyPDF2
    text_content = ""
    try:
        with open(path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text_content += page.extract_text() + "\n"
    except Exception:
        # If not PDF or failed, might be image. 
        # For MVP, we treat it as "needs extract". 
        pass
    
    if not text_content:
        # Fallback: Just tell Gemini to look at the file (if we implement file API uploading)
        # OR return error for now
        return {"error": "Could not extract text from PDF. Image parsing not yet implemented."}

    # 3. Gemini Parse
    client = CVClient()
    json_str = client.parse_cv_text(text_content)
    
    return {"data": json_str}

class ModificationRequest(BaseModel):
    latex_code: str
    instruction: str

class CompileRequest(BaseModel):
    latex_code: str

# ... existing endpoints ...

@app.post("/modify", response_model=CVResponse)
async def modify_cv(req: ModificationRequest, current_user: User = Depends(get_current_user)):
    try:
        client = CVClient()
        # Clean latex if surrounded by markdown code blocks (common LLM artifact)
        clean_latex = req.latex_code.replace("```latex", "").replace("```", "")
        
        new_latex = client.modify_cv(clean_latex, req.instruction)
        
        compiler = CVCompiler()
        file_id = str(uuid.uuid4())[:8]
        pdf_path = os.path.join("output", "cvs", f"cv_{file_id}.pdf")
        
        pdf_file, logs = compiler.compile_latex_to_pdf(new_latex, output_path=pdf_path)
        
        return CVResponse(latex_code=new_latex, pdf_url=f"/files/cv_{file_id}.pdf", logs=logs)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/compile", response_model=CVResponse)
async def compile_cv(req: CompileRequest, current_user: User = Depends(get_current_user)):
    try:
        compiler = CVCompiler()
        file_id = str(uuid.uuid4())[:8]
        pdf_path = os.path.join("output", "cvs", f"cv_{file_id}.pdf")
        
        pdf_file, logs = compiler.compile_latex_to_pdf(req.latex_code, output_path=pdf_path)
        
        return CVResponse(latex_code=req.latex_code, pdf_url=f"/files/cv_{file_id}.pdf", logs=logs)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/files/{filename}")
async def get_file(filename: str):
    path = os.path.join("output", "cvs", filename)
    if os.path.exists(path):
        return FileResponse(path)
    raise HTTPException(404, "File not found")

@app.get("/")
async def read_index():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
