
import sqlite3
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "quizportal_secret_key"

BASE_DIR = Path(__file__).resolve().parent
DATABASE = str(BASE_DIR / "database.db")


# DATABASE CONNECTION
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# CREATE DATABASE
def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT,
            failed_attempts INTEGER DEFAULT 0,
            locked INTEGER DEFAULT 0
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS quizzes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            description TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER,
            question TEXT,
            option_a TEXT,
            option_b TEXT,
            option_c TEXT,
            option_d TEXT,
            answer TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            quiz_id INTEGER,
            score INTEGER,
            total_marks INTEGER,
            percentage REAL,
            grade TEXT,
            UNIQUE(user_id, quiz_id)
        )
    """)

    users = [
        ("student", generate_password_hash("Student@123"), "student"),
        ("teacher", generate_password_hash("Teacher@123"), "teacher")
    ]

    for user in users:
        conn.execute("""
            INSERT OR IGNORE INTO users
            (username, password, role)
            VALUES (?, ?, ?)
        """, user)

    quiz_count = conn.execute(
        "SELECT COUNT(*) FROM quizzes"
    ).fetchone()[0]

    if quiz_count == 0:
        conn.execute("""
            INSERT INTO quizzes (title, description)
            VALUES (?, ?)
        """, ("Python Basics", "Python fundamentals quiz"))

        quiz_id = conn.execute(
            "SELECT id FROM quizzes WHERE title = ?",
            ("Python Basics",)
        ).fetchone()["id"]

        questions = [
            (quiz_id, "Which keyword defines a function?", "function", "def", "fun", "define", "B"),
            (quiz_id, "Which is a Boolean data type?", "int", "str", "bool", "list", "C"),
            (quiz_id, "What is len('Python')?", "5", "6", "7", "8", "B"),
            (quiz_id, "Which symbol starts a comment?", "//", "#", "/*", "<!--", "B"),
            (quiz_id, "Which stores key-value pairs?", "List", "Tuple", "Set", "Dictionary", "D")
        ]

        conn.executemany("""
            INSERT INTO questions
            (quiz_id, question, option_a, option_b, option_c, option_d, answer)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, questions)

    conn.commit()
    conn.close()


# LOGIN PROTECTION
def login_required():
    return "user_id" in session


# GRADE CALCULATION
def calculate_grade(percentage):
    if percentage >= 80:
        return "A"
    elif percentage >= 60:
        return "B"
    elif percentage >= 40:
        return "C"
    else:
        return "Fail"


# HOME
@app.route("/")
def home():
    if not login_required():
        return redirect(url_for("login"))

    if session["role"] == "teacher":
        return redirect(url_for("teacher_dashboard"))

    return redirect(url_for("student_dashboard"))


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        conn = get_db()

        user = conn.execute("""
            SELECT * FROM users WHERE username = ?
        """, (username,)).fetchone()

        if user is None:
            flash("Invalid username or password")

        elif user["locked"] == 1:
            flash("Account locked after 3 failed attempts. Contact teacher.")

        elif check_password_hash(user["password"], password):
            conn.execute("""
                UPDATE users
                SET failed_attempts = 0, locked = 0
                WHERE id = ?
            """, (user["id"],))

            conn.commit()

            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            conn.close()
            return redirect(url_for("home"))

        else:
            attempts = user["failed_attempts"] + 1
            locked = 1 if attempts >= 3 else 0

            conn.execute("""
                UPDATE users
                SET failed_attempts = ?, locked = ?
                WHERE id = ?
            """, (attempts, locked, user["id"]))

            conn.commit()

            if locked:
                flash("Account locked after 3 failed attempts.")
            else:
                flash(f"Wrong password. Failed attempts: {attempts}/3")

        conn.close()

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# STUDENT DASHBOARD
@app.route("/student")
def student_dashboard():
    if not login_required() or session.get("role") != "student":
        return redirect(url_for("login"))

    conn = get_db()

    attempts = conn.execute("""
        SELECT attempts.*, quizzes.title
        FROM attempts
        JOIN quizzes ON attempts.quiz_id = quizzes.id
        WHERE attempts.user_id = ?
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template("student_dashboard.html", attempts=attempts)


# QUIZ LIST
@app.route("/quizzes")
def quiz_list():
    if not login_required() or session.get("role") != "student":
        return redirect(url_for("login"))

    conn = get_db()

    quizzes = conn.execute("""
        SELECT quizzes.*,
        COUNT(DISTINCT questions.id) AS question_count,
        COUNT(DISTINCT questions.id) * 4 AS total_marks,
        attempts.id AS attempt_id
        FROM quizzes
        LEFT JOIN questions ON quizzes.id = questions.quiz_id
        LEFT JOIN attempts ON quizzes.id = attempts.quiz_id
        AND attempts.user_id = ?
        GROUP BY quizzes.id
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template("quiz_list.html", quizzes=quizzes)


# ATTEMPT QUIZ
@app.route("/quiz/<int:quiz_id>", methods=["GET", "POST"])
def attempt_quiz(quiz_id):
    if not login_required() or session.get("role") != "student":
        return redirect(url_for("login"))

    conn = get_db()

    quiz = conn.execute(
        "SELECT * FROM quizzes WHERE id = ?", (quiz_id,)
    ).fetchone()

    if quiz is None:
        conn.close()
        flash("Quiz not found")
        return redirect(url_for("quiz_list"))

    existing = conn.execute("""
        SELECT id FROM attempts
        WHERE user_id = ? AND quiz_id = ?
    """, (session["user_id"], quiz_id)).fetchone()

    if existing:
        conn.close()
        flash("You have already attempted this quiz")
        return redirect(url_for("quiz_list"))

    questions = conn.execute("""
        SELECT * FROM questions WHERE quiz_id = ?
    """, (quiz_id,)).fetchall()

    if not questions:
        conn.close()
        flash("No questions available")
        return redirect(url_for("quiz_list"))

    if request.method == "POST":
        if any(
            request.form.get("q" + str(q["id"])) not in ["A", "B", "C", "D"]
            for q in questions
        ):
            flash("Please answer every question")
            conn.close()
            return render_template("attempt_quiz.html", questions=questions)

        correct = 0
        wrong = 0

        for q in questions:
            selected = request.form.get("q" + str(q["id"]))

            if selected == q["answer"]:
                correct += 1
            else:
                wrong += 1

        score = max(0, (correct * 4) - wrong)
        total_marks = len(questions) * 4
        percentage = (score / total_marks) * 100
        grade = calculate_grade(percentage)

        try:
            conn.execute("""
                INSERT INTO attempts
                (user_id, quiz_id, score, total_marks, percentage, grade)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                session["user_id"], quiz_id, score,
                total_marks, percentage, grade
            ))

            conn.commit()

        except sqlite3.IntegrityError:
            conn.rollback()
            flash("Quiz already attempted")
            conn.close()
            return redirect(url_for("quiz_list"))

        conn.close()
        flash("Quiz submitted successfully")
        return redirect(url_for("student_dashboard"))

    conn.close()
    return render_template("attempt_quiz.html", questions=questions)


# TEACHER DASHBOARD
@app.route("/teacher")
def teacher_dashboard():
    if not login_required() or session.get("role") != "teacher":
        return redirect(url_for("login"))

    conn = get_db()

    results = conn.execute("""
        SELECT attempts.id AS attempt_id,
        users.username, quizzes.title,
        attempts.score, attempts.total_marks,
        attempts.percentage, attempts.grade
        FROM attempts
        JOIN users ON attempts.user_id = users.id
        JOIN quizzes ON attempts.quiz_id = quizzes.id
    """).fetchall()

    # Get locked accounts BEFORE closing connection
    locked_users = conn.execute("""
        SELECT id, username
        FROM users
        WHERE locked = 1
    """).fetchall()

    conn.close()

    return render_template(
        "teacher_dashboard.html",
        results=results,
        locked_users=locked_users
    )


# TEACHER RESET QUIZ ATTEMPT
@app.route("/reset_attempt/<int:attempt_id>", methods=["POST"])
def reset_attempt(attempt_id):
    if not login_required() or session.get("role") != "teacher":
        return redirect(url_for("login"))

    conn = get_db()

    attempt = conn.execute(
        "SELECT * FROM attempts WHERE id = ?", (attempt_id,)
    ).fetchone()

    if attempt is None:
        conn.close()
        flash("Attempt not found")
        return redirect(url_for("teacher_dashboard"))

    conn.execute(
        "DELETE FROM attempts WHERE id = ?", (attempt_id,)
    )

    conn.commit()
    conn.close()

    flash("Quiz attempt reset successfully!")
    return redirect(url_for("teacher_dashboard"))


# TEACHER UNLOCK STUDENT ACCOUNT
@app.route("/unlock_account/<int:user_id>", methods=["POST"])
def unlock_account(user_id):
    if not login_required() or session.get("role") != "teacher":
        return redirect(url_for("login"))

    conn = get_db()

    conn.execute("""
        UPDATE users
        SET failed_attempts = 0, locked = 0
        WHERE id = ? AND role = 'student'
    """, (user_id,))

    conn.commit()
    conn.close()

    flash("Student account unlocked successfully!")
    return redirect(url_for("teacher_dashboard"))


# RUN APPLICATION
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
