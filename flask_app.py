
import json
import os
import uuid
from functools import wraps
from flask import Flask, render_template, request, redirect, session, jsonify

# Настройки проекта
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=BASE_DIR)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-this-secret-key")
DATA_FILE = os.path.join(BASE_DIR, "data.json")
SUPPORT_FILE = os.path.join(BASE_DIR, "support.json")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "SECRET_PASSWORD")

# Загрузка учебных материалов
def load_materials():
    if not os.path.exists(DATA_FILE):
        default_data = [
            {"id": 1, "subject": "Python", "title": "Шпаргалка по условиям и циклам", "desc": "Краткий разбор if, elif, else, for и while к зачёту.", "link": "https://pythonworld.ru"},
            {"id": 2, "subject": "Linux", "title": "Команды терминала Linux", "desc": "Шпаргалка по базовым командам.", "link": "https://timeweb.cloud"},
            {"id": 3, "subject": "Математика", "title": "Формулы по высшей математике", "desc": "Основные таблицы производных и интегралов.", "link": "https://mathprofi.ru"}
        ]
        save_materials(default_data)
        return default_data
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

# Сохранение учебных материалов
def save_materials(materials):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(materials, f, ensure_ascii=False, indent=4)

# Загрузка обращений техподдержки
def load_support():
    if not os.path.exists(SUPPORT_FILE):
        return []
    with open(SUPPORT_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

# Сохранение обращений техподдержки
def save_support(chats):
    with open(SUPPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(chats, f, ensure_ascii=False, indent=4)

# Проверка прав администратора
def admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect("/admin/login")
        return func(*args, **kwargs)
    return wrapper

# Получение уникального номера студента
def get_student_id():
    if "student_id" not in session:
        session["student_id"] = str(uuid.uuid4())
    return session["student_id"]

# Главная страница и поиск материалов
@app.route("/", methods=["GET", "POST"])
def index():
    materials = load_materials()
    error = None

    if request.method == "POST":
        if not session.get("is_admin"):
            return redirect("/admin/login")
        new_id = max([m["id"] for m in materials], default=0) + 1
        materials.append({
            "id": new_id,
            "subject": request.form["subject"],
            "title": request.form["title"],
            "desc": request.form["desc"],
            "link": request.form["link"]
        })
        save_materials(materials)
        return redirect("/")

    selected_subject = request.args.get("subject", "Все")
    search_query = request.args.get("q", "").strip().lower()
    filtered = [
        m for m in materials
        if (selected_subject == "Все" or m["subject"] == selected_subject)
        and (search_query in m["title"].lower() or search_query in m["desc"].lower())
    ]
    return render_template("index.html", materials=filtered, selected=selected_subject,
                           search=search_query, error=error,
                           is_admin=session.get("is_admin", False))

# Вход администратора
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = None
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["is_admin"] = True
            return redirect("/admin")
        error = "Неверный пароль!"
    return render_template("index.html", materials=[], selected="Все",
                           search="", error=error, login_page=True, is_admin=False)

# Выход администратора
@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect("/")

# Панель техподдержки
@app.route("/admin")
@admin_required
def admin_panel():
    return render_template("index.html", materials=load_materials(),
                           selected="Все", search="", is_admin=True,
                           admin_panel=True, chats=load_support())

# Отправка сообщения студентом
@app.route("/support/send", methods=["POST"])
def support_send():
    student_id = get_student_id()
    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()

    if not message or len(message) > 2000:
        return jsonify({"error": "Введите сообщение до 2000 символов"}), 400

    chats = load_support()
    chat = next((c for c in chats if c["student_id"] == student_id), None)

    if chat is None:
        chat = {"student_id": student_id, "messages": []}
        chats.append(chat)

    chat["messages"].append({"sender": "student", "text": message})
    save_support(chats)
    return jsonify({"success": True})

# Получение истории сообщений студента
@app.route("/support/messages")
def support_messages():
    student_id = get_student_id()
    chats = load_support()
    chat = next((c for c in chats if c["student_id"] == student_id), None)
    return jsonify(chat["messages"] if chat else [])

# Получение списка обращений администратором
@app.route("/admin/chats")
@admin_required
def admin_chats():
    return jsonify(load_support())

# Получение переписки конкретного студента
@app.route("/admin/chats/<student_id>")
@admin_required
def admin_chat_messages(student_id):
    chats = load_support()
    chat = next((c for c in chats if c["student_id"] == student_id), None)
    if chat is None:
        return jsonify({"error": "Обращение не найдено"}), 404
    return jsonify(chat["messages"])

# Ответ администратора
@app.route("/admin/reply", methods=["POST"])
@admin_required
def admin_reply():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id", "")
    message = data.get("message", "").strip()

    if not message or len(message) > 2000:
        return jsonify({"error": "Введите сообщение до 2000 символов"}), 400

    chats = load_support()
    chat = next((c for c in chats if c["student_id"] == student_id), None)

    if chat is None:
        return jsonify({"error": "Обращение не найдено"}), 404

    chat["messages"].append({"sender": "admin", "text": message})
    save_support(chats)
    return jsonify({"success": True})

# Удаление учебного материала
@app.route("/delete/<int:item_id>", methods=["POST"])
@admin_required
def delete_item(item_id):
    materials = [m for m in load_materials() if m["id"] != item_id]
    save_materials(materials)
    return redirect("/")

# Запуск сайта
if __name__ == "__main__":
    app.run(debug=True)
