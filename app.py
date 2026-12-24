from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3, os, secrets
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "eventease.db")
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "eventease-change-this-secret-key")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
      password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user'
    );
    CREATE TABLE IF NOT EXISTS events (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      title TEXT NOT NULL, category TEXT NOT NULL, venue TEXT NOT NULL,
      event_date TEXT NOT NULL, price REAL NOT NULL,
      description TEXT NOT NULL, image TEXT NOT NULL DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS bookings (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL, event_id INTEGER NOT NULL,
      quantity INTEGER NOT NULL, total REAL NOT NULL,
      booking_code TEXT UNIQUE NOT NULL, booked_at TEXT NOT NULL,
      FOREIGN KEY(user_id) REFERENCES users(id),
      FOREIGN KEY(event_id) REFERENCES events(id)
    );
    """)
    if not con.execute("SELECT id FROM users WHERE email=?", ("admin@eventease.com",)).fetchone():
        con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                    ("EventEase Admin","admin@eventease.com",generate_password_hash("Admin@123"),"admin"))
    if con.execute("SELECT COUNT(*) AS n FROM events").fetchone()["n"] == 0:
        sample = [
          ("Neon Nights Music Festival","Music","Phoenix Arena, Pune","2027-01-24",799,"An energetic evening of live music, lights and unforgettable performances.","music"),
          ("The Art of Coffee Workshop","Workshop","The Brew Room, Pune","2027-02-02",499,"Learn brewing techniques, tasting notes and latte-art basics.","workshop"),
          ("Startup & Creators Meetup","Networking","The Hub, Pune","2027-02-14",299,"Meet founders, creators and curious minds in one friendly space.","network"),
          ("Moonlight Comedy Show","Comedy","Rangmanch Studio, Pune","2027-02-21",599,"A fun stand-up comedy night with fresh local talent.","comedy"),
        ]
        con.executemany("INSERT INTO events(title,category,venue,event_date,price,description,image) VALUES(?,?,?,?,?,?,?)", sample)
    con.commit()
    con.close()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin access required.", "error")
            return redirect(url_for("index"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def index():
    con = db()
    events = con.execute("SELECT * FROM events ORDER BY event_date").fetchall()
    con.close()
    return render_template("index.html", events=events)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name","").strip()
        email = request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        if not name or not email or len(password) < 6:
            flash("Enter your name, a valid email and password (at least 6 characters).","error")
        else:
            con = db()
            try:
                con.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                            (name,email,generate_password_hash(password)))
                con.commit()
                flash("Account created. Please log in.","success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("This email is already registered.","error")
            finally:
                con.close()
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        con = db()
        user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        con.close()
        if user and check_password_hash(user["password"], password):
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            flash("Welcome back, " + user["name"] + "!", "success")
            return redirect(url_for("admin") if user["role"] == "admin" else url_for("index"))
        flash("Incorrect email or password.","error")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.","success")
    return redirect(url_for("index"))

@app.route("/event/<int:event_id>")
def event_detail(event_id):
    con = db()
    event = con.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    con.close()
    if not event:
        flash("Event not found.","error")
        return redirect(url_for("index"))
    return render_template("event.html", event=event)

@app.route("/book/<int:event_id>", methods=["POST"])
@login_required
def book(event_id):
    try:
        qty = max(1, min(10, int(request.form.get("quantity",1))))
    except ValueError:
        qty = 1
    con = db()
    event = con.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    if not event:
        con.close()
        flash("Event not found.","error")
        return redirect(url_for("index"))
    code = "EE-" + secrets.token_hex(4).upper()
    total = event["price"] * qty
    con.execute("INSERT INTO bookings(user_id,event_id,quantity,total,booking_code,booked_at) VALUES(?,?,?,?,?,?)",
                (session["user_id"],event_id,qty,total,code,datetime.now().strftime("%Y-%m-%d %H:%M")))
    con.commit()
    con.close()
    return redirect(url_for("ticket", code=code))

@app.route("/ticket/<code>")
@login_required
def ticket(code):
    con = db()
    booking = con.execute("""SELECT b.*, e.title,e.venue,e.event_date,u.name
        FROM bookings b JOIN events e ON e.id=b.event_id JOIN users u ON u.id=b.user_id
        WHERE b.booking_code=? AND b.user_id=?""", (code,session["user_id"])).fetchone()
    con.close()
    if not booking:
        flash("Ticket not found.","error")
        return redirect(url_for("my_bookings"))
    return render_template("ticket.html", booking=booking)

@app.route("/my-bookings")
@login_required
def my_bookings():
    con = db()
    bookings = con.execute("""SELECT b.*,e.title,e.venue,e.event_date FROM bookings b
      JOIN events e ON e.id=b.event_id WHERE b.user_id=? ORDER BY b.id DESC""",
      (session["user_id"],)).fetchall()
    con.close()
    return render_template("bookings.html", bookings=bookings)

@app.route("/admin")
@admin_required
def admin():
    con = db()
    events = con.execute("SELECT * FROM events ORDER BY event_date").fetchall()
    bookings = con.execute("""SELECT b.*,u.name,e.title FROM bookings b
       JOIN users u ON u.id=b.user_id JOIN events e ON e.id=b.event_id ORDER BY b.id DESC""").fetchall()
    users = con.execute("SELECT id,name,email,role FROM users ORDER BY id DESC").fetchall()
    con.close()
    return render_template("admin.html", events=events, bookings=bookings, users=users)

@app.route("/admin/events/add", methods=["POST"])
@admin_required
def add_event():
    fields = [request.form.get(k,"").strip() for k in ("title","category","venue","event_date","price","description")]
    try:
        price = float(fields[4])
        if not all(fields) or price < 0: raise ValueError()
        con = db()
        con.execute("INSERT INTO events(title,category,venue,event_date,price,description) VALUES(?,?,?,?,?,?)",
                    (fields[0],fields[1],fields[2],fields[3],price,fields[5]))
        con.commit(); con.close()
        flash("Event added successfully.","success")
    except ValueError:
        flash("Please enter all event details and a valid price.","error")
    return redirect(url_for("admin"))

@app.route("/admin/events/delete/<int:event_id>", methods=["POST"])
@admin_required
def delete_event(event_id):
    con = db()
    used = con.execute("SELECT COUNT(*) n FROM bookings WHERE event_id=?",(event_id,)).fetchone()["n"]
    if used:
        flash("This event has bookings and cannot be deleted.","error")
    else:
        con.execute("DELETE FROM events WHERE id=?",(event_id,))
        con.commit()
        flash("Event deleted.","success")
    con.close()
    return redirect(url_for("admin"))

@app.route("/admin/bookings/delete/<int:booking_id>", methods=["POST"])
@admin_required
def delete_booking(booking_id):
    con = db()
    con.execute("DELETE FROM bookings WHERE id=?",(booking_id,))
    con.commit(); con.close()
    flash("Booking record removed.","success")
    return redirect(url_for("admin"))

@app.context_processor
def inject_user():
    return {"current_user": session.get("name"), "current_role": session.get("role")}

init_db()
if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
