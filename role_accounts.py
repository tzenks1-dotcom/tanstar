"""Renter accounts and role-specific dashboard."""
from functools import wraps
from urllib.parse import urlsplit
from uuid import uuid4
from datetime import date

from flask import redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


def renter_profile():
    if session.get("renter_id") and not session.get("landlord_id"):
        return session.get("profile", {})
    return {}


def safe_next(value):
    if not value or not value.startswith("/") or value.startswith("//") or "\\" in value:
        return None
    parsed = urlsplit(value)
    return value if not parsed.netloc and not parsed.scheme else None


def renter_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not renter_profile():
            return redirect(url_for("renter_login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def init_renter_accounts(db):
    db.execute("""CREATE TABLE IF NOT EXISTS renter_accounts (
        id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE COLLATE NOCASE,
        password_hash TEXT NOT NULL, created_at TEXT NOT NULL)""")


def register_renter_accounts(app, get_db):
    def sign_in(row):
        session.pop("landlord_id", None)
        session.pop("landlord_name", None)
        session["renter_id"] = row["id"]
        session["profile"] = {"name": row["name"], "email": row["email"]}

    @app.context_processor
    def renter_nav():
        return {"current_renter": renter_profile()}

    @app.route("/renter/register", methods=["GET", "POST"])
    def renter_register():
        errors = []
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            if not name:
                errors.append("Your name is required.")
            if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
                errors.append("A valid email is required.")
            if len(password) < 8:
                errors.append("Password must be at least 8 characters.")
            if password != request.form.get("confirm"):
                errors.append("Passwords don't match.")
            db = get_db()
            if db.execute("SELECT 1 FROM renter_accounts WHERE email=?", (email,)).fetchone():
                errors.append("An account with that email already exists.")
            if not errors:
                rid = "r_" + uuid4().hex
                db.execute("INSERT INTO renter_accounts VALUES (?,?,?,?,?)",
                           (rid, name, email, generate_password_hash(password), str(date.today())))
                db.commit()
                sign_in({"id": rid, "name": name, "email": email})
                return redirect(safe_next(request.args.get("next")) or url_for("renter_dashboard"))
        return render_template("renter_auth.html", mode="register", errors=errors, form=request.form)

    @app.route("/renter/login", methods=["GET", "POST"])
    def renter_login():
        errors = []
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            row = get_db().execute("SELECT * FROM renter_accounts WHERE email=?", (email,)).fetchone()
            if row and check_password_hash(row["password_hash"], request.form.get("password", "")):
                sign_in(row)
                return redirect(safe_next(request.args.get("next")) or url_for("renter_dashboard"))
            errors.append("Incorrect email or password.")
        return render_template("renter_auth.html", mode="login", errors=errors, form=request.form)

    @app.route("/renter/logout", methods=["POST"])
    def renter_logout():
        session.pop("renter_id", None)
        session.pop("profile", None)
        return redirect(url_for("browse"))

    @app.route("/renter/dashboard")
    @renter_required
    def renter_dashboard():
        email = renter_profile()["email"]
        db = get_db()
        applications = db.execute("""SELECT a.id,a.status,a.move_in,h.title FROM applications a
            JOIN rooms h ON h.id=a.room_id WHERE lower(a.email)=? ORDER BY a.submitted_at DESC""",
                                  (email,)).fetchall()
        requests = db.execute("""SELECT r.id,r.area_label,r.type,r.status,r.budget,
            (SELECT COUNT(*) FROM offers o WHERE o.request_id=r.id) AS offer_count
            FROM requests r WHERE lower(r.email)=? ORDER BY r.created_at DESC""", (email,)).fetchall()
        offers = db.execute("""SELECT o.id,o.price,o.status,h.title FROM offers o
            JOIN requests r ON r.id=o.request_id JOIN rooms h ON h.id=o.room_id
            WHERE lower(r.email)=? ORDER BY o.rowid DESC""", (email,)).fetchall()
        return render_template("renter_dashboard.html", applications=applications, requests=requests, offers=offers)
