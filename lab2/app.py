from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker
import os

DB_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg://hamster:hamster@localhost:5432/hamsters")
engine = create_engine(DB_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class HamsterDB(Base):
    __tablename__ = "hamsters"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    weight = Column(Integer)


# Просто создаем таблицы. Docker гарантирует, что база уже работает.
Base.metadata.create_all(bind=engine)


class HamsterSchema(BaseModel):
    name: str
    weight: int


app = FastAPI(title="Hamster CRUD API")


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
                body {{ font-family: Arial; margin: 40px; }}
                table {{ border-collapse: collapse; width: 400px; margin-bottom: 20px; }}
                th, td {{ border: 1px solid black; padding: 5px; text-align: left; }}
                input, button {{ padding: 5px; margin-top: 5px; }}
            </style>
        </head>
        <body>
            <h2>Список хомячков (PostgreSQL)</h2>
            <table>
                <tr><th>ID</th><th>Имя</th><th>Вес</th><th>Действие</th></tr>
                {rows}
            </table>
            
            <h3>Добавить хомячка</h3>
            <input type="text" id="name" placeholder="Имя">
            <input type="number" id="weight" placeholder="Вес">
            <button onclick="addHamster()">Добавить</button>

            <script>
                function addHamster() {{
                    fetch('/hamsters', {{
                        method: 'POST',
                        headers: {{'Content-Type': 'application/json'}},
                        body: JSON.stringify({{
                            name: document.getElementById('name').value,
                            weight: parseInt(document.getElementById('weight').value)
                        }})
                    }}).then(() => location.reload());
                }}
                function delHamster(id) {{
                    fetch('/hamsters/' + id, {{ method: 'DELETE' }})
                    .then(() => location.reload());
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


@app.get("/hamsters/{id}")
def get_hamster(id: int):
    db = SessionLocal()
    h = db.query(HamsterDB).filter(HamsterDB.id == id).first()
    db.close()
    if not h:
        raise HTTPException(status_code=404, detail="Hamster not found")
    return h


@app.post("/hamsters", status_code=201)
def create_hamster(data: HamsterSchema):
    db = SessionLocal()
    h = HamsterDB(name=data.name, weight=data.weight)
    db.add(h)
    db.commit()
    db.refresh(h)
    db.close()
    return h


@app.put("/hamsters/{id}")
def update_hamster(id: int, data: HamsterSchema):
    db = SessionLocal()
    h = db.query(HamsterDB).filter(HamsterDB.id == id).first()
    if not h:
        db.close()
        raise HTTPException(status_code=404, detail="Hamster not found")

    h.name = data.name
    h.weight = data.weight
    db.commit()
    db.refresh(h)
    db.close()
    return h


@app.delete("/hamsters/{id}", status_code=204)
def delete_hamster(id: int):
    db = SessionLocal()
    h = db.query(HamsterDB).filter(HamsterDB.id == id).first()
    if not h:
        db.close()
        raise HTTPException(status_code=404, detail="Hamster not found")

    db.delete(h)
    db.commit()
    db.close()
    return None
