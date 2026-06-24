from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel

from database import engine, SessionLocal, Base
import models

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

@app.post("/tasks", response_model=TaskOut)
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    new_task = models.Task(title=task.title, is_done = task.is_done)
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task

@app.get("/")
def read_root():
    return {"message": "Hello, FastAPI"}


@app.get("/tasks", response_model=list[TaskOut])
def get_tasks(db: Session = Depends(get_db)):
    return db.query(models.Task).all()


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