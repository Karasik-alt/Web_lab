from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

app = FastAPI(docs_url=None, redoc_url=None)

hamsters_db = [
    {"id": 1, "name": "Пушистик", "weight": 120},
    {"id": 2, "name": "Снежок", "weight": 110}
]


@app.get("/", response_class=HTMLResponse)
def index():
    rows = "".join(
        [f"<tr><td>{h['id']}</td><td>{h['name']}</td><td>{h['weight']}г</td></tr>" for h in hamsters_db])

    html = f"""
    <html>
        <head>
            <title>Хомячки</title>
            <style>
                body {{ font-family: Arial; margin: 40px; }}
                table {{ border-collapse: collapse; width: 300px; margin-bottom: 20px; }}
                th, td {{ border: 1px solid black; padding: 5px; text-align: left; }}
                input, button {{ padding: 5px; margin-top: 5px; }}
            </style>
        </head>
        <body>
            <h2>Список хомячков</h2>
            <table>
                <tr><th>ID</th><th>Имя</th><th>Вес</th></tr>
                {rows}
            </table>
            
            <h3>Добавить хомячка</h3>
            <input type="text" id="name" placeholder="Имя">
            <input type="number" id="weight" placeholder="Вес">
            <button onclick="addHamster()">Добавить</button>

            <script>
                function addHamster() {{
                    const name = document.getElementById('name').value;
                    const weight = document.getElementById('weight').value;
                    fetch('/hamsters', {{
                        method: 'POST',
                        headers: {{'Content-Type': 'application/json'}},
                        body: JSON.stringify({{name: name, weight: weight}})
                    }}).then(() => location.reload());
                }}
            </script>
        </body>
    </html>
    """
    return html


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/echo")
async def echo(request: Request):
    return {"method": request.method, "headers": dict(request.headers)}


@app.get("/hamsters")
def get_hamsters():
    return hamsters_db


@app.post("/hamsters")
async def add_hamster(request: Request):
    data = await request.json()
    new_id = len(hamsters_db) + 1
    hamster = {
        "id": new_id,
        "name": data.get("name", "Без имени"),
        "weight": data.get("weight", 0)
    }
    hamsters_db.append(hamster)
    return hamster
