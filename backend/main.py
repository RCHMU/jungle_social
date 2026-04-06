from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from . import models, database, auth
from .database import engine, get_db
import os, shutil
from datetime import datetime
from jose import jwt

# Create tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI()

# Mount static folders
app.mount("/static", StaticFiles(directory="frontend"), name="static")
app.mount("/uploads/", StaticFiles(directory="uploads"), name="uploads")

# ---------- Frontend Pages ----------
@app.get("/")
def serve_login():
    return FileResponse("frontend/login.html")

@app.get("/home")
def serve_home():
    return FileResponse("frontend/index.html")

@app.get("/search-page")
def serve_search():
    return FileResponse("frontend/search.html")

@app.get("/profile-page")
def serve_profile():
    return FileResponse("frontend/profile.html")

# ---------- Authentication ----------
@app.post("/api/register")
async def register(
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    existing = db.query(models.User).filter(
        (models.User.email == email) | (models.User.username == username)
    ).first()
    if existing:
        raise HTTPException(400, "Username or email already exists")
    
    hashed = auth.get_password_hash(password)
    new_user = models.User(username=username, email=email, hashed_password=hashed)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    token = auth.create_access_token(data={"sub": new_user.username})
    return {"access_token": token, "token_type": "bearer", "user_id": new_user.id, "username": new_user.username}

@app.post("/api/login")
async def login(
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = db.query(models.User).filter(models.User.username == username).first()
    if not user or not auth.verify_password(password, user.hashed_password):
        raise HTTPException(401, "Invalid username or password")
    
    token = auth.create_access_token(data={"sub": user.username})
    return {"access_token": token, "token_type": "bearer", "user_id": user.id, "username": user.username}

# Helper to get current user
from fastapi import Header


def get_current_user(authorization: str = Header(None), db: Session = Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Not authenticated")
    token = authorization.split(" ")[1]
    try:
        payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        username = payload.get("sub")
        if not username:
            raise HTTPException(401)
        user = db.query(models.User).filter(models.User.username == username).first()
        if not user:
            raise HTTPException(401)
        return user
    except:
        raise HTTPException(401)

# ---------- Upload ----------
import re

@app.post("/api/upload")
async def upload_media(
    file: UploadFile = File(...),
    media_type: str = Form(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Clean filename: remove spaces & special chars
    original_filename = file.filename
    clean_name = re.sub(r'[^a-zA-Z0-9\.\-_]', '_', original_filename)
    user_folder = f"uploads/{current_user.id}"
    os.makedirs(user_folder, exist_ok=True)
    
    file_path = f"{user_folder}/{clean_name}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Store relative path with leading slash
    db_path = f"/{file_path}"  # e.g., /uploads/1/clean_name.jpg
    media = models.Media(
        user_id=current_user.id,
        file_path=db_path,
        media_type=media_type
    )
    db.add(media)
    db.commit()
    return {"message": "Uploaded successfully", "media_id": media.id}
    
@app.get("/api/my-media")
def get_my_media(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    media = db.query(models.Media).filter(models.Media.user_id == current_user.id).all()
    return [{"id": m.id, "file_path": m.file_path, "media_type": m.media_type} for m in media]

@app.delete("/api/media/{media_id}")
def delete_media(media_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    media = db.query(models.Media).filter(models.Media.id == media_id).first()
    if not media:
        raise HTTPException(404, "Media not found")
    if media.user_id != current_user.id:
        raise HTTPException(403, "Not your media")
    if os.path.exists(media.file_path):
        os.remove(media.file_path)
    db.delete(media)
    db.commit()
    return {"message": "Deleted"}

# ---------- Search ----------
@app.get("/api/search-users")
def search_users(q: str = Query(...), db: Session = Depends(get_db)):
    users = db.query(models.User).filter(models.User.username.ilike(f"%{q}%")).limit(10).all()
    return [{"id": u.id, "username": u.username} for u in users]

@app.get("/api/user-media/{user_id}")
def get_user_media(user_id: int, db: Session = Depends(get_db)):
    media = db.query(models.Media).filter(models.Media.user_id == user_id).all()
    return [{"id": m.id, "file_path": m.file_path, "media_type": m.media_type} for m in media]

# ---------- Download ----------
@app.get("/api/download/{media_id}")
def download_media(media_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    media = db.query(models.Media).filter(models.Media.id == media_id).first()
    if not media:
        raise HTTPException(404)
    return FileResponse(media.file_path, filename=os.path.basename(media.file_path))