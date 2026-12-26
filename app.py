
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

import sqlite3
import os


app = Flask(__name__)

app.secret_key = "change-this-to-a-random-secret"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE = os.path.join(BASE_DIR, "database.db")

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "").strip()


# DATABASE CONNECTION

def get_db():

    db = sqlite3.connect(DATABASE)

    db.row_factory = sqlite3.Row

    db.execute("PRAGMA foreign_keys = ON")

    return db


# INITIALIZE DATABASE

def initialize_database():

    db = get_db()

    sql_path = os.path.join(BASE_DIR, "database.sql")

    with open(sql_path, "r", encoding="utf-8") as file:

        db.executescript(file.read())

    db.close()


initialize_database()

# HOME


@app.route("/")
def home():

    if "user_id" in session:

        return redirect(url_for("chat"))

    return redirect(url_for("signin"))


# SIGN UP

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        username = request.form["username"].strip()

        password = request.form["password"]

        if not username or len(username) > 30:

            flash("Invalid username!")

            return redirect(url_for("signup"))

        if len(password) < 8:

            flash("Password must have at least 8 characters!")

            return redirect(url_for("signup"))

        db = get_db()

        try:

            db.execute(
                """
                INSERT INTO users (username, password)
                VALUES (?, ?)
                """,
                (username, password)
            )

            db.commit()

            flash("Account created successfully!")

            return redirect(url_for("signin"))

        except sqlite3.IntegrityError:

            flash("Username already exists!")

        finally:

            db.close()

    return render_template("signup.html")


# SIGN IN

@app.route("/signin", methods=["GET", "POST"])
def signin():

    if request.method == "POST":

        username = request.form["username"].strip()

        password = request.form["password"]

        db = get_db()

        user = db.execute(
            """
            SELECT * FROM users
            WHERE username = ?
            """,
            (username,)
        ).fetchone()

        db.close()

        if user and user["password"] == password:

            session.clear()

            session["user_id"] = user["id"]

            session["username"] = user["username"]

            session["is_admin"] = (
                user["username"] == ADMIN_USERNAME
                and ADMIN_USERNAME != ""
            )

            return redirect(url_for("chat"))

        flash("Incorrect username or password!")

    return render_template("signin.html")


# CHAT

@app.route("/chat", methods=["GET", "POST"])
def chat():

    if "user_id" not in session:

        return redirect(url_for("signin"))

    db = get_db()

    if request.method == "POST":

        message = request.form["message"].strip()

        if message and len(message) <= 2000:

            db.execute(
                """
                INSERT INTO messages (user_id, username, message)
                VALUES (?, ?, ?)
                """,
                (
                    session["user_id"],
                    session["username"],
                    message
                )
            )

            db.commit()

        db.close()

        return redirect(url_for("chat"))

    messages = db.execute(
        """
        SELECT * FROM messages
        ORDER BY id ASC
        """
    ).fetchall()

    db.close()

    return render_template(
        "chat.html",
        username=session["username"],
        messages=messages
    )


# ADMIN PANEL

@app.route("/admin")
def admin_panel():

    if "user_id" not in session:

        return redirect(url_for("signin"))

    if not session.get("is_admin"):

        return "Access denied!", 403

    db = get_db()

    users = db.execute(
        """
        SELECT id, username, is_admin, password
        FROM users
        ORDER BY id
        """
    ).fetchall()

    messages = db.execute(
        """
        SELECT * FROM messages
        ORDER BY id DESC
        """
    ).fetchall()

    db.close()

    return render_template(
        "admin_panel.html",
        users=users,
        messages=messages
    )


# DELETE MESSAGE

@app.route(
    "/admin/delete-message/<int:message_id>",
    methods=["POST"]
)
def delete_message(message_id):

    if "user_id" not in session or not session.get("is_admin"):

        return "Access denied!", 403

    db = get_db()

    db.execute(
        "DELETE FROM messages WHERE id = ?",
        (message_id,)
    )

    db.commit()

    db.close()

    flash("Message deleted!")

    return redirect(url_for("admin_panel"))


# EDIT USERNAME AND PASSWORD

@app.route("/admin/edit-user/<int:user_id>", methods=["POST"])
def edit_user(user_id):

    if "user_id" not in session or not session.get("is_admin"):

        return "Access denied!", 403

    username = request.form["username"].strip()

    password = request.form["password"]

    if not username or len(username) > 30:

        flash("Invalid username!")

        return redirect(url_for("admin_panel"))

    if password and len(password) < 8:

        flash("Password must have at least 8 characters!")

        return redirect(url_for("admin_panel"))

    db = get_db()

    try:

        if password:

            db.execute(
                """
                UPDATE users
                SET username = ?, password = ?
                WHERE id = ?
                """,
                (username, password, user_id)
            )

        else:

            db.execute(
                """
                UPDATE users
                SET username = ?
                WHERE id = ?
                """,
                (username, user_id)
            )

        db.commit()

        flash("User updated successfully!")

    except sqlite3.IntegrityError:

        flash("Username already exists!")

    finally:

        db.close()

    return redirect(url_for("admin_panel"))


# CHANGE USER ROLE

@app.route("/admin/toggle-role/<int:user_id>", methods=["POST"])
def toggle_role(user_id):

    if "user_id" not in session or not session.get("is_admin"):

        return "Access denied!", 403

    if user_id == session["user_id"]:

        flash("You cannot change your own role!")

        return redirect(url_for("admin_panel"))

    db = get_db()

    db.execute(
        """
        UPDATE users
        SET is_admin = CASE
            WHEN is_admin = 1 THEN 0
            ELSE 1
        END
        WHERE id = ?
        """,
        (user_id,)
    )

    db.commit()

    db.close()

    flash("User role changed successfully!")

    return redirect(url_for("admin_panel"))


# LOG OUT

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("signin"))


# RUN APPLICATION

if __name__ == "__main__":

    app.run(host="0.0.0.0", port=5000, debug=False)
