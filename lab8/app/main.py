from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from passlib.context import CryptContext
import jwt
from datetime import datetime, timedelta
import time

from app.database import engine, Base, SessionLocal
from app.repository import (UserRepository, HamsterService, CageRepository,
                            HamsterAlreadyExists, HamsterNotFound, CageNotFound, CageIsFull)
from app.schemas import HamsterBase, HamsterResponse, UserCreate, UserResponse, Token, CageCreate, CageResponse
from app.models import User

for i in range(10):
    try:
        Base.metadata.create_all(bind=engine)
        break
    except Exception:
        time.sleep(2)

app = FastAPI(title="Hamster API - Transactions Lab 7")

app.add_middleware(
    CORSMiddleware,
    # В реальном проекте здесь пишут домен (например, https://mysite.com)
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SECRET_KEY = "super_secret_student_key"
ALGORITHM = "HS256"
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = UserRepository(db).get_by_username(username)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


@app.post("/register", response_model=UserResponse)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    repo = UserRepository(db)
    if repo.get_by_username(user_data.username):
        raise HTTPException(status_code=400, detail="Username exists")
    return repo.create(User(username=user_data.username, hashed_password=pwd_context.hash(user_data.password)))


@app.post("/token", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = UserRepository(db).get_by_username(form_data.username)
    if not user or not pwd_context.verify(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=400, detail="Incorrect username or password")
    token = jwt.encode({"sub": user.username, "exp": datetime.utcnow(
    ) + timedelta(minutes=30)}, SECRET_KEY, algorithm=ALGORITHM)
    return {"access_token": token, "token_type": "bearer"}

# --- ХОМЯЧКИ ---


@app.get("/hamsters", response_model=list[HamsterResponse])
def get_hamsters(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return HamsterService(db).get_all(current_user.id)


@app.post("/hamsters", response_model=HamsterResponse, status_code=201)
def create_hamster(data: HamsterBase, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        return HamsterService(db).create(data, current_user.id)
    except HamsterAlreadyExists:
        raise HTTPException(status_code=400, detail="Имя занято")

# --- КЛЕТКИ И ТРАНЗАКЦИИ ---


@app.post("/cages", response_model=CageResponse, status_code=201)
def create_cage(data: CageCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return CageRepository(db).create(data, current_user.id)


@app.get("/cages", response_model=list[CageResponse])
def get_cages(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Если бы мы использовали обычный lazy load (cage.hamsters), это вызвало бы N+1.
    # Мы используем selectinload внутри репозитория.
    return CageRepository(db).get_all_with_hamsters(current_user.id)


@app.post("/hamsters/{hamster_id}/move/{cage_id}", response_model=HamsterResponse)
def move_hamster(hamster_id: int, cage_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        return HamsterService(db).move_to_cage(hamster_id, cage_id, current_user.id)
    except CageIsFull:
        raise HTTPException(
            status_code=400, detail="Клетка переполнена! (Транзакция отменена)")
    except (CageNotFound, HamsterNotFound):
        raise HTTPException(
            status_code=404, detail="Клетка или хомяк не найдены")


@app.get("/", response_class=HTMLResponse)
def index():
    html = """
    <html>
        <head>
            <title>Хомячки - Транзакции</title>
            <style>
                body { font-family: Arial; margin: 40px; background-image: url('/static/homik.jpg'); background-size: cover; background-attachment: fixed; }
                .content { background: rgba(255, 255, 255, 0.95); padding: 20px; border-radius: 10px; display: inline-block; width: 500px; margin-bottom: 20px;}
                input, button { padding: 8px; margin: 5px 0; width: 100%; box-sizing: border-box; }
                table { border-collapse: collapse; width: 100%; margin-top: 10px;}
                th, td { border: 1px solid black; padding: 5px; text-align: left; }
            </style>
        </head>
        <body>
            <div class="content" id="auth-block">
                <h2>Вход в систему</h2>
                <input type="text" id="username" placeholder="Логин">
                <input type="password" id="password" placeholder="Пароль">
                <button onclick="login()">Войти</button>
                <button onclick="register()">Зарегистрироваться</button>
                <p id="msg" style="color:red;"></p>
            </div>

            <div class="content" id="app-block" style="display:none;">
                <h2>Управление</h2>
                <button onclick="logout()" style="width:auto; background:#ffcccc;">Выйти</button>
                
                <h3>Создать клетку</h3>
                <input type="text" id="c_name" placeholder="Название клетки">
                <input type="number" id="c_cap" placeholder="Вместимость (хомяков)">
                <button onclick="createCage()">Создать</button>

                <h3>Список клеток</h3>
                <div id="cages-list"></div>

                <h3>Добавить хомячка</h3>
                <input type="text" id="h_name" placeholder="Имя">
                <input type="number" id="h_weight" placeholder="Вес">
                <button onclick="addHamster()">Добавить</button>
                <div id="hamsters-list"></div>
            </div>

            <script>
                const token = localStorage.getItem('token');
                if (token) showApp(); else showAuth();

                function showAuth() {
                    document.getElementById('auth-block').style.display = 'block';
                    document.getElementById('app-block').style.display = 'none';
                }
                function showApp() {
                    document.getElementById('auth-block').style.display = 'none';
                    document.getElementById('app-block').style.display = 'block';
                    loadData();
                }
                async function login() {
                    const formData = new URLSearchParams();
                    formData.append('username', document.getElementById('username').value);
                    formData.append('password', document.getElementById('password').value);
                    const res = await fetch('/token', { method: 'POST', body: formData });
                    if (res.ok) { localStorage.setItem('token', (await res.json()).access_token); showApp(); }
                    else { document.getElementById('msg').innerText = "Ошибка входа"; }
                }
                async function register() {
                    await fetch('/register', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({username: document.getElementById('username').value, password: document.getElementById('password').value}) });
                    alert("Готово, теперь войдите");
                }
                function logout() { localStorage.removeItem('token'); showAuth(); }

                async function loadData() {
                    // Загрузка клеток
                    const resC = await fetch('/cages', { headers: {'Authorization': 'Bearer ' + token} });
                    const cages = await resC.json();
                    document.getElementById('cages-list').innerHTML = cages.map(c => `
                        <div style="border:1px solid #ccc; padding:5px; margin-bottom:5px;">
                            <b>${c.name}</b> (Вместимость: ${c.capacity})<br>
                            Внутри: ${c.hamsters.map(h => h.name).join(', ') || 'Пусто'}
                        </div>
                    `).join('');

                    // Загрузка свободных хомяков
                    const resH = await fetch('/hamsters', { headers: {'Authorization': 'Bearer ' + token} });
                    const hamsters = await resH.json();
                    document.getElementById('hamsters-list').innerHTML = hamsters.map(h => `
                        <div style="border:1px solid #ccc; padding:5px; margin-bottom:5px;">
                            ${h.name} (${h.weight}г) - ${h.cage_id ? 'В клетке' : 'Свободен'} 
                            <select id="move-${h.id}" onchange="moveHamster(${h.id}, this.value)">
                                <option value="">-- Пересадить --</option>
                                ${cages.map(c => `<option value="${c.id}">${c.name}</option>`).join('')}
                            </select>
                        </div>
                    `).join('');
                }

                async function createCage() {
                    await fetch('/cages', { method: 'POST', headers: {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token}, body: JSON.stringify({name: document.getElementById('c_name').value, capacity: parseInt(document.getElementById('c_cap').value)})});
                    loadData();
                }

                async function addHamster() {
                    await fetch('/hamsters', { method: 'POST', headers: {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token}, body: JSON.stringify({name: document.getElementById('h_name').value, weight: parseInt(document.getElementById('h_weight').value)})});
                    loadData();
                }

                async function moveHamster(hid, cid) {
                    if (!cid) return;
                    const res = await fetch(`/hamsters/${hid}/move/${cid}`, { method: 'POST', headers: {'Authorization': 'Bearer ' + token} });
                    if (!res.ok) alert("Ошибка: " + (await res.json()).detail);
                    loadData();
                }
            </script>
        </body>
    </html>
    """
    return html
