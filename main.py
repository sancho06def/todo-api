from fastapi import FastAPI, Depends, HTTPException
from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from auth import hash_password,verify_password,create_access_token,verify_token
from database import engine, SessionLocal, Base
import models
from fastapi.security import OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# Создаёт таблицы в БД, если их ещё нет
Base.metadata.create_all(bind=engine)

app = FastAPI()

# Функция-зависимость: создаёт сессию для каждого запроса и закрывает её после
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class TaskCreate(BaseModel):
    title: str
    is_done: bool = False


class TaskOut(BaseModel):
    id: int
    title: str
    is_done: bool

    class Config:
        from_attributes = True

class UserCreate(BaseModel):
    username: str
    email: str
    password: str

class UserOut(BaseModel):
    id: int
    username: str
    email: str

    class Config:
        from_attributes = True

class LoginData(BaseModel):
    username: str
    password: str

@app.post("/login")
def login(data: LoginData, db:Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == data.username).first()
    if not user or not verify_password(data.password, user.password):
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    token = create_access_token({"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}


@app.post("/tasks", response_model=TaskOut)
def create_task(task: TaskCreate, token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    username = verify_token(token)
    if not username:
        raise HTTPException(status_code=401, detail="Неверный токен")
    
    user = db.query(models.User).filter(models.User.username == username).first()
    
    new_task = models.Task(title=task.title, is_done=task.is_done, user_id=user.id)
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task


@app.get("/")
def read_root():
    return {"message": "Hello, FastAPI"}

@app.get("/tasks", response_model=list[TaskOut])
def get_tasks(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    username = verify_token(token)
    if not username:
        raise HTTPException(status_code=401, detail="Неверный токен")
    
    user = db.query(models.User).filter(models.User.username == username).first()
    return db.query(models.Task).filter(models.Task.user_id == user.id).all()

@app.get("/tasks/{task_id}")
def get_task(task_id: int, db:Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    return task

@app.delete("/tasks/{task_id}")
def del_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    db.delete(task)
    db.commit
    return {"Удаленно"}

@app.put("/task/{task_id}")
def update_task(task_id: int, db:Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    task.is_done = True
    db.commit()
    db.refresh(task)
    return {"message": "обновлен"}


@app.post("/register", response_model=UserOut)
def register(user: UserCreate, db: Session = Depends(get_db)):
    hashed = hash_password(user.password)
    new_user = models.User(
        username=user.username,
        email=user.email,
        password=hashed
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.get("/me", response_model=UserOut)
def get_me(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    username = verify_token(token)
    if not username:
        raise HTTPException(status_code=401, detail="Неверный токен")
    user = db.query(models.User).filter(models.User.username == username).first()
    return user

# @app.get("/task/{task_id}")
# def get_task(task_id: int, db: Session = Depends(get_db)):
#     task = db.query(models.task).filter(models.task.id == task_id).first()
#     return task


# @app.delete("/tasks/{task_id}")
# def delete_task(task_id: int, db: Session = Depends(get_db)):
#     task = db.query(models.task).filter(models.task.id == task_id).first()
#     db.delete(task)
#     db.commit()
#     return

# @app.post("/tasks", response_model=TaskOut)
# def create_task(task: TaskCreate, db: Session = Depends(get_db)):
#     new_task = models.Task(title=task.title, is_done=task.is_done)
#     db.add(new_task)
#     db.commit()
#     db.refresh(new_task)
#     return new_task

# @app.put("/tasks/{task_id}", response_model = TaskOut)
# def change_task(task_id: int, db: Session = Depends(get_db)):
#     task = db.query(models.Task).filter(models.Task.id == task_id).first()
#     task.is_done = True
#     db.commit()
#     db.refresh(task)
#     return task