from sqlalchemy.orm import Session
from . import models, auth

def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()

def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()

def create_user(db: Session, username: str, email: str, password: str):
    hashed = auth.get_password_hash(password)
    user = models.User(username=username, email=email, hashed_password=hashed)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

def get_user_media(db: Session, user_id: int):
    return db.query(models.Media).filter(models.Media.user_id == user_id).all()

def create_media(db: Session, user_id: int, file_path: str, media_type: str):
    media = models.Media(user_id=user_id, file_path=file_path, media_type=media_type)
    db.add(media)
    db.commit()
    db.refresh(media)
    return media

def delete_media(db: Session, media_id: int, user_id: int):
    media = db.query(models.Media).filter(models.Media.id == media_id, models.Media.user_id == user_id).first()
    if media:
        db.delete(media)
        db.commit()
        return True
    return False