import sqlite3
from functools import wraps
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from database.db import get_db

bp = Blueprint("auth", __name__)

def role_required(*roles):
    def wrap(view):
        @wraps(view)
        def inner(*args, **kwargs):
            if not g.user:
                return redirect(url_for("auth.login"))
            if roles and g.user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)
        return inner
    return wrap

def coords(form):
    a, b = form.get("latitude", "").strip(), form.get("longitude", "").strip()
    if not a and not b:
        return None, None
    a, b = float(a), float(b)
    if not (-90 <= a <= 90 and -180 <= b <= 180):
        raise ValueError
    return a, b

@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = request.form
        try:
            name, email, loc = (f.get(k, "").strip() for k in ("name", "email", "location"))
            if not (name and loc and "@" in email and len(f.get("password", "")) >= 8 and f.get("role") in ("donor", "recipient", "volunteer")):
                raise ValueError
            get_db().execute("INSERT INTO users(name,email,password_hash,role,phone,location,latitude,longitude) VALUES(?,?,?,?,?,?,?,?)",
                (name, email.lower(), generate_password_hash(f["password"]), f["role"], f.get("phone", "").strip(), loc, *coords(f)))
            flash("Account created. Log in to continue.")
            return redirect(url_for("auth.login"))
        except ValueError:
            flash("Fill in every required field, use a password of 8+ characters and give both coordinates or neither.")
        except sqlite3.IntegrityError:
            flash("That email is already registered.")
    return render_template("auth.html", register=True)

@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = get_db().execute("SELECT * FROM users WHERE email=? AND active=1", (request.form.get("email", "").strip().lower(),)).fetchone()
        if u and check_password_hash(u["password_hash"], request.form.get("password", "")):
            session.clear()
            session["uid"] = u["id"]
            return redirect(url_for("portal.dashboard"))
        flash("Email or password is incorrect.")
    return render_template("auth.html", register=False)

@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))
