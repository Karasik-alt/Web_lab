from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker
import os
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

DB_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg://hamster:hamster@localhost:5432/hamsters")
engine = create_engine(DB_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class HamsterDB(Base):
    __tablename__ = "hamsters"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)  # Уникальное имя
    weight = Column(Integer)


Base.metadata.create_all(bind=engine)

# ВАЛИДАЦИЯ: имя от 2 до 20 символов, вес от 10 до 1000 грамм


class HamsterSchema(BaseModel):
    name: str = Field(..., min_length=2, max_length=20,
                      description="Имя хомячка")
    weight: int = Field(..., gt=10, lt=1000, description="Вес в граммах")


app = FastAPI(title="Hamster API Lab 3")


@app.get("/homik.jpg")
def get_bg():
    return FileResponse("homik.jpg")
# Обработчик ошибок валидации (4xx)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning(f"Ошибка валидации данных: {exc.errors()}")
    return JSONResponse(
        status_code=422,
        content={"error": "Ошибка формата данных", "details": exc.errors()}
    )

# Обработчик всех остальных ошибок сервера (5xx)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Критическая ошибка: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"error": "Внутренняя ошибка сервера",
                 "message": "Попробуйте позже"}
    )


@app.get("/", response_class=HTMLResponse)
def index():
    db = SessionLocal()
    hamsters = db.query(HamsterDB).all()
    db.close()

    rows = "".join(
        [f"<tr><td>{h.id}</td><td>{h.name}</td><td>{h.weight}г</td><td><button onclick='delHamster({h.id})'>Удалить</button></td></tr>" for h in hamsters])

    html = f"""
    <html>
        <head>
            <title>Хомячки</title>
            <style>
                body {{ 
                    font-family: Arial; 
                    margin: 40px; 
                    background-image: url('/homik.jpg'); 
                    background-size: cover;
                    background-attachment: fixed;
                }}
                .content {{
                    background: rgba(255, 255, 255, 0.9);
                    padding: 20px;
                    border-radius: 10px;
                    display: inline-block;
                }}
                table {{ border-collapse: collapse; width: 400px; margin-bottom: 20px; }}
                th, td {{ border: 1px solid black; padding: 5px; text-align: left; }}
                input, button {{ padding: 5px; margin-top: 5px; }}
            </style>
        </head>
        <body>
            <div class="content">
                <h2>Список хомячков</h2>
                <table>
                    <tr><th>ID</th><th>Имя</th><th>Вес</th><th>Действие</th></tr>
                    {rows}
                </table>
                
                <h3>Добавить хомячка</h3>
                <input type="text" id="name" placeholder="Имя (2-20 симв.)">
                <input type="number" id="weight" placeholder="Вес (11-999г)">
                <button onclick="addHamster()">Добавить</button>
            </div>

            <script>
                async function addHamster() {{
                    const name = document.getElementById('name').value;
                    const weight = parseInt(document.getElementById('weight').value);
                    
                    const response = await fetch('/hamsters', {{
                        method: 'POST',
                        headers: {{'Content-Type': 'application/json'}},
                        body: JSON.stringify({{name: name, weight: weight}})
                    }});

                    if (!response.ok) {{
                        const err = await response.json();
                        // Вывод понятной ошибки пользователю
                        let msg = err.detail || err.error || "Неизвестная ошибка";
                        if (err.details) msg = "Проверьте имя и вес!";
                        alert("Ошибка: " + msg);
                    }} else {{
                        location.reload();
                    }}
                }}
                
                async function delHamster(id) {{
                    const response = await fetch('/hamsters/' + id, {{ method: 'DELETE' }});
                    if (response.ok) location.reload();
                    else alert("Не удалось удалить");
                }}
            </script>
        </body>
    </html>
    """
    return html


@app.get("/hamsters")
def get_hamsters():
    db = SessionLocal()
    hamsters = db.query(HamsterDB).all()
    db.close()
    return hamsters


@app.post("/hamsters", status_code=201)
def create_hamster(data: HamsterSchema):
    db = SessionLocal()

    # БИЗНЕС-ПРАВИЛО: имя должно быть уникальным
    existing = db.query(HamsterDB).filter(HamsterDB.name == data.name).first()
    if existing:
        db.close()
        logger.warning(f"Попытка добавить дубликат имени: {data.name}")
        raise HTTPException(
            status_code=400, detail="Хомячок с таким именем уже существует")

    h = HamsterDB(name=data.name, weight=data.weight)
    db.add(h)
    db.commit()
    db.refresh(h)
    db.close()
    logger.info(f"Добавлен хомячок: {h.name}")
    return h


@app.delete("/hamsters/{id}", status_code=204)
def delete_hamster(id: int):
    db = SessionLocal()
    h = db.query(HamsterDB).filter(HamsterDB.id == id).first()
    if not h:
        db.close()
        raise HTTPException(status_code=404, detail="Хомячок не найден")

    db.delete(h)
    db.commit()
    db.close()
    logger.info(f"Удален хомячок с ID: {id}")
    return None
