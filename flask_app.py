import json
import os
from flask import Flask, render_template, request, redirect

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=BASE_DIR)
DATA_FILE = os.path.join(BASE_DIR, "data.json")
ADMIN_PASSWORD = "SECRET_PASSWORD"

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

def save_materials(materials):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(materials, f, ensure_ascii=False, indent=4)

@app.route("/", methods=["GET", "POST"])
def index():
    materials = load_materials()
    error = None

    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            new_id = max([m["id"] for m in materials], default=0) + 1
            materials.append({
                "id": new_id,
                "subject": request.form["subject"],
                "title": request.form["title"],
                "desc": request.form["desc"],
                "link": request.form["link"]
            })
            save_materials(materials)
            return redirect("/?admin=" + ADMIN_PASSWORD)
        else:
            error = "❌ Неверный пароль!"

    is_admin = (request.args.get("admin") == ADMIN_PASSWORD)
    selected_subject = request.args.get("subject", "Все")
    search_query = request.args.get("q", "").strip().lower()
    filtered = [
        m for m in materials
        if (selected_subject == "Все" or m["subject"] == selected_subject)
        and (search_query in m["title"].lower() or search_query in m["desc"].lower())
    ]
    return render_template("index.html", materials=filtered, selected=selected_subject, search=search_query, error=error, is_admin=is_admin, admin_pw=ADMIN_PASSWORD)

@app.route("/delete/<int:item_id>")
def delete_item(item_id):
    if request.args.get("pw") == ADMIN_PASSWORD:
        materials = [m for m in load_materials() if m["id"] != item_id]
        save_materials(materials)
    return redirect("/?admin=" + ADMIN_PASSWORD)
