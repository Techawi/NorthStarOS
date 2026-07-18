"""NorthStarOS — weekly brain dump in, ordered execution plan out.
Multi-user: each account's dumps and plans are private to that account.
"""
import json
import os
from functools import wraps

from dotenv import load_dotenv
from flask import (Flask, flash, redirect, render_template, request, session,
                   url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import db
from engine import pipeline
from engine.llm import LLMError

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-change-me")
db.init_db()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


# ---- Authentication ----------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    confirm = request.form.get("confirmation", "")

    if not username or not password:
        return render_template("register.html", error="Username and password required.")
    if password != confirm:
        return render_template("register.html", error="Passwords do not match.")
    if db.get_user_by_name(username):
        return render_template("register.html", error="Username already taken.")

    user_id = db.create_user(username, generate_password_hash(password))
    session.clear()
    session["user_id"] = user_id
    session["username"] = username
    return redirect(url_for("index"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    user = db.get_user_by_name(username)
    if not user or not check_password_hash(user["hash"], password):
        return render_template("login.html", error="Invalid username or password.")

    session.clear()
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    return redirect(url_for("index"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---- App ---------------------------------------------------------------

@app.route("/")
@login_required
def index():
    uid = session["user_id"]
    plan_row = db.get_latest_plan(uid)
    plan = json.loads(plan_row["plan_json"]) if plan_row else None
    items = db.get_items_for_dump(plan_row["dump_id"]) if plan_row else []
    next_step = None
    if plan:
        open_texts = {i["text"] for i in items if i["status"] == "in_plan"}
        for step in plan.get("execution_order", []):
            if step.get("item") in open_texts:
                next_step = step
                break
    return render_template("index.html", plan_row=plan_row, plan=plan,
                           items=items, next_step=next_step)


@app.route("/dump", methods=["GET", "POST"])
@login_required
def dump():
    uid = session["user_id"]
    if request.method == "GET":
        return render_template("dump.html", carryover=db.get_unfinished_items(uid))

    raw = request.form.get("raw_text", "").strip()
    include_carryover = request.form.get("include_carryover") == "on"
    if not raw:
        return render_template("dump.html", carryover=db.get_unfinished_items(uid),
                               error="The brain dump is empty — write it all out.")

    unfinished = db.get_unfinished_items(uid)
    # Only fold in last time's items when the user explicitly asks to. Otherwise
    # each brain dump is independent, so an unrelated new dump gets a fresh plan.
    carry_texts = [i["text"] for i in unfinished] if include_carryover else []
    try:
        items, plan = pipeline.run(raw, carryover=carry_texts)
    except LLMError as e:
        return render_template("dump.html", carryover=unfinished, error=str(e),
                               raw_text=raw)

    dump_id = db.save_dump(uid, raw)
    db.save_items(dump_id, items)
    if include_carryover:
        db.mark_carried_over([i["id"] for i in unfinished])
    plan_id = db.save_plan(dump_id, plan.get("summary", ""), plan)
    return redirect(url_for("show_plan", plan_id=plan_id))


@app.route("/plan/<int:plan_id>")
@login_required
def show_plan(plan_id):
    plan_row = db.get_plan(session["user_id"], plan_id)
    if not plan_row:
        return redirect(url_for("index"))
    plan = json.loads(plan_row["plan_json"])
    items = db.get_items_for_dump(plan_row["dump_id"])
    return render_template("plan.html", plan_row=plan_row, plan=plan, items=items)


@app.route("/item/<int:item_id>/<status>", methods=["POST"])
@login_required
def set_status(item_id, status):
    if status in ("done", "dropped", "in_plan"):
        if db.get_item(session["user_id"], item_id):  # ownership check
            db.set_item_status(item_id, status)
    return redirect(request.referrer or url_for("index"))


@app.route("/history")
@login_required
def history():
    return render_template("history.html", plans=db.get_plans(session["user_id"]))


if __name__ == "__main__":
    app.run(debug=True)
