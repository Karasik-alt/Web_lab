from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from passlib.context import CryptContext
import jwt
from datetime import datetime, timedelta
import time

from app.database import engine, Base, SessionLocal
from app.repository import (UserRepository, HamsterRepository, HamsterService,
                            HamsterAlreadyExists, HamsterNotFound, UserAlreadyExists)
from app.schemas import HamsterBase, HamsterResponse, UserCreate, UserResponse, Token
from app.models import User

for i in range(10):
    try:
        Base.metadata.create_all(bind=engine)
        break
    except Exception:
        time.sleep(2)

app = FastAPI(title="Hamster API - Auth Lab 6")

# Настройки безопасности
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


def get_service(db: Session = Depends(get_db)):
    return HamsterService(HamsterRepository(db))

# Dependency: получаем текущего пользователя по токену


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = UserRepository(db).get_by_username(username)
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

# --- РОУТЫ АУТЕНТИФИКАЦИИ ---


@app.post("/register", response_model=UserResponse)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    repo = UserRepository(db)
    if repo.get_by_username(user_data.username):
        raise HTTPException(status_code=400, detail="Username already exists")

    hashed_pw = pwd_context.hash(user_data.password)
    user = User(username=user_data.username, hashed_password=hashed_pw)
    return repo.create(user)


@app.post("/token", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = UserRepository(db).get_by_username(form_data.username)
    if not user or not pwd_context.verify(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=400, detail="Incorrect username or password")

    # Создаем JWT токен на 30 минут
    expire = datetime.utcnow() + timedelta(minutes=30)
    token = jwt.encode({"sub": user.username, "exp": expire},
                       SECRET_KEY, algorithm=ALGORITHM)
    return {"access_token": token, "token_type": "bearer"}


@app.get("/users/me", response_model=UserResponse)
def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user

# --- РОУТЫ ХОМЯЧКОВ (ЗАЩИЩЕННЫЕ) ---


@app.get("/hamsters", response_model=list[HamsterResponse])
def get_hamsters(service: HamsterService = Depends(get_service), current_user: User = Depends(get_current_user)):
    return service.get_all(current_user.id)


@app.post("/hamsters", response_model=HamsterResponse, status_code=201)
def create_hamster(data: HamsterBase, service: HamsterService = Depends(get_service), current_user: User = Depends(get_current_user)):
    try:
        return service.create(data, current_user.id)
    except HamsterAlreadyExists:
        raise HTTPException(
            status_code=400, detail="У вас уже есть хомячок с таким именем")


@app.delete("/hamsters/{id}", status_code=204)
def delete_hamster(id: int, service: HamsterService = Depends(get_service), current_user: User = Depends(get_current_user)):
    try:
        service.delete(id, current_user.id)
    except HamsterNotFound:
        raise HTTPException(
            status_code=404, detail="Хомячок не найден (или он не ваш)")

# --- HTML Интерфейс (С картинкой) ---


@app.get("/homik.jpg")
def get_bg(): return FileResponse("homik.jpg")


@app.get("/", response_class=HTMLResponse)
def index():
    html = """
    <html>
        <head>
            <title>Хомячки - Авторизация</title>
            <style>
                body { font-family: Arial; margin: 40px; background-image: url('/homik.jpg'); background-size: cover; background-attachment: fixed; }
                .content { background: rgba(255, 255, 255, 0.95); padding: 20px; border-radius: 10px; display: inline-block; width: 400px;}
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
                <h2>Мои хомячки</h2>
                <button onclick="logout()" style="width:auto; background:#ffcccc;">Выйти</button>
                <table>
                    <thead><tr><th>ID</th><th>Имя</th><th>Вес</th><th></th></tr></thead>
                    <tbody id="hamster-list"></tbody>
                </table>
                <h3>Добавить</h3>
                <input type="text" id="h_name" placeholder="Имя">
                <input type="number" id="h_weight" placeholder="Вес">
                <button onclick="addHamster()">Добавить</button>
            </div>

            <script>
                const token = localStorage.getItem('token');
                if (token) showApp(); else showAuth();

                function showAuth() {
                    document.getElementById('auth-block').style.display = 'block';
                    document.getElementById('app-block').style.display = 'none';
                }

                async function showApp() {
                    document.getElementById('auth-block').style.display = 'none';
                    document.getElementById('app-block').style.display = 'block';
                    loadHamsters();
                }

                async function login() {
                    const formData = new URLSearchParams();
                    formData.append('username', document.getElementById('username').value);
                    formData.append('password', document.getElementById('password').value);

                    const res = await fetch('/token', { method: 'POST', body: formData });
                    if (res.ok) {
                        const data = await res.json();
                        localStorage.setItem('token', data.access_token);
                        showApp();
                    } else {
                        document.getElementById('msg').innerText = "Неверный логин или пароль";
                    }
                }

                async function register() {
                    const res = await fetch('/register', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            username: document.getElementById('username').value,
                            password: document.getElementById('password').value
                        })
                    });
                    if (res.ok) alert("Успех! Теперь войдите.");
                    else alert("Ошибка: Логин занят или короткий пароль");
                }

                function logout() {
                    localStorage.removeItem('token');
                    showAuth();
                }

                async function loadHamsters() {
                    const res = await fetch('/hamsters', { headers: {'Authorization': 'Bearer ' + localStorage.getItem('token')} });
                    if (res.ok) {
                        const hamsters = await res.json();
                        const tbody = document.getElementById('hamster-list');
                        tbody.innerHTML = hamsters.map(h => `
                            <tr>
                                <td>${h.id}</td><td>${h.name}</td><td>${h.weight}г</td>
                                <td><button onclick="delHamster(${h.id})" style="width:auto;">X</button></td>
                            </tr>
                        `).join('');
                    }
                }

                async function addHamster() {
                    const res = await fetch('/hamsters', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'Authorization': 'Bearer ' + localStorage.getItem('token')
                        },
                        body: JSON.stringify({
                            name: document.getElementById('h_name').value,
                            weight: parseInt(document.getElementById('h_weight').value)
                        })
                    });
                    if (res.ok) loadHamsters();
                    else {
                        const err = await res.json();
                        alert(err.detail || "Ошибка добавления");
                    }
                }

                async function delHamster(id) {
                    await fetch('/hamsters/' + id, { 
                        method: 'DELETE',
                        headers: {'Authorization': 'Bearer ' + localStorage.getItem('token')}
                    });
                    loadHamsters();
                }
            </script>
        </body>
    </html>
    """
    return html
