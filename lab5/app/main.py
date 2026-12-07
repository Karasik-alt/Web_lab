from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from sqlalchemy.orm import Session
import time

from app.database import engine, Base, SessionLocal
from app.repository import HamsterRepository, HamsterService, HamsterAlreadyExists, HamsterNotFound
from app.schemas import HamsterBase, HamsterResponse

# Ждем базу при старте
for i in range(10):
    try:
        Base.metadata.create_all(bind=engine)
        break
    except Exception:
        time.sleep(2)

app = FastAPI(title="Hamster API - Clean Architecture")

# Dependency Injection


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_service(db: Session = Depends(get_db)):
    repo = HamsterRepository(db)
    return HamsterService(repo)

# Раздача картинки


@app.get("/homik.jpg")
def get_bg():
    return FileResponse("homik.jpg")

# --- ROUTERS (Handlers) ---


@app.get("/", response_class=HTMLResponse)
def index(service: HamsterService = Depends(get_service)):
    hamsters = service.get_all()

    rows = "".join(
        [f"<tr><td>{h.id}</td><td>{h.name}</td><td>{h.weight}г</td><td><button onclick='delHamster({h.id})'>Удалить</button></td></tr>" for h in hamsters])

    html = f"""
    <html>
        <head>
            <title>Хомячки</title>
            <style>
                body {{ font-family: Arial; margin: 40px; background-image: url('/homik.jpg'); background-size: cover; background-attachment: fixed; }}
                .content {{ background: rgba(255, 255, 255, 0.9); padding: 20px; border-radius: 10px; display: inline-block; }}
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
                <input type="text" id="name" placeholder="Имя">
                <input type="number" id="weight" placeholder="Вес">
                <button onclick="addHamster()">Добавить</button>
            </div>
            <script>
                async function addHamster() {{
                    const res = await fetch('/hamsters', {{
                        method: 'POST',
                        headers: {{'Content-Type': 'application/json'}},
                        body: JSON.stringify({{
                            name: document.getElementById('name').value,
                            weight: parseInt(document.getElementById('weight').value)
                        }})
                    }});
                    if (!res.ok) {{
                        const err = await res.json();
                        alert("Ошибка: " + (err.detail || "Проверьте данные"));
                    }} else location.reload();
                }}
                async function delHamster(id) {{
                    await fetch('/hamsters/' + id, {{ method: 'DELETE' }});
                    location.reload();
                }}
            </script>
        </body>
    </html>
    """
    return html


@app.get("/hamsters", response_model=list[HamsterResponse])
def get_hamsters(service: HamsterService = Depends(get_service)):
    return service.get_all()


@app.post("/hamsters", response_model=HamsterResponse, status_code=201)
def create_hamster(data: HamsterBase, service: HamsterService = Depends(get_service)):
    try:
        return service.create(data)
    except HamsterAlreadyExists:
        raise HTTPException(
            status_code=400, detail="Хомячок с таким именем уже существует")


@app.delete("/hamsters/{id}", status_code=204)
def delete_hamster(id: int, service: HamsterService = Depends(get_service)):
    try:
        service.delete(id)
    except HamsterNotFound:
        raise HTTPException(status_code=404, detail="Хомячок не найден")
