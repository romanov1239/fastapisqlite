from typing import Optional, List, Dict, Annotated

from fastapi import FastAPI, HTTPException, Path, Query, Body, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel

from models import Base, User, Post
from database import engine, session_local
from schemas import UserCreate, User as DbUser, PostCreate, PostResponse

app = FastAPI()

origins = [
    'http://localhost:8083',
    'http://127.0.0.1:8083',
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

Base.metadata.create_all(bind=engine)


def get_db():
    db = session_local()
    try:
        yield db
    finally:
        db.close()


# Модель для авторизации
class UserLogin(BaseModel):
    name: str

    class Config:
        from_attributes = True  # Вместо orm_mode = True


@app.post('/users/', response_model=DbUser)
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = User(name=user.name, age=user.age)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@app.post('/login/')
async def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.name == user.name).first()
    if not db_user:
        raise HTTPException(status_code=404, detail='User not found')
    return {
        "message": "Login successful",
        "user_id": db_user.id,
        "name": db_user.name,
        "age": db_user.age
    }


@app.post('/posts/', response_model=PostResponse)
async def create_post(post: PostCreate, db: Session = Depends(get_db)) -> PostResponse:
    db_user = db.query(User).filter(User.id == post.author_id).first()
    if db_user is None:
        raise HTTPException(status_code=404, detail='User not found')

    db_post = Post(title=post.title, body=post.body, author_id=post.author_id)
    db.add(db_post)
    db.commit()
    db.refresh(db_post)
    return db_post


@app.get('/posts/', response_model=List[PostResponse])
async def posts(db: Session = Depends(get_db)):
    return db.query(Post).all()


@app.post('/items/add', response_model=PostResponse)
async def add_item(post: PostCreate, db: Session = Depends(get_db)):
    db_post = Post(title=post.title, body=post.body, author_id=post.author_id)
    db.add(db_post)
    db.commit()
    db.refresh(db_post)
    return db_post

@app.post('/user/add', response_model=DbUser)
async def user_add(
        user: Annotated[
            UserCreate,
            Body(..., examples={
                'example': {
                    'summary': 'Пример пользователя',
                    'value': {
                        'name': 'user name',
                        'age': 1
                    }
                }
            })
        ],
        db: Session = Depends(get_db)
) -> DbUser:
    db_user = User(name=user.name, age=user.age)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@app.get('/items', response_model=List[PostResponse])
async def get_items(db: Session = Depends(get_db)):
    posts = db.query(Post).all()
    return posts


@app.get('/items/{id}', response_model=PostResponse)
async def get_item(
        id: Annotated[int, Path(..., title='id posta', ge=1, lt=100)],
        db: Session = Depends(get_db)
):
    post = db.query(Post).filter(Post.id == id).first()
    if not post:
        raise HTTPException(status_code=404, detail='not found')
    return post


@app.get('/search', response_model=Dict[str, Optional[PostResponse]])
async def search(
        post_id: Annotated[
            Optional[int],
            Query(title='search for', ge=1, le=50)
        ],
        db: Session = Depends(get_db)
):
    if post_id:
        post = db.query(Post).filter(Post.id == post_id).first()
        if not post:
            raise HTTPException(status_code=404, detail='not found')
        return {"data": post}
    else:
        return {"data": None}