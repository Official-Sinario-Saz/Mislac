from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timezone
from functools import wraps
from flask_socketio import SocketIO, emit, join_room, leave_room
from sqlalchemy import or_, and_

import os
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)

database_url = os.environ.get("DATABASE_URL", "")
if database_url.startswith(("postgres://", "postgresql://")):
    database_url = "postgresql+psycopg2://" + database_url.split("://", 1)[1]
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.secret_key = os.environ.get("SECRET_KEY")
app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.getenv("HTTPS_ONLY") == "1")
socketio = SocketIO(app, async_mode="threading")
db = SQLAlchemy(app)


class User(db.Model):
    id: int = db.Column(db.Integer, primary_key=True)
    username: str = db.Column(db.String(50), unique=True, nullable=False)
    email: str = db.Column(db.String(120), unique=True, nullable=False)
    password_hash: str = db.Column(db.String(255), nullable=False)


class Message(db.Model):
    id: int = db.Column(db.Integer, primary_key=True)
    sender_id: int = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    receiver_id: int = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    content: str = db.Column(db.Text, nullable=False)
    created_at: datetime = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


MAX_MESSAGE_LENGTH = 2000


def make_room(a: int, b: int) -> str:
    return f"chat_{min(a, b)}_{max(a, b)}"


def parse_room(room: str):
    if not isinstance(room, str):
        return None
    parts = room.split("_")
    if len(parts) != 3 or parts[0] != "chat":
        return None
    try:
        return int(parts[1]), int(parts[2])
    except ValueError:
        return None


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "info")
            return redirect(url_for("login"))
        user = db.session.get(User, session["user_id"])
        if user is None:
            session.clear()
            flash("Your session has ended. Please log in again.", "info")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorated_function


@app.route("/")
@login_required
def home():
    user_id = session["user_id"]
    receiver_id = request.args.get("to", type=int)

    contacts = db.session.query(User.id, User.username).filter(User.id != user_id)
    # Limit this filter to the four accounts used during the initial Render tests.
    if os.getenv("HIDE_DEPLOYMENT_TESTS") == "1":
        contacts = contacts.filter(~and_(
            User.id.in_((1, 2, 3, 4)),
            User.username.startswith("MislacTest"),
            User.email.endswith("@example.org"),
        ))
    users = contacts.order_by(User.username).all()
    if not receiver_id or receiver_id == user_id:
        return render_template(
            "main.html",
            room_id=None,
            receiver_id=None,
            receiver_username=None,
            users=users,
        )

    receiver = db.session.get(User, receiver_id)
    if receiver is None:
        flash("User not found.", "error")
        return redirect(url_for("home"))

    return render_template(
        "main.html",
        room_id=make_room(user_id, receiver_id),
        receiver_id=receiver_id,
        receiver_username=receiver.username,
        users=users,
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        if not username or not password:
            flash("Please enter a username and password.", "error")
            return render_template("login.html")

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            session.clear()
            session["user_id"] = user.id
            session["username"] = user.username
            flash("Welcome back!", "success")
            return redirect(url_for("home"))

        flash("Username or password is incorrect.", "error")
        return render_template("login.html")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if not username or not email or not password:
            flash("All fields are required.", "error")
            return render_template("register.html")

        if len(username) < 3 or len(username) > 50:
            flash("Username must be between 3 and 50 characters.", "error")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return render_template("register.html")

        if User.query.filter(
            (User.username == username) | (User.email == email)
        ).first():
            flash("Username or email already taken.", "error")
            return render_template("register.html")

        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
        )
        db.session.add(user)
        db.session.commit()
        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@socketio.on("join")
def handle_join(data):
    user_id = session.get("user_id")
    if not user_id or db.session.get(User, user_id) is None:
        emit("error", {"message": "Not authenticated"})
        return

    room = data.get("room") if isinstance(data, dict) else None
    pair = parse_room(room)

    if pair is None or user_id not in pair:
        emit("error", {"message": "Forbidden"})
        return

    other_id = pair[0] if pair[1] == user_id else pair[1]
    if db.session.get(User, other_id) is None:
        emit("error", {"message": "Invalid room"})
        return

    join_room(room)
    emit("joined", {"room": room}, to=request.sid)


@socketio.on("leave")
def handle_leave(data):
    room = data.get("room") if isinstance(data, dict) else None
    if room:
        leave_room(room)
        emit("left", {"room": room}, to=request.sid)


@socketio.on("send_message")
def handle_send_message(data):
    try:
        sender_id = session.get("user_id")
        sender = db.session.get(User, sender_id) if sender_id else None
        if sender is None:
            emit("error", {"message": "Not authenticated"})
            return

        if not isinstance(data, dict):
            emit("error", {"message": "Invalid payload"})
            return

        receiver_id = data.get("receiver_id")
        content = data.get("content")
        content = content.strip() if isinstance(content, str) else ""
        room = data.get("room")

        if not receiver_id or not content or not room:
            emit("error", {"message": "Incomplete data"})
            return

        if len(content) > MAX_MESSAGE_LENGTH:
            emit("error", {"message": "Message too long"})
            return

        try:
            receiver_id = int(receiver_id)
        except (TypeError, ValueError):
            emit("error", {"message": "Invalid receiver"})
            return

        if receiver_id == sender_id:
            emit("error", {"message": "Cannot message yourself"})
            return

        receiver = db.session.get(User, receiver_id)
        if receiver is None:
            emit("error", {"message": "Invalid receiver"})
            return

        expected_pair = (min(sender_id, receiver_id), max(sender_id, receiver_id))
        if parse_room(room) != expected_pair:
            emit("error", {"message": "Room mismatch"})
            return

        new_message = Message(
            sender_id=sender_id,
            receiver_id=receiver_id,
            content=content,
            created_at=datetime.now(timezone.utc),
        )
        db.session.add(new_message)
        db.session.flush()
        payload = {
            "id": new_message.id,
            "sender_id": new_message.sender_id,
            "sender_username": sender.username,
            "receiver_id": new_message.receiver_id,
            "content": new_message.content,
            "created_at": new_message.created_at.isoformat(),
        }

        db.session.commit()
        socketio.emit("receive_message", payload, to=room)

    except Exception:
        db.session.rollback()
        emit("error", {"message": "Error saving message"})

@socketio.on("load_history")
def handle_load_history(data):
    user_id = session.get("user_id")
    user = db.session.get(User, user_id) if user_id else None
    if user is None:
        emit("error", {"message": "Not authenticated"})
        return

    if not isinstance(data, dict):
        emit("error", {"message": "Invalid payload"})
        return

    other_id = data.get("receiver_id")
    room = data.get("room")

    try:
        other_id = int(other_id)
    except (TypeError, ValueError):
        emit("error", {"message": "Invalid receiver"})
        return

    expected_pair = (min(user_id, other_id), max(user_id, other_id))
    if parse_room(room) != expected_pair:
        emit("error", {"message": "Room mismatch"})
        return

    other = db.session.get(User, other_id)
    if other is None:
        emit("error", {"message": "Invalid receiver"})
        return

    messages = (
        Message.query.filter(
            db.or_(
                db.and_(
                    Message.sender_id == user_id,
                    Message.receiver_id == other_id,
                ),
                db.and_(
                    Message.sender_id == other_id,
                    Message.receiver_id == user_id,
                ),
            )
        )
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(200)
        .all()
    )

    users_map = {user.id: user.username, other.id: other.username}

    history = [
        {
            "id": m.id,
            "sender_id": m.sender_id,
            "sender_username": users_map.get(m.sender_id, f"User {m.sender_id}"),
            "receiver_id": m.receiver_id,
            "content": m.content,
            "created_at": m.created_at.replace(tzinfo=timezone.utc).isoformat(),
        }
        for m in reversed(messages)
    ]

    emit("history", {"messages": history})

with app.app_context():
    db.create_all()
    # create_all skips indexes on tables that already exist.
    db.session.execute(db.text(
        "CREATE INDEX IF NOT EXISTS ix_message_participants_time "
        "ON message (sender_id, receiver_id, created_at DESC, id DESC)"
    ))
    db.session.commit()

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000, debug=False)