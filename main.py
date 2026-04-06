import sqlite3
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import uvicorn
from typing import Optional

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# --- 1. БАЗА ДАННЫХ ---
def init_db():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT)')
    cursor.execute('CREATE TABLE IF NOT EXISTS news (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, content TEXT)')
    conn.commit()
    conn.close()

init_db()

# --- 2. РЕГИСТРАЦИЯ И ВХОД ---
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.post("/register")
async def register(request: Request, username: str = Form(...), password: str = Form(...), confirm_password: str = Form(...)):
    if password != confirm_password:
        return templates.TemplateResponse("register.html", {"request": request, "error": "Пароли не совпадают!"})
    try:
        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        conn.close()
        return RedirectResponse(url=f"/dashboard?username={username}", status_code=303)
    except sqlite3.IntegrityError:
        return templates.TemplateResponse("register.html", {"request": request, "error": "Пользователь уже существует!"})

@app.get("/login", response_class=HTMLResponse)
async def show_login(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password))
    user = cursor.fetchone()
    conn.close()
    if user:
        return RedirectResponse(url=f"/dashboard?username={username}", status_code=303)
    return templates.TemplateResponse("login.html", {"request": request, "error": "Неверный логин или пароль"})

# --- 3. ОБНОВЛЕННЫЕ ЛИЧНЫЕ ДАННЫЕ (С УВЕДОМЛЕНИЕМ) ---
@app.get("/user-info", response_class=HTMLResponse)
async def user_info(request: Request, username: str = "Пользователь", msg: Optional[str] = None):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("SELECT username, password FROM users WHERE username = ?", (username,))
    user_data = cursor.fetchone()
    conn.close()

    u_name, u_pass = (user_data[0], user_data[1]) if user_data else (username, "Не найден")

    return templates.TemplateResponse("user_info.html", {
        "request": request,
        "username": u_name,
        "password": u_pass,
        "success_msg": msg  # Передаем статус сообщения в шаблон
    })

@app.post("/update-password")
async def update_password(username: str = Form(...), new_password: str = Form(...)):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET password = ? WHERE username = ?", (new_password, username))
    conn.commit()
    conn.close()
    # Перенаправляем с параметром msg=success
    return RedirectResponse(url=f"/user-info?username={username}&msg=success", status_code=303)

# --- 4. ПРИВЕТСТВИЕ И НОВОСТИ ---
@app.get("/dashboard", response_class=HTMLResponse)
async def show_dashboard(request: Request, username: str = "Гость"):
    return templates.TemplateResponse("dashboard.html", {"request": request, "username": username})

@app.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request, search: Optional[str] = None):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    if search:
        cursor.execute("SELECT id, title, content FROM news WHERE title LIKE ? ORDER BY id DESC", (f'%{search}%',))
    else:
        cursor.execute("SELECT id, title, content FROM news ORDER BY id DESC")
    news_list = cursor.fetchall()
    conn.close()
    return templates.TemplateResponse("profile.html", {"request": request, "news_list": news_list, "search_query": search})

@app.post("/add-news")
async def save_news(title: str = Form(...), content: str = Form(...)):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO news (title, content) VALUES (?, ?)", (title, content))
    conn.commit()
    conn.close()
    return RedirectResponse(url="/profile", status_code=303)

@app.get("/add-news", response_class=HTMLResponse)
async def show_add_news(request: Request):
    return templates.TemplateResponse("add_news.html", {"request": request})

@app.post("/delete-news/{news_id}")
async def delete_news(news_id: int):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM news WHERE id = ?", (news_id,))
    conn.commit()
    conn.close()
    return RedirectResponse(url="/profile", status_code=303)

@app.get("/edit-news/{news_id}", response_class=HTMLResponse)
async def show_edit_news(request: Request, news_id: int):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, content FROM news WHERE id = ?", (news_id,))
    news_data = cursor.fetchone()
    conn.close()
    if news_data:
        news_dict = {"id": news_data[0], "title": news_data[1], "content": news_data[2]}
        return templates.TemplateResponse("edit_news.html", {"request": request, "news": news_dict})
    return RedirectResponse(url="/profile")

@app.post("/update-news/{news_id}")
async def update_news(news_id: int, title: str = Form(...), content: str = Form(...)):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE news SET title = ?, content = ? WHERE id = ?", (title, content, news_id))
    conn.commit()
    conn.close()
    return RedirectResponse(url="/profile", status_code=303)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001)



