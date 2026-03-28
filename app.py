
from flask import Flask, render_template, request, redirect, session, url_for
import sqlite3, hashlib, os
from werkzeug.utils import secure_filename
from datetime import datetime

app = Flask(__name__)
app.secret_key = "mirachat_secret"

UPLOAD_FOLDER = "static/profile_pics"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

conn = sqlite3.connect("users.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT,
    city TEXT,
    district TEXT,
    nationality TEXT,
    username TEXT UNIQUE,
    password TEXT,
    dob TEXT,
    profile_pic TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    content TEXT,
    timestamp TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER,
    receiver_id INTEGER,
    message TEXT,
    timestamp TEXT
)
""")
conn.commit()

def hash_pw(p):
    return hashlib.sha256(p.encode()).hexdigest()

def get_user(uid):
    cursor.execute("SELECT * FROM users WHERE id=?", (uid,))
    return cursor.fetchone()

@app.route("/")
def index():
    if "user_id" in session:
        return redirect("/home")
    return render_template("index.html")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        data = request.form
        pic = request.files.get("profile_pic")
        filename = None
        if pic and pic.filename:
            filename = secure_filename(pic.filename)
            pic.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        try:
            cursor.execute("""
            INSERT INTO users 
            (name,email,city,district,nationality,username,password,dob,profile_pic)
            VALUES (?,?,?,?,?,?,?,?,?)
            """, (
                data["name"], data["email"], data["city"], data["district"],
                data["nationality"], data["username"],
                hash_pw(data["password"]), data["dob"], filename
            ))
            conn.commit()
            return redirect("/login")
        except:
            return "Username already exists"
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        u = request.form["username"]
        p = hash_pw(request.form["password"])
        cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (u,p))
        user = cursor.fetchone()
        if user:
            session["user_id"] = user[0]
            session["username"] = user[6]
            return redirect("/home")
        return "Invalid login"
    return render_template("login.html")

@app.route("/home", methods=["GET","POST"])
def home():
    if "user_id" not in session:
        return redirect("/")
    if request.method == "POST":
        content = request.form["content"]
        cursor.execute("INSERT INTO posts (user_id,content,timestamp) VALUES (?,?,?)",
                       (session["user_id"], content, datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()

    cursor.execute("""
    SELECT posts.content, posts.timestamp, users.username 
    FROM posts JOIN users ON posts.user_id = users.id 
    ORDER BY posts.id DESC
    """)
    posts = cursor.fetchall()

    cursor.execute("SELECT * FROM users WHERE id!=?", (session["user_id"],))
    users = cursor.fetchall()

    return render_template("home.html", posts=posts, users=users)

@app.route("/profile/<int:uid>")
def profile(uid):
    if "user_id" not in session:
        return redirect("/")
    user = get_user(uid)
    return render_template("profile.html", user=user)

@app.route("/chat/<int:uid>", methods=["GET","POST"])
def chat(uid):
    if "user_id" not in session:
        return redirect("/")
    if request.method == "POST":
        msg = request.form["message"]
        cursor.execute("INSERT INTO messages VALUES (NULL,?,?,?,?)",
                       (session["user_id"], uid, msg, datetime.now().strftime("%H:%M")))
        conn.commit()

    cursor.execute("""
    SELECT u.username, m.message, m.timestamp
    FROM messages m JOIN users u ON m.sender_id=u.id
    WHERE (sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?)
    ORDER BY m.id
    """, (session["user_id"], uid, uid, session["user_id"]))

    messages = cursor.fetchall()
    other = get_user(uid)
    return render_template("chat.html", messages=messages, other=other)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)
