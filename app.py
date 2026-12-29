from flask import Flask, render_template, render_template_string, request, redirect, url_for, flash, session
import mysql.connector
import os
import smtplib
import random
import math
import time
from dotenv import load_dotenv
from email.mime.text import MIMEText
from datetime import date, timedelta

from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static")
)

# Do not reuse compiled templates while the app is under active development.
app.jinja_env.cache = None
app.config["TEMPLATES_AUTO_RELOAD"] = True

app.secret_key = os.getenv("FLASK_SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY is missing. Set it in the .env file.")


@app.after_request
def disable_html_cache(response):
    if response.mimetype == "text/html":
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "quantum_education3")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))


def get_db_connection():
    return mysql.connector.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DATABASE,
        port=MYSQL_PORT
    )



EMAIL = os.getenv("GMAIL_SENDER_EMAIL")
APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "").replace("\n", "").replace("\r", "")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "").strip().lower()





def send_otp(email, otp):

    if not EMAIL or not APP_PASSWORD:
        raise RuntimeError("Gmail credentials are missing in .env")

    msg = MIMEText(
        f"Your OTP is: {otp}\n\n"
        "This OTP expires in 5 minutes.\n"
        "If you did not request a password reset, please ignore this email."
    )

    msg["Subject"] = "Your OTP for Password Reset"
    msg["From"] = EMAIL
    msg["To"] = email

    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        timeout=30
    ) as server:

        server.login(EMAIL, APP_PASSWORD)
        server.send_message(msg)

    print("OTP email sent successfully!")

# ---------- FUNCTIONAL COURSE DATA + DATABASE PROGRESS ----------
COURSE_DATA = {
 "basics": {"title":"Quantum Computing Basics","icon":"⚛️","description":"Understand how quantum computers process information.","lessons":[
  ("What is Quantum Computing?","Quantum computing uses quantum-mechanical systems to process information. Classical computers use bits (0 or 1), while quantum computers use qubits.","A qubit is described by amplitudes α and β for |0⟩ and |1⟩."),
  ("Classical Bits and Qubits","A qubit has state α|0⟩ + β|1⟩. The measurement probabilities are |α|² and |β|², and they sum to 1.","α=1, β=0 represents |0⟩; α=0, β=1 represents |1⟩.")]},
 "qubits": {"title":"Qubits","icon":"🔮","description":"Learn quantum states and probability amplitudes.","lessons":[
  ("Introduction to Qubits","A qubit is the basic unit of quantum information. It is represented by two complex amplitudes α and β.","Normalization: |α|² + |β|² = 1."),
  ("Basis States","The computational basis states are |0⟩ and |1⟩. Measurement in this basis returns one of these outcomes.","Amplitudes determine the probability of each outcome.")]},
 "superposition": {"title":"Superposition","icon":"🌌","description":"Explore combinations of quantum states.","lessons":[
  ("Understanding Superposition","A qubit can be described as a linear combination of |0⟩ and |1⟩ before measurement.","(|0⟩ + |1⟩)/√2 gives equal probabilities of 0 and 1."),
  ("Creating Superposition","The Hadamard gate maps |0⟩ to (|0⟩ + |1⟩)/√2 and |1⟩ to (|0⟩ - |1⟩)/√2.","Applying H twice returns the original state.") ]},
 "entanglement": {"title":"Quantum Entanglement","icon":"🔗","description":"Understand correlations between quantum systems.","lessons":[
  ("What is Entanglement?","Entanglement is a property of multi-qubit systems whose joint state cannot be factored into independent single-qubit states.","A Bell state is (|00⟩ + |11⟩)/√2."),
  ("Why Entanglement Matters","Entanglement is important in quantum communication, error correction and quantum algorithms.","Measurements of qubits in a Bell pair are correlated.")]},
 "gates": {"title":"Quantum Gates","icon":"⚡","description":"Apply fundamental operations used in quantum circuits.","lessons":[
  ("Single-Qubit Gates","Quantum gates are reversible operations represented by unitary matrices. X, Y and Z are Pauli gates.","X swaps |0⟩ and |1⟩. Z changes the phase of the |1⟩ component."),
  ("Hadamard Gate","The Hadamard gate creates or removes equal superposition for computational basis states.","H·H = I: applying H twice returns the input state.")]},
 "algorithms": {"title":"Quantum Algorithms","icon":"🧠","description":"Explore algorithms designed for quantum computers.","lessons":[
  ("Introduction to Algorithms","Quantum algorithms combine gates, interference and measurement to solve computational problems.","Quantum computers do not make every task faster."),
  ("Grover's Search","Grover's algorithm searches an unstructured database of N items in approximately O(√N) oracle queries.","It amplifies the probability amplitude of the desired answer.")]}
}

# ---------- ADMIN PANEL (separate administrator authentication) ----------
from admin_panel import create_admin_blueprint
app.register_blueprint(create_admin_blueprint(get_db_connection, COURSE_DATA))


def ensure_learning_tables():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS lesson_progress (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            course_slug VARCHAR(40) NOT NULL,
            lesson_index INT NOT NULL,
            completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY unique_lesson (user_id, course_slug, lesson_index)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS lesson_quiz_results (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            course_slug VARCHAR(40) NOT NULL,
            lesson_index INT NOT NULL,
            score INT NOT NULL,
            passed BOOLEAN NOT NULL DEFAULT FALSE,
            submitted_to_admin BOOLEAN NOT NULL DEFAULT FALSE,
            attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY unique_lesson_quiz (user_id, course_slug, lesson_index)
        )
    """)

    try:
        cur.execute("ALTER TABLE lesson_quiz_results ADD COLUMN submitted_to_admin BOOLEAN NOT NULL DEFAULT FALSE")
    except mysql.connector.Error:
        pass

    cur.execute("UPDATE lesson_quiz_results SET submitted_to_admin=TRUE WHERE id IS NOT NULL")

    conn.commit()
    cur.close()
    conn.close()


def get_completed_lessons(user_id):
    ensure_learning_tables()

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT course_slug, lesson_index FROM lesson_progress WHERE user_id=%s",
        (user_id,)
    )

    rows = cur.fetchall()

    cur.close()
    conn.close()

    return {(r[0], int(r[1])) for r in rows}


def mark_lesson_completed(user_id, course_slug, lesson_index):
    ensure_learning_tables()

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO lesson_progress (user_id, course_slug, lesson_index)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE completed_at = CURRENT_TIMESTAMP
    """, (user_id, course_slug, lesson_index))

    conn.commit()
    cur.close()
    conn.close()


def is_lesson_quiz_passed(user_id, course_slug, lesson_index):
    ensure_learning_tables()
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            SELECT passed
            FROM lesson_quiz_results
            WHERE user_id=%s AND course_slug=%s AND lesson_index=%s
        """, (user_id, course_slug, lesson_index))
        row = cur.fetchone()
        return bool(row and row[0])
    finally:
        cur.close()
        conn.close()


def get_lesson_quiz_result(user_id, course_slug, lesson_index):
    ensure_learning_tables()
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            SELECT score, passed
            FROM lesson_quiz_results
            WHERE user_id=%s AND course_slug=%s AND lesson_index=%s
            LIMIT 1
        """, (user_id, course_slug, lesson_index))
        row = cur.fetchone()
        return {"score": int(row[0]), "passed": bool(row[1])} if row else None
    finally:
        cur.close()
        conn.close()


def save_lesson_quiz_result(user_id, course_slug, lesson_index, score, passed):
    ensure_learning_tables()
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            INSERT INTO lesson_quiz_results
                (user_id, course_slug, lesson_index, score, passed)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                score=VALUES(score),
                passed=VALUES(passed),
                attempted_at=CURRENT_TIMESTAMP
        """, (user_id, course_slug, lesson_index, score, passed))
        conn.commit()
    finally:
        cur.close()
        conn.close()


@app.route("/")
def index():
    return render_template("home.html")


@app.route("/home")
def home():
    return render_template("home.html")


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Required fields
        if not full_name or not email or not password or not confirm_password:
            flash("Please fill in all the registration fields.")
            return redirect(url_for("register"))

        # Password confirmation
        if password != confirm_password:
            flash("Passwords do not match.")
            return redirect(url_for("register"))

        # Hash password before saving
        hashed_password = generate_password_hash(password)

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            # Check existing email
            cursor.execute(
                """
                SELECT id
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            existing_user = cursor.fetchone()

            if existing_user:
                flash("Email already exists. Please use a different email.")
                return redirect(url_for("register"))

            # Insert new user
            cursor.execute(
                """
                INSERT INTO users
                (full_name, email, password)
                VALUES (%s, %s, %s)
                """,
                (
                    full_name,
                    email,
                    hashed_password
                )
            )

            conn.commit()

            flash("Registration successful! Please login.")
            return redirect(url_for("login"))

        except mysql.connector.Error as error:

            if conn:
                conn.rollback()

            flash(f"Database error: {error.msg}")
            return redirect(url_for("register"))

        except Exception as error:

            if conn:
                conn.rollback()

            flash(f"Registration error: {error}")
            return redirect(url_for("register"))

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter your email and password.")
            return redirect(url_for("login"))

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT id, full_name, email, password
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

            if not user:
                flash("Invalid email or password.")
                return redirect(url_for("login"))

            stored_password = user[3]

            # Verify hashed passwords
            if isinstance(stored_password, str) and stored_password.startswith(("scrypt:", "pbkdf2:")):

                password_valid = check_password_hash(
                    stored_password,
                    password
                )

            else:
                # Support existing plain-text passwords
                password_valid = (stored_password == password)

                # Convert old password into a secure hash
                if password_valid:

                    new_hash = generate_password_hash(password)

                    cursor.execute(
                        """
                        UPDATE users
                        SET password = %s
                        WHERE id = %s
                        """,
                        (new_hash, user[0])
                    )

                    conn.commit()

            if password_valid:

                session["user_id"] = user[0]
                session["user_name"] = user[1]
                session["user_email"] = user[2]

                return redirect(url_for("dashboard"))

            flash("Invalid email or password.")
            return redirect(url_for("login"))

        except mysql.connector.Error as error:

            flash(f"Database error: {error.msg}")
            return redirect(url_for("login"))
        except Exception as error:

            flash(f"Login error: {error}")
            return redirect(url_for("login"))

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():
    if not require_login():
        return redirect(url_for("login"))

    try:
        completed = get_completed_lessons(session["user_id"])
    except Exception as error:
        completed = set()
        flash("Progress information is temporarily unavailable: " + str(error))

    total_lessons = sum(
        len(course["lessons"])
        for course in COURSE_DATA.values()
    )

    completed_count = sum(
        1
        for slug, course in COURSE_DATA.items()
        for i in range(len(course["lessons"]))
        if (slug, i) in completed
    )

    overall_percent = (
        int(completed_count * 100 / total_lessons)
        if total_lessons else 0
    )

    courses = []

    for slug, course in COURSE_DATA.items():
        total = len(course["lessons"])
        done = sum(
            1 for i in range(total)
            if (slug, i) in completed
        )

        courses.append({
            "slug": slug,
            "title": course["title"],
            "done": done,
            "total": total,
            "percent": int(done * 100 / total) if total else 0
        })

    return render_template(
        "dashboard.html",
        courses=courses,
        course_count=len(courses),
        completed_count=completed_count,
        total_lessons=total_lessons,
        overall_percent=overall_percent
    )

def require_login():

    if "user_id" not in session:

        flash(
            "Please login first."
        )

        return False

    return True


# ==========================================
# ASSIGNMENT DATABASE
# ==========================================

def ensure_assignment_tables():
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS assignments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(200) NOT NULL,
                description TEXT NOT NULL,
                due_date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT TRUE
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS assignment_submissions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                assignment_id INT NOT NULL,
                user_id INT NOT NULL,
                answer TEXT NOT NULL,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY unique_submission (assignment_id, user_id),
                FOREIGN KEY (assignment_id)
                    REFERENCES assignments(id)
                    ON DELETE CASCADE
            )
        """)

        cur.execute("SELECT COUNT(*) FROM assignments")
        assignment_count = cur.fetchone()[0]

        if assignment_count == 0:
            starter_assignments = [
                (
                    "Qubit Fundamentals Report",
                    "Explain the difference between a classical bit and a qubit. Include one real-world or scientific example.",
                    date.today() + timedelta(days=7)
                ),
                (
                    "Superposition Activity",
                    "Describe superposition in your own words and explain how a Hadamard gate creates equal superposition from |0⟩.",
                    date.today() + timedelta(days=10)
                ),
                (
                    "Quantum Gates Practice",
                    "List X, Z, and H gates. Explain what each gate does and show a simple input-state example.",
                    date.today() + timedelta(days=14)
                )
            ]

            cur.executemany("""
                INSERT INTO assignments (title, description, due_date)
                VALUES (%s, %s, %s)
            """, starter_assignments)

        conn.commit()

    finally:
        cur.close()
        conn.close()


# ==========================================
# ADMIN ACCESS CHECK
# ==========================================

def require_admin():

    if "admin_id" in session:
        return True

    if not require_login():
        return False

    if not ADMIN_EMAIL:
        flash("Admin email is not configured.")
        return False

    if session.get("user_email", "").lower() != ADMIN_EMAIL:
        flash("You do not have administrator access.")
        return False

    return True

@app.route("/courses")
def courses():
    if not require_login(): return redirect(url_for("login"))
    try: completed = get_completed_lessons(session["user_id"])
    except Exception as e:
        flash("Could not load progress: " + str(e)); completed = set()
    cards=[]
    for slug, course in COURSE_DATA.items():
        total=len(course["lessons"]); done=sum((slug,i) in completed for i in range(total))
        cards.append({
            "slug": slug,
            **course,
            "done": done,
            "total": total,
            "percent": int(done * 100 / total) if total else 0
        })
    return render_template("courses_functional.html", courses=cards)

@app.route("/lesson-quizzes")
def lesson_quizzes():
    if not require_login():
        return redirect(url_for("login"))

    quiz_items = []
    for slug, course in COURSE_DATA.items():
        for lesson_index, lesson in enumerate(course["lessons"]):
            quiz_items.append({
                "slug": slug,
                "course_title": course["title"],
                "lesson_index": lesson_index,
                "lesson_title": lesson[0]
            })

    return render_template("lesson_quizzes.html", quiz_items=quiz_items)

@app.route("/course/<slug>")
def course_detail(slug):
    if not require_login(): return redirect(url_for("login"))
    course=COURSE_DATA.get(slug)
    if not course: return "Course not found", 404
    completed=get_completed_lessons(session["user_id"])
    lessons=[{"index":i,"title":x[0],"content":x[1],"example":x[2],"done":(slug,i) in completed} for i,x in enumerate(course["lessons"])]
    try: selected=max(0,min(int(request.args.get("lesson",0)),len(lessons)-1))
    except ValueError: selected=0
    try:
        quiz_passed = is_lesson_quiz_passed(session["user_id"], slug, selected)
    except Exception:
        quiz_passed = session.get(f"lesson_quiz_passed:{slug}:{selected}", False)
    course_template_path = os.path.join(app.template_folder, "course_detail.html")
    with open(course_template_path, "r", encoding="utf-8") as course_template_file:
        course_template = course_template_file.read()
    return render_template_string(
        course_template,
        course=course,
        slug=slug,
        lessons=lessons,
        selected=selected,
        quiz_passed=quiz_passed
    )

def build_lesson_quiz(course_slug, lesson_index):
    course = COURSE_DATA.get(course_slug)
    if not course or lesson_index < 0 or lesson_index >= len(course["lessons"]):
        return None

    title, content, example = course["lessons"][lesson_index]

    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT id
            FROM admin_lessons
            WHERE course_slug=%s AND lesson_order=%s
            LIMIT 1
        """, (course_slug, lesson_index))
        admin_lesson = cur.fetchone()

        if admin_lesson:
            cur.execute("""
                SELECT question_text, option_a, option_b, option_c, option_d,
                       correct_option, explanation
                FROM lesson_quiz_questions
                WHERE lesson_id=%s
                ORDER BY id
                LIMIT 5
            """, (admin_lesson["id"],))
            rows = cur.fetchall()

            if len(rows) == 5:
                option_names = {"A": "option_a", "B": "option_b", "C": "option_c", "D": "option_d"}
                quiz = []
                for row in rows:
                    options = [row["option_a"], row["option_b"], row["option_c"], row["option_d"]]
                    correct_letter = str(row["correct_option"]).strip().upper()
                    quiz.append({
                        "question": row["question_text"],
                        "options": options,
                        "answer": {"A": 0, "B": 1, "C": 2, "D": 3}.get(correct_letter, 0),
                        "explanation": row["explanation"]
                    })
                cur.close()
                conn.close()
                return quiz

        cur.close()
        conn.close()
    except Exception:
        pass
    content_preview = content.strip()
    if len(content_preview) > 115:
        content_preview = content_preview[:112].rsplit(" ", 1)[0] + "..."
    example_preview = example.strip() or "Apply the concept in a practical quantum computing example."

    return [
        {
            "question": f"Which lesson is this quiz based on?",
            "options": [title, "A computer networking lesson", "A database administration lesson", "An operating systems lesson"],
            "answer": 0,
            "explanation": f"This quiz is for the lesson titled “{title}.”"
        },
        {
            "question": f"Which statement best describes the main lesson content?",
            "options": [content_preview, "It describes only computer hardware maintenance.", "It is about email account passwords.", "It discusses classical weather prediction."],
            "answer": 0,
            "explanation": "The first option summarizes the lesson content shown in the course."
        },
        {
            "question": f"Which of these is the practical key point for this lesson?",
            "options": [example_preview, "Delete all learning data.", "Use a completely unrelated topic.", "Skip every measurement."],
            "answer": 0,
            "explanation": "The key point is the example or practical statement listed for this lesson."
        },
        {
            "question": f"Which course contains this lesson?",
            "options": [course["title"], "Advanced Web Hosting", "Human Anatomy", "Classical Mechanics"],
            "answer": 0,
            "explanation": f"This lesson belongs to “{course['title']}.”"
        },
        {
            "question": f"True or false: The lesson is intended to teach concepts about “{title}.”",
            "options": ["True", "False"],
            "answer": 0,
            "explanation": "True: the lesson title identifies the concept being taught."
        }
    ]


@app.route("/course/<slug>/lesson/<int:lesson_index>/quiz", methods=["GET", "POST"])
def lesson_quiz(slug, lesson_index):
    if not require_login():
        return redirect(url_for("login"))

    course = COURSE_DATA.get(slug)
    if not course or lesson_index < 0 or lesson_index >= len(course["lessons"]):
        return "Lesson not found", 404

    quiz = build_lesson_quiz(slug, lesson_index)
    score = None
    passed = False
    answers = []

    if request.method == "POST":
        score = 0
        for index, question in enumerate(quiz):
            try:
                selected = int(request.form.get(f"question_{index}", "-1"))
            except (TypeError, ValueError):
                selected = -1
            answers.append(selected)
            if selected == question["answer"]:
                score += 1

        passed = score >= 4
        if passed:
            session[f"lesson_quiz_passed:{slug}:{lesson_index}"] = True
            try:
                save_lesson_quiz_result(session["user_id"], slug, lesson_index, score, True)
                mark_lesson_quiz_submitted(session["user_id"], slug, lesson_index)
            except Exception as error:
                flash("Quiz passed, but progress could not be saved: " + str(error))
            session[f"lesson_quiz_submitted_admin:{slug}:{lesson_index}"] = True
            flash("Quiz submitted to the admin. Lesson quiz passed! You can now mark the lesson as completed.")
        else:
            session[f"lesson_quiz_passed:{slug}:{lesson_index}"] = False
            try:
                save_lesson_quiz_result(session["user_id"], slug, lesson_index, score, False)
                mark_lesson_quiz_submitted(session["user_id"], slug, lesson_index)
            except Exception:
                pass
            session[f"lesson_quiz_submitted_admin:{slug}:{lesson_index}"] = True
            flash("Quiz submitted to the admin. You need 4 out of 5 answers to pass. Review and try again.")

    return render_template(
        "lesson_quiz.html",
        course=course,
        slug=slug,
        lesson_index=lesson_index,
        lesson=course["lessons"][lesson_index],
        quiz=quiz,
        score=score,
        passed=passed,
        answers=answers,
        submitted_to_admin=session.get(f"lesson_quiz_submitted_admin:{slug}:{lesson_index}", False)
    )


@app.route("/course/<slug>/lesson/<int:lesson_index>/quiz/submit-admin", methods=["POST"])
def submit_lesson_quiz_to_admin(slug, lesson_index):
    if not require_login():
        return redirect(url_for("login"))

    course = COURSE_DATA.get(slug)
    if not course or lesson_index < 0 or lesson_index >= len(course["lessons"]):
        return "Lesson not found", 404

    result = get_lesson_quiz_result(session["user_id"], slug, lesson_index)
    if not result:
        flash("Submit the quiz first so its score can be sent to the admin.")
        return redirect(url_for("lesson_quiz", slug=slug, lesson_index=lesson_index))

    save_lesson_quiz_result(
        session["user_id"],
        slug,
        lesson_index,
        result["score"],
        result["passed"]
    )

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            UPDATE lesson_quiz_results
            SET submitted_to_admin=TRUE,
                attempted_at=CURRENT_TIMESTAMP
            WHERE user_id=%s AND course_slug=%s AND lesson_index=%s
        """, (session["user_id"], slug, lesson_index))
        conn.commit()
    finally:
        cur.close()
        conn.close()

    session[f"lesson_quiz_submitted_admin:{slug}:{lesson_index}"] = True
    flash("Quiz result submitted to the admin for review.")

    return redirect(url_for("lesson_quiz", slug=slug, lesson_index=lesson_index))


@app.route("/finish-lesson/<slug>/<int:lesson_index>", methods=["POST"])
def finish_lesson(slug, lesson_index):

    if not require_login():
        return redirect(url_for("login"))

    course = COURSE_DATA.get(slug)

    if not course or lesson_index < 0 or lesson_index >= len(course["lessons"]):
        return "Lesson not found", 404

    mark_lesson_completed(session["user_id"], slug, lesson_index)

    flash("Lesson marked as completed!")

    return redirect(
        url_for("course_detail", slug=slug, lesson=lesson_index)
    )

@app.route("/course/<slug>/complete", methods=["POST"])
def complete_lesson(slug):
    if not require_login(): return redirect(url_for("login"))
    course=COURSE_DATA.get(slug)
    if not course: return "Course not found", 404
    index = -1
    try:
        index=int(request.form.get("lesson_index",-1))
        if index < 0 or index >= len(course["lessons"]): return "Invalid lesson", 400
        ensure_learning_tables()
        conn=get_db_connection(); cur=conn.cursor()
        cur.execute("INSERT IGNORE INTO lesson_progress (user_id,course_slug,lesson_index) VALUES (%s,%s,%s)",(session["user_id"],slug,index))
        conn.commit(); cur.close(); conn.close()
        flash("Lesson marked as completed!")
    except Exception as e: flash("Unable to save progress: "+str(e))
    return redirect(url_for("course_detail",slug=slug,lesson=index))


@app.route("/quantum-lab")
def quantum_lab():
    if not require_login(): return redirect(url_for("login"))
    return render_template("quantum_lab.html")

@app.route("/quantum-lab/complete", methods=["POST"])
def complete_quantum_lab():
    if not require_login():
        return redirect(url_for("login"))

    try:
        ensure_event_progress_table()
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO event_progress (user_id, event_key)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE completed_at = CURRENT_TIMESTAMP
        """, (session["user_id"], "quantum_lab"))
        conn.commit()
        flash("Quantum Lab event earned!")
    except Exception as error:
        flash(f"Unable to save Quantum Lab progress: {error}")
    finally:
        if "cur" in locals() and cur:
            cur.close()
        if "conn" in locals() and conn:
            conn.close()

    return redirect(url_for("events"))

@app.route("/quiz")
def quiz():
    if not require_login():
        return redirect(url_for("login"))

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">

    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">

        <title>Quantum Quiz | Quantum Education</title>

        <style>
            * {
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }

            body {
                min-height: 100vh;
                font-family: Arial, Helvetica, sans-serif;
                color: white;

                background:
                    radial-gradient(circle at 15% 20%, rgba(100,90,255,.20), transparent 30%),
                    radial-gradient(circle at 85% 75%, rgba(0,220,255,.12), transparent 30%),
                    #050816;
            }

            /* NAVBAR */

            nav {
                height: 75px;
                padding: 0 7%;

                display: flex;
                align-items: center;
                justify-content: space-between;

                background: rgba(5,8,22,.82);
                border-bottom: 1px solid rgba(255,255,255,.10);

                backdrop-filter: blur(20px);
            }

            .logo {
                font-size: 22px;
                font-weight: 700;
            }

            .logo span {
                color: #918cff;
            }

            .back-btn {
                color: #dddfff;
                text-decoration: none;

                padding: 10px 18px;

                border: 1px solid rgba(140,140,255,.4);
                border-radius: 10px;

                transition: .25s;
            }

            .back-btn:hover {
                background: rgba(120,120,255,.12);
                border-color: #918cff;
            }

            /* MAIN */

            .container {
                width: 86%;
                max-width: 1100px;
                margin: auto;

                padding: 60px 0 80px;
            }

            .tag {
                color: #918cff;

                font-size: 12px;
                font-weight: bold;
                letter-spacing: 3px;

                margin-bottom: 14px;
            }

            h1 {
                font-size: clamp(42px, 6vw, 70px);
                margin-bottom: 15px;
            }

            .intro {
                color: #aeb5d0;
                font-size: 18px;
                line-height: 1.7;

                max-width: 700px;
                margin-bottom: 40px;
            }

            /* QUIZ HEADER */

            .quiz-header {
                display: grid;
                grid-template-columns: 1fr 230px;
                gap: 20px;

                margin-bottom: 25px;
            }

            .info-box {
                padding: 25px;

                border-radius: 22px;

                background: rgba(255,255,255,.045);
                border: 1px solid rgba(255,255,255,.1);

                backdrop-filter: blur(18px);
            }

            .info-box h2 {
                margin-bottom: 10px;
            }

            .info-box p {
                color: #9da5c5;
                line-height: 1.6;
            }

            .score {
                display: flex;
                flex-direction: column;
                justify-content: center;
                align-items: center;

                text-align: center;
            }

            .score-number {
                font-size: 42px;
                font-weight: bold;
                color: #918cff;
            }

            .score-label {
                color: #858ca8;
                font-size: 13px;
            }

            /* PROGRESS */

            .progress-container {
                margin-bottom: 25px;
            }

            .progress-top {
                display: flex;
                justify-content: space-between;

                color: #9299b8;
                font-size: 13px;

                margin-bottom: 9px;
            }

            .progress {
                width: 100%;
                height: 9px;

                border-radius: 20px;

                background: rgba(255,255,255,.08);

                overflow: hidden;
            }

            .progress-bar {
                width: 20%;
                height: 100%;

                border-radius: 20px;

                background: linear-gradient(
                    90deg,
                    #746cff,
                    #36d9ff
                );

                transition: width .4s;
            }

            /* QUESTION */

            .question-card {
                padding: 35px;

                border-radius: 25px;

                background: rgba(255,255,255,.045);

                border: 1px solid rgba(255,255,255,.10);

                backdrop-filter: blur(20px);

                box-shadow:
                    0 25px 70px rgba(40,40,120,.15);
            }

            .question-number {
                color: #918cff;

                font-size: 13px;
                font-weight: bold;

                letter-spacing: 2px;

                margin-bottom: 15px;
            }

            .question {
                font-size: 25px;
                line-height: 1.5;

                margin-bottom: 28px;
            }

            /* OPTIONS */

            .options {
                display: grid;
                gap: 13px;
            }

            .option {
                position: relative;

                display: flex;
                align-items: center;

                gap: 15px;

                padding: 17px 20px;

                border-radius: 14px;

                border: 1px solid rgba(255,255,255,.09);

                background: rgba(255,255,255,.035);

                cursor: pointer;

                transition: .25s;
            }

            .option:hover {
                border-color: rgba(140,140,255,.6);

                background: rgba(120,120,255,.08);

                transform: translateX(4px);
            }

            .option input {
                display: none;
            }

            .letter {
                width: 36px;
                height: 36px;

                display: grid;
                place-items: center;

                border-radius: 10px;

                color: #a7a4ff;

                background: rgba(120,120,255,.10);

                border: 1px solid rgba(140,140,255,.25);

                font-weight: bold;

                flex-shrink: 0;
            }

            .option.selected {
                border-color: #8f8cff;

                background: rgba(100,90,255,.13);

                box-shadow:
                    0 0 25px rgba(100,100,255,.12);
            }

            .option.selected .letter {
                color: white;

                background: linear-gradient(
                    135deg,
                    #716aff,
                    #36d9ff
                );
            }

            /* BUTTONS */

            .actions {
                display: flex;
                justify-content: space-between;
                align-items: center;

                margin-top: 28px;
            }

            .hint {
                color: #8e95b4;
                font-size: 13px;
            }

            .next-btn {
                border: none;

                padding: 13px 24px;

                border-radius: 12px;

                color: white;

                font-weight: bold;

                cursor: pointer;

                background:
                    linear-gradient(
                        135deg,
                        #716aff,
                        #36aeea
                    );

                box-shadow:
                    0 10px 30px rgba(90,90,255,.22);

                transition: .25s;
            }

            .next-btn:hover {
                transform: translateY(-2px);

                box-shadow:
                    0 15px 35px rgba(90,90,255,.32);
            }

            /* RESULT */

            #result {
                display: none;

                text-align: center;

                padding: 50px 30px;
            }

            .result-icon {
                font-size: 70px;
                margin-bottom: 15px;
            }

            .result-score {
                font-size: 55px;
                font-weight: bold;

                color: #918cff;

                margin: 15px 0;
            }

            .result-message {
                color: #aeb5d0;
                margin-bottom: 25px;
            }

            .restart {
                border: 1px solid rgba(140,140,255,.4);

                background: rgba(100,100,255,.08);

                color: #d8d9ff;

                padding: 12px 22px;

                border-radius: 11px;

                cursor: pointer;
            }

            /* MOBILE */

            @media(max-width:700px) {

                nav {
                    padding: 0 5%;
                }

                .container {
                    width: 90%;
                    padding-top: 45px;
                }

                .quiz-header {
                    grid-template-columns: 1fr;
                }

                .question-card {
                    padding: 25px;
                }

                .question {
                    font-size: 21px;
                }

                .actions {
                    flex-direction: column;
                    gap: 18px;
                    align-items: stretch;
                }

                .next-btn {
                    width: 100%;
                }
            }

        </style>
    </head>

    <body>

        <nav>

            <div class="logo">
                Quantum <span>Education</span>
            </div>

            <a class="back-btn" href="{{ url_for('dashboard') }}">
                ← Dashboard
            </a>

        </nav>


        <main class="container">

            <div class="tag">
                TEST YOUR KNOWLEDGE
            </div>

            <h1>
                Quantum Quiz 🧠
            </h1>

            <p class="intro">
                Think you understand quantum computing?
                Let's put your knowledge to the test.
            </p>


            <!-- QUIZ HEADER -->

            <section class="quiz-header">

                <div class="info-box">

                    <h2>
                        ⚛️ Quantum Fundamentals
                    </h2>

                    <p>
                        5 questions · Beginner level ·
                        Test your understanding of qubits,
                        superposition and quantum gates.
                    </p>

                </div>

                <div class="info-box score">

                    <div class="score-number" id="score">
                        0
                    </div>

                    <div class="score-label">
                        CURRENT SCORE
                    </div>

                </div>

            </section>


            <!-- PROGRESS -->

            <div class="progress-container">

                <div class="progress-top">

                    <span id="progressText">
                        Question 1 of 5
                    </span>

                    <span>
                        20%
                    </span>

                </div>

                <div class="progress">

                    <div
                        class="progress-bar"
                        id="progressBar">
                    </div>

                </div>

            </div>


            <!-- QUIZ -->

            <section class="question-card" id="quizCard">

                <div
                    class="question-number"
                    id="questionNumber">
                    QUESTION 01
                </div>

                <div
                    class="question"
                    id="question">
                </div>

                <div
                    class="options"
                    id="options">
                </div>


                <div class="actions">

                    <div class="hint">
                        💡 Choose the answer you think is correct.
                    </div>

                    <button
                        class="next-btn"
                        onclick="nextQuestion()">
                        Next Question →
                    </button>

                </div>

            </section>


            <!-- RESULT -->

            <section
                class="question-card"
                id="result">

                <div class="result-icon">
                    🏆
                </div>

                <h2>
                    Quiz Complete!
                </h2>

                <div
                    class="result-score"
                    id="finalScore">
                    0/5
                </div>

                <p
                    class="result-message"
                    id="resultMessage">
                </p>

                <button
                    class="restart"
                    onclick="restartQuiz()">
                    🔄 Try Again
                </button>

            </section>

        </main>


        <script>

            const questions = [

                {
                    question:
                        "What is the basic unit of quantum information?",

                    options: [
                        "Bit",
                        "Qubit",
                        "Byte",
                        "Register"
                    ],

                    answer: 1
                },

                {
                    question:
                        "Which concept allows a quantum system to exist in multiple possible states at the same time?",

                    options: [
                        "Encryption",
                        "Superposition",
                        "Compilation",
                        "Networking"
                    ],

                    answer: 1
                },

                {
                    question:
                        "Which gate is commonly used to create a superposition from the |0⟩ state?",

                    options: [
                        "X Gate",
                        "Z Gate",
                        "Hadamard Gate",
                        "NOT Gate"
                    ],

                    answer: 2
                },

                {
                    question:
                        "What happens when a qubit is measured?",

                    options: [
                        "It always becomes |1⟩",
                        "It produces a classical measurement result",
                        "It becomes two qubits",
                        "It stops existing"
                    ],

                    answer: 1
                },

                {
                    question:
                        "Which phenomenon describes a strong quantum correlation between particles?",

                    options: [
                        "Superposition",
                        "Entanglement",
                        "Compilation",
                        "Encryption"
                    ],

                    answer: 1
                }

            ];


            let currentQuestion = 0;
            let score = 0;
            let selectedAnswer = null;


            function loadQuestion() {

                selectedAnswer = null;

                const q = questions[currentQuestion];

                document.getElementById("questionNumber").innerText =
                    "QUESTION " +
                    String(currentQuestion + 1).padStart(2, "0");

                document.getElementById("question").innerText =
                    q.question;

                document.getElementById("progressText").innerText =
                    "Question " +
                    (currentQuestion + 1) +
                    " of " +
                    questions.length;

                document.getElementById("progressBar").style.width =
                    ((currentQuestion + 1) / questions.length * 100) + "%";


                const optionsContainer =
                    document.getElementById("options");

                optionsContainer.innerHTML = "";


                q.options.forEach((option, index) => {

                    const div = document.createElement("div");

                    div.className = "option";

                    div.innerHTML = `
                        <div class="letter">
                            ${String.fromCharCode(65 + index)}
                        </div>

                        <div>
                            ${option}
                        </div>
                    `;


                    div.onclick = function() {

                        document
                            .querySelectorAll(".option")
                            .forEach(item =>
                                item.classList.remove("selected")
                            );

                        div.classList.add("selected");

                        selectedAnswer = index;
                    };


                    optionsContainer.appendChild(div);

                });

            }


            function nextQuestion() {

                if (selectedAnswer === null) {

                    alert(
                        "Please choose an answer first! 🧠"
                    );

                    return;
                }


                if (
                    selectedAnswer ===
                    questions[currentQuestion].answer
                ) {

                    score++;

                    document.getElementById("score").innerText =
                        score;

                }


                currentQuestion++;


                if (currentQuestion < questions.length) {

                    loadQuestion();

                } else {

                    showResult();

                }

            }


            function showResult() {

                document.getElementById("quizCard").style.display =
                    "none";

                document.getElementById("result").style.display =
                    "block";

                document.getElementById("finalScore").innerText =
                    score + "/" + questions.length;


                let message;

                if (score === 5) {

                    message =
                        "Perfect score! 🚀 You're officially a Quantum Master.";

                } else if (score >= 3) {

                    message =
                        "Great job! ⚛️ Your quantum knowledge is getting strong.";

                } else {

                    message =
                        "Nice attempt! 🧪 Keep learning and try again.";

                }


                document.getElementById("resultMessage").innerText =
                    message;

                fetch("{{ url_for('record_quiz_result') }}", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({
                        score: score,
                        total_questions: questions.length
                    })
                }).catch(function() {});

            }


            function restartQuiz() {

                currentQuestion = 0;
                score = 0;

                document.getElementById("score").innerText = "0";

                document.getElementById("result").style.display =
                    "none";

                document.getElementById("quizCard").style.display =
                    "block";

                loadQuestion();

            }


            loadQuestion();

        </script>

    </body>

    </html>
    """)

@app.route("/quiz/result", methods=["POST"])
def record_quiz_result():
    if not require_login():
        return redirect(url_for("login"))

    data = request.get_json(silent=True) or {}

    try:
        score = int(data.get("score", 0))
        total = int(data.get("total_questions", 0))
    except (TypeError, ValueError):
        return {"success": False}, 400

    if total <= 0:
        return {"success": False}, 400

    passed = score >= max(1, int(total * 0.6))
    ensure_quiz_tables()
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            INSERT INTO quiz_results
                (user_id, score, total_questions, passed)
            VALUES (%s, %s, %s, %s)
        """, (session["user_id"], score, total, passed))
        conn.commit()
    finally:
        cur.close()
        conn.close()

    return {"success": True, "passed": passed}

@app.route("/progress")
def progress():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">

    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">

        <title>Learning Progress | Quantum Education</title>

        <style>
            * {
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }

            body {
                min-height: 100vh;
                font-family: Arial, Helvetica, sans-serif;
                color: white;

                background:
                    radial-gradient(
                        circle at 15% 15%,
                        rgba(100,90,255,.20),
                        transparent 30%
                    ),
                    radial-gradient(
                        circle at 85% 75%,
                        rgba(0,220,255,.12),
                        transparent 30%
                    ),
                    #050816;

                overflow-x: hidden;
            }

            /* NAVBAR */

            nav {
                height: 75px;
                padding: 0 7%;

                display: flex;
                align-items: center;
                justify-content: space-between;

                background: rgba(5,8,22,.82);

                border-bottom: 1px solid rgba(255,255,255,.10);

                backdrop-filter: blur(20px);
            }

            .logo {
                font-size: 22px;
                font-weight: 700;
            }

            .logo span {
                color: #918cff;
            }

            .back-btn {
                color: #dddfff;
                text-decoration: none;

                padding: 10px 18px;

                border: 1px solid rgba(140,140,255,.4);

                border-radius: 10px;

                transition: .25s;
            }

            .back-btn:hover {
                background: rgba(120,120,255,.12);
                border-color: #918cff;
            }

            /* MAIN */

            .container {
                width: 86%;
                max-width: 1200px;

                margin: auto;

                padding: 60px 0 80px;
            }

            .tag {
                color: #918cff;

                font-size: 12px;
                font-weight: bold;

                letter-spacing: 3px;

                margin-bottom: 14px;
            }

            h1 {
                font-size: clamp(42px,6vw,70px);

                line-height: 1;

                margin-bottom: 18px;
            }

            .intro {
                color: #aeb5d0;

                font-size: 18px;

                line-height: 1.7;

                max-width: 720px;

                margin-bottom: 40px;
            }

            /* OVERVIEW */

            .overview {
                display: grid;

                grid-template-columns:
                    repeat(auto-fit,minmax(190px,1fr));

                gap: 18px;

                margin-bottom: 35px;
            }

            .stat {
                padding: 25px;

                border-radius: 20px;

                background: rgba(255,255,255,.045);

                border: 1px solid rgba(255,255,255,.10);

                backdrop-filter: blur(18px);

                transition: .3s;
            }

            .stat:hover {
                transform: translateY(-5px);

                border-color: rgba(140,140,255,.5);

                box-shadow:
                    0 20px 50px rgba(70,70,255,.15);
            }

            .stat-icon {
                font-size: 27px;

                margin-bottom: 15px;
            }

            .stat-number {
                font-size: 32px;

                font-weight: bold;

                color: #918cff;

                margin-bottom: 7px;
            }

            .stat-label {
                color: #8f96b5;

                font-size: 13px;
            }

            /* OVERALL PROGRESS */

            .overall {
                padding: 30px;

                border-radius: 24px;

                background: rgba(255,255,255,.045);

                border: 1px solid rgba(255,255,255,.10);

                backdrop-filter: blur(18px);

                margin-bottom: 35px;
            }

            .overall-top {
                display: flex;

                justify-content: space-between;

                align-items: center;

                margin-bottom: 18px;
            }

            .overall-title {
                font-size: 21px;

                font-weight: bold;
            }

            .percentage {
                color: #918cff;

                font-size: 25px;

                font-weight: bold;
            }

            .progress-track {
                width: 100%;

                height: 13px;

                border-radius: 20px;

                background: rgba(255,255,255,.08);

                overflow: hidden;
            }

            .progress-fill {
                width: 68%;

                height: 100%;

                border-radius: 20px;

                background:
                    linear-gradient(
                        90deg,
                        #716aff,
                        #36d9ff
                    );

                box-shadow:
                    0 0 20px rgba(100,120,255,.65);
            }

            .overall-bottom {
                display: flex;

                justify-content: space-between;

                color: #858ca8;

                font-size: 13px;

                margin-top: 10px;
            }

            /* COURSES */

            .section-title {
                font-size: 25px;

                margin-bottom: 22px;
            }

            .courses {
                display: grid;

                grid-template-columns:
                    repeat(auto-fit,minmax(300px,1fr));

                gap: 18px;

                margin-bottom: 40px;
            }

            .course {
                padding: 25px;

                border-radius: 20px;

                background: rgba(255,255,255,.045);

                border: 1px solid rgba(255,255,255,.10);

                backdrop-filter: blur(18px);
            }

            .course-top {
                display: flex;

                justify-content: space-between;

                align-items: center;

                margin-bottom: 14px;
            }

            .course-name {
                font-size: 17px;

                font-weight: bold;
            }

            .course-percent {
                color: #918cff;

                font-weight: bold;

                font-size: 14px;
            }

            .course-bar {
                height: 8px;

                width: 100%;

                background: rgba(255,255,255,.08);

                border-radius: 20px;

                overflow: hidden;

                margin-bottom: 10px;
            }

            .course-fill {
                height: 100%;

                border-radius: 20px;

                background:
                    linear-gradient(
                        90deg,
                        #716aff,
                        #36d9ff
                    );
            }

            .course-info {
                color: #858ca8;

                font-size: 12px;
            }

            /* QUIZ PERFORMANCE */

            .quiz-box {
                padding: 28px;

                border-radius: 23px;

                background: rgba(255,255,255,.045);

                border: 1px solid rgba(255,255,255,.10);

                backdrop-filter: blur(18px);

                margin-bottom: 40px;
            }

            .quiz-row {
                display: flex;

                justify-content: space-between;

                align-items: center;

                padding: 17px 0;

                border-bottom: 1px solid rgba(255,255,255,.07);
            }

            .quiz-row:last-child {
                border-bottom: none;
            }

            .quiz-topic {
                display: flex;

                align-items: center;

                gap: 12px;
            }

            .quiz-icon {
                width: 40px;
                height: 40px;

                display: grid;

                place-items: center;

                border-radius: 11px;

                background: rgba(120,120,255,.10);
            }

            .quiz-topic span {
                color: #9299b8;

                font-size: 12px;

                display: block;

                margin-top: 4px;
            }

            .quiz-score {
                color: #9cffc5;

                font-weight: bold;
            }

            /* JOURNEY */

            .journey {
                padding: 30px;

                border-radius: 23px;

                background: rgba(255,255,255,.045);

                border: 1px solid rgba(255,255,255,.10);

                backdrop-filter: blur(18px);
            }

            .timeline {
                position: relative;

                margin-top: 25px;

                padding-left: 30px;
            }

            .timeline::before {
                content: "";

                position: absolute;

                left: 8px;
                top: 0;
                bottom: 0;

                width: 2px;

                background:
                    linear-gradient(
                        to bottom,
                        #918cff,
                        rgba(145,140,255,.05)
                    );
            }

            .step {
                position: relative;

                padding-bottom: 28px;
            }

            .step:last-child {
                padding-bottom: 0;
            }

            .dot {
                position: absolute;

                left: -29px;
                top: 2px;

                width: 18px;
                height: 18px;

                border-radius: 50%;

                background: #716aff;

                border: 4px solid #10132b;

                box-shadow:
                    0 0 15px rgba(110,100,255,.7);
            }

            .step h3 {
                font-size: 16px;

                margin-bottom: 7px;
            }

            .step p {
                color: #9299b8;

                font-size: 13px;

                line-height: 1.5;
            }

            /* MOTIVATION */

            .motivation {
                margin-top: 35px;

                padding: 30px;

                border-radius: 23px;

                text-align: center;

                background:
                    linear-gradient(
                        135deg,
                        rgba(100,90,255,.11),
                        rgba(0,210,255,.06)
                    );

                border: 1px solid rgba(130,130,255,.15);
            }

            .motivation h2 {
                margin-bottom: 10px;
            }

            .motivation p {
                color: #aeb5d0;

                line-height: 1.6;
            }

            /* MOBILE */

            @media(max-width:650px) {

                nav {
                    padding: 0 5%;
                }

                .container {
                    width: 90%;

                    padding-top: 45px;
                }

                .overall-top {
                    align-items: flex-start;

                    gap: 15px;
                }

                .quiz-row {
                    gap: 15px;
                }

            }

        </style>
    </head>


    <body>

        <nav>

            <div class="logo">
                Quantum <span>Education</span>
            </div>

            <a
                class="back-btn"
                href="{{ url_for('dashboard') }}">
                ← Dashboard
            </a>

        </nav>


        <main class="container">


            <div class="tag">
                YOUR LEARNING ANALYTICS
            </div>


            <h1>
                Learning Progress 📈
            </h1>


            <p class="intro">
                Track your quantum computing journey, monitor your
                course completion, and see how your knowledge is growing.
            </p>


            <!-- QUICK STATS -->

            <section class="overview">


                <div class="stat">

                    <div class="stat-icon">
                        📚
                    </div>

                    <div class="stat-number">
                        6
                    </div>

                    <div class="stat-label">
                        Courses Completed
                    </div>

                </div>


                <div class="stat">

                    <div class="stat-icon">
                        🧠
                    </div>

                    <div class="stat-number">
                        86%
                    </div>

                    <div class="stat-label">
                        Average Quiz Score
                    </div>

                </div>


                <div class="stat">

                    <div class="stat-icon">
                        ⚡
                    </div>

                    <div class="stat-number">
                        720
                    </div>

                    <div class="stat-label">
                        XP Earned
                    </div>

                </div>


                <div class="stat">

                    <div class="stat-icon">
                        🏆
                    </div>

                    <div class="stat-number">
                        5
                    </div>

                    <div class="stat-label">
                        Badges Earned
                    </div>

                </div>


            </section>


            <!-- OVERALL -->

            <section class="overall">

                <div class="overall-top">

                    <div class="overall-title">
                        ⚛️ Overall Learning Progress
                    </div>

                    <div class="percentage">
                        68%
                    </div>

                </div>


                <div class="progress-track">

                    <div class="progress-fill"></div>

                </div>


                <div class="overall-bottom">

                    <span>
                        Quantum Beginner
                    </span>

                    <span>
                        Quantum Pioneer
                    </span>

                </div>

            </section>


            <!-- COURSE PROGRESS -->

            <h2 class="section-title">
                📚 Course Progress
            </h2>


            <section class="courses">


                <div class="course">

                    <div class="course-top">

                        <div class="course-name">
                            Quantum Computing Basics
                        </div>

                        <div class="course-percent">
                            100%
                        </div>

                    </div>

                    <div class="course-bar">
                        <div
                            class="course-fill"
                            style="width:100%">
                        </div>
                    </div>

                    <div class="course-info">
                        ✓ Completed
                    </div>

                </div>


                <div class="course">

                    <div class="course-top">

                        <div class="course-name">
                            Qubits
                        </div>

                        <div class="course-percent">
                            90%
                        </div>

                    </div>

                    <div class="course-bar">
                        <div
                            class="course-fill"
                            style="width:90%">
                        </div>
                    </div>

                    <div class="course-info">
                        Almost there!
                    </div>

                </div>


                <div class="course">

                    <div class="course-top">

                        <div class="course-name">
                            Superposition
                        </div>

                        <div class="course-percent">
                            75%
                        </div>

                    </div>

                    <div class="course-bar">
                        <div
                            class="course-fill"
                            style="width:75%">
                        </div>
                    </div>

                    <div class="course-info">
                        3 lessons remaining
                    </div>

                </div>


                <div class="course">

                    <div class="course-top">

                        <div class="course-name">
                            Entanglement
                        </div>

                        <div class="course-percent">
                            60%
                        </div>

                    </div>

                    <div class="course-bar">
                        <div
                            class="course-fill"
                            style="width:60%">
                        </div>
                    </div>

                    <div class="course-info">
                        In progress
                    </div>

                </div>


                <div class="course">

                    <div class="course-top">

                        <div class="course-name">
                            Quantum Gates
                        </div>

                        <div class="course-percent">
                            45%
                        </div>

                    </div>

                    <div class="course-bar">
                        <div
                            class="course-fill"
                            style="width:45%">
                        </div>
                    </div>

                    <div class="course-info">
                        Keep going!
                    </div>

                </div>


                <div class="course">

                    <div class="course-top">

                        <div class="course-name">
                            Quantum Algorithms
                        </div>

                        <div class="course-percent">
                            20%
                        </div>

                    </div>

                    <div class="course-bar">
                        <div
                            class="course-fill"
                            style="width:20%">
                        </div>
                    </div>

                    <div class="course-info">
                        Just getting started
                    </div>

                </div>


            </section>


            <!-- QUIZ PERFORMANCE -->

            <h2 class="section-title">
                🧠 Quiz Performance
            </h2>


            <section class="quiz-box">


                <div class="quiz-row">

                    <div class="quiz-topic">

                        <div class="quiz-icon">
                            ⚛️
                        </div>

                        <div>
                            Quantum Basics

                            <span>
                                5 questions
                            </span>
                        </div>

                    </div>

                    <div class="quiz-score">
                        90%
                    </div>

                </div>


                <div class="quiz-row">

                    <div class="quiz-topic">

                        <div class="quiz-icon">
                            🔮
                        </div>

                        <div>
                            Qubits & States

                            <span>
                                5 questions
                            </span>

                        </div>

                    </div>

                    <div class="quiz-score">
                        85%
                    </div>

                </div>


                <div class="quiz-row">

                    <div class="quiz-topic">

                        <div class="quiz-icon">
                            ⚡
                        </div>

                        <div>
                            Quantum Gates

                            <span>
                                10 questions
                            </span>

                        </div>

                    </div>

                    <div class="quiz-score">
                        83%
                    </div>

                </div>


            </section>


            <!-- JOURNEY -->

            <section class="journey">

                <h2>
                    🚀 Your Quantum Journey
                </h2>


                <div class="timeline">


                    <div class="step">

                        <div class="dot"></div>

                        <h3>
                            🌟 Started Learning
                        </h3>

                        <p>
                            You began your journey into the world
                            of quantum computing.
                        </p>

                    </div>


                    <div class="step">

                        <div class="dot"></div>

                        <h3>
                            ⚛️ Mastered Qubits
                        </h3>

                        <p>
                            You completed the fundamentals of
                            quantum information.
                        </p>

                    </div>


                    <div class="step">

                        <div class="dot"></div>

                        <h3>
                            🧠 First Quiz Completed
                        </h3>

                        <p>
                            You tested your knowledge and earned
                            your first quiz XP.
                        </p>

                    </div>


                    <div class="step">

                        <div class="dot"></div>

                        <h3>
                            🧪 Entered the Quantum Lab
                        </h3>

                        <p>
                            You started experimenting with
                            quantum gates and states.
                        </p>

                    </div>


                    <div class="step">

                        <div class="dot"></div>

                        <h3>
                            🚀 Next Goal: Quantum Pioneer
                        </h3>

                        <p>
                            Complete all core courses and unlock
                            your next achievement.
                        </p>

                    </div>


                </div>

            </section>


            <!-- MOTIVATION -->

            <section class="motivation">

                <h2>
                    🌌 Keep Exploring!
                </h2>

                <p>
                    Every lesson completed is another step deeper
                    into the quantum world. Keep experimenting,
                    keep questioning, and keep learning.
                </p>

            </section>


        </main>

    </body>

    </html>
    """)


# ==========================================
# STUDENT ASSIGNMENTS
# ==========================================

@app.route("/assignments")
def assignments():

    if not require_login():
        return redirect(url_for("login"))

    ensure_assignment_tables()

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    try:
        cur.execute("""
            SELECT
                a.id,
                a.title,
                a.description,
                a.due_date,
                s.id AS submission_id,
                s.answer,
                s.submitted_at

            FROM assignments a

            LEFT JOIN assignment_submissions s
                ON a.id = s.assignment_id
                AND s.user_id = %s

            WHERE a.is_active = TRUE

            ORDER BY a.due_date ASC
        """, (session["user_id"],))

        assignments_list = cur.fetchall()

    finally:
        cur.close()
        conn.close()

    return render_template(
        "assignments.html",
        assignments=assignments_list
    )


# ==========================================
# STUDENT SUBMISSION
# ==========================================

@app.route(
    "/submit-assignment/<int:assignment_id>",
    methods=["POST"]
)
def submit_assignment(assignment_id):

    if not require_login():
        return redirect(url_for("login"))

    answer = request.form.get("answer", "").strip()

    if not answer:
        flash("Please enter your assignment answer.")
        return redirect(url_for("assignments"))

    ensure_assignment_tables()

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            SELECT id
            FROM assignments
            WHERE id = %s AND is_active = TRUE
        """, (assignment_id,))

        assignment = cur.fetchone()

        if not assignment:
            flash("Assignment not found.")
            return redirect(url_for("assignments"))

        cur.execute("""
            INSERT INTO assignment_submissions
                (assignment_id, user_id, answer)
            VALUES (%s, %s, %s)

            ON DUPLICATE KEY UPDATE
                answer = VALUES(answer),
                submitted_at = CURRENT_TIMESTAMP
        """, (
            assignment_id,
            session["user_id"],
            answer
        ))

        conn.commit()
        flash("Assignment submitted successfully!")

    except Exception as error:
        conn.rollback()
        flash("Submission failed: " + str(error))

    finally:
        cur.close()
        conn.close()

    return redirect(url_for("assignments"))


# ==========================================
# ADMIN ASSIGNMENT MANAGEMENT
# ==========================================

@app.route("/admin/assignments", methods=["GET", "POST"])
def admin_assignments():

    if not require_admin():
        return redirect(url_for("login"))

    ensure_assignment_tables()

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    try:

        if request.method == "POST":

            title = request.form.get("title", "").strip()
            description = request.form.get(
                "description", ""
            ).strip()
            due_date = request.form.get("due_date", "").strip()

            if not title or not description or not due_date:
                flash("Please fill in all assignment fields.")

            else:
                try:
                    date.fromisoformat(due_date)

                    cur.execute("""
                        INSERT INTO assignments
                            (title, description, due_date)
                        VALUES (%s, %s, %s)
                    """, (title, description, due_date))

                    conn.commit()
                    flash("Assignment created successfully!")

                except ValueError:
                    flash("Please enter a valid due date.")

        cur.execute("""
            SELECT
                a.*,
                COUNT(s.id) AS submission_count

            FROM assignments a

            LEFT JOIN assignment_submissions s
                ON a.id = s.assignment_id

            GROUP BY
                a.id,
                a.title,
                a.description,
                a.due_date,
                a.created_at,
                a.is_active

            ORDER BY a.id DESC
        """)

        assignments_list = cur.fetchall()

    finally:
        cur.close()
        conn.close()

    return render_template(
        "admin_assignments.html",
        assignments=assignments_list
    )


# ==========================================
# ADMIN EDIT ASSIGNMENT
# ==========================================

@app.route(
    "/admin/edit-assignment/<int:assignment_id>",
    methods=["GET", "POST"]
)
def edit_assignment(assignment_id):

    if not require_admin():
        return redirect(url_for("login"))

    ensure_assignment_tables()

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    try:

        if request.method == "POST":

            title = request.form.get("title", "").strip()
            description = request.form.get(
                "description", ""
            ).strip()
            due_date = request.form.get("due_date", "").strip()

            if not title or not description or not due_date:
                flash("All fields are required.")

            else:
                try:
                    date.fromisoformat(due_date)

                    cur.execute("""
                        UPDATE assignments

                        SET title = %s,
                            description = %s,
                            due_date = %s

                        WHERE id = %s
                    """, (
                        title,
                        description,
                        due_date,
                        assignment_id
                    ))

                    conn.commit()
                    flash("Assignment updated successfully!")

                    return redirect(url_for("admin_assignments"))

                except ValueError:
                    flash("Invalid due date.")

        cur.execute("""
            SELECT *
            FROM assignments
            WHERE id = %s
        """, (assignment_id,))

        assignment = cur.fetchone()

        if not assignment:
            flash("Assignment not found.")
            return redirect(url_for("admin_assignments"))

    finally:
        cur.close()
        conn.close()

    return render_template(
        "edit_assignment.html",
        assignment=assignment
    )


# ==========================================
# ADMIN DELETE ASSIGNMENT
# ==========================================

@app.route(
    "/admin/delete-assignment/<int:assignment_id>",
    methods=["POST"]
)
def delete_assignment(assignment_id):

    if not require_admin():
        return redirect(url_for("login"))

    ensure_assignment_tables()

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            DELETE FROM assignments
            WHERE id = %s
        """, (assignment_id,))

        conn.commit()

        if cur.rowcount:
            flash("Assignment deleted successfully.")
        else:
            flash("Assignment not found.")

    finally:
        cur.close()
        conn.close()

    return redirect(url_for("admin_assignments"))


# ==========================================
# ADMIN VIEW STUDENT SUBMISSIONS
# ==========================================

@app.route(
    "/admin/assignment-submissions/<int:assignment_id>"
)
def admin_assignment_submissions(assignment_id):

    if not require_admin():
        return redirect(url_for("login"))

    ensure_assignment_tables()

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    try:
        cur.execute("""
            SELECT
                a.title,
                a.due_date
            FROM assignments a
            WHERE a.id = %s
        """, (assignment_id,))

        assignment = cur.fetchone()

        if not assignment:
            flash("Assignment not found.")
            return redirect(url_for("admin_assignments"))

        cur.execute("""
            SELECT
                u.full_name,
                u.email,
                s.answer,
                s.submitted_at

            FROM assignment_submissions s

            JOIN users u
                ON u.id = s.user_id

            WHERE s.assignment_id = %s

            ORDER BY s.submitted_at DESC
        """, (assignment_id,))

        submissions = cur.fetchall()

    finally:
        cur.close()
        conn.close()

    return render_template(
        "admin_submissions.html",
        assignment=assignment,
        submissions=submissions
    )

# =========================================================
# EVENTS
# =========================================================

def ensure_event_progress_table():
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS event_progress (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                event_key VARCHAR(80) NOT NULL,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY unique_event_progress (user_id, event_key)
            )
        """)
        conn.commit()
    finally:
        cur.close()
        conn.close()


def get_completed_events(user_id):
    ensure_event_progress_table()
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            SELECT event_key
            FROM event_progress
            WHERE user_id = %s
        """, (user_id,))
        return {row[0] for row in cur.fetchall()}
    finally:
        cur.close()
        conn.close()


@app.route("/events")
def events():
    if "user_id" not in session:
        return redirect(url_for("login"))

    try:
        completed_courses = get_completed_courses(session["user_id"])
        passed_quizzes = get_passed_quizzes(session["user_id"])
        completed_events = get_completed_events(session["user_id"])
    except Exception as error:
        flash(f"Unable to load event progress: {error}")
        completed_courses = 0
        passed_quizzes = 0
        completed_events = set()

    return render_template(
        "events.html",
        completed_courses=completed_courses,
        passed_quizzes=passed_quizzes,
        completed_events=completed_events
    )

@app.route("/announcements")
def announcements():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">

    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">

        <title>Announcements | Quantum Education</title>

        <style>
            * {
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }

            body {
                min-height: 100vh;
                font-family: Arial, Helvetica, sans-serif;
                color: white;

                background:
                    radial-gradient(
                        circle at 15% 20%,
                        rgba(91, 80, 255, 0.20),
                        transparent 30%
                    ),
                    radial-gradient(
                        circle at 85% 75%,
                        rgba(0, 210, 255, 0.12),
                        transparent 30%
                    ),
                    #050816;
            }

            /* NAVBAR */

            nav {
                height: 75px;
                padding: 0 7%;

                display: flex;
                align-items: center;
                justify-content: space-between;

                background: rgba(5, 8, 22, 0.82);
                border-bottom: 1px solid rgba(255,255,255,0.10);

                backdrop-filter: blur(20px);
            }

            .logo {
                font-size: 22px;
                font-weight: 700;
            }

            .logo span {
                color: #8f8cff;
            }

            .back-btn {
                color: #d8d9ff;
                text-decoration: none;

                padding: 10px 18px;

                border: 1px solid rgba(140,140,255,0.4);
                border-radius: 10px;

                transition: 0.25s;
            }

            .back-btn:hover {
                background: rgba(120,120,255,0.12);
                border-color: #8f8cff;
            }

            /* MAIN */

            .container {
                width: 86%;
                max-width: 1150px;

                margin: auto;
                padding: 65px 0;
            }

            .tag {
                color: #8f8cff;
                font-size: 12px;
                letter-spacing: 3px;
                font-weight: bold;

                margin-bottom: 15px;
            }

            h1 {
                font-size: clamp(42px, 6vw, 72px);
                line-height: 1.05;

                margin-bottom: 18px;
            }

            .intro {
                color: #aeb5d0;
                font-size: 18px;
                line-height: 1.7;

                max-width: 720px;
                margin-bottom: 45px;
            }

            /* ANNOUNCEMENTS */

            .announcement-list {
                display: grid;
                gap: 20px;
            }

            .announcement {
                position: relative;

                padding: 28px;

                border-radius: 22px;

                border: 1px solid rgba(255,255,255,0.10);

                background: rgba(255,255,255,0.045);

                backdrop-filter: blur(18px);

                transition: 0.3s;

                overflow: hidden;
            }

            .announcement::before {
                content: "";

                position: absolute;

                left: 0;
                top: 0;
                bottom: 0;

                width: 4px;

                background: linear-gradient(
                    to bottom,
                    #8f8cff,
                    #36d9ff
                );
            }

            .announcement:hover {
                transform: translateX(6px);

                border-color: rgba(140,140,255,0.55);

                box-shadow:
                    0 18px 50px rgba(70,70,255,0.16);
            }

            .announcement-header {
                display: flex;
                justify-content: space-between;
                align-items: flex-start;

                gap: 20px;

                margin-bottom: 14px;
            }

            .announcement-title {
                display: flex;
                align-items: center;
                gap: 12px;
            }

            .icon {
                width: 45px;
                height: 45px;

                display: grid;
                place-items: center;

                border-radius: 13px;

                background: rgba(120,120,255,0.12);

                font-size: 22px;
            }

            h2 {
                font-size: 21px;
            }

            .date {
                color: #8f8cff;

                font-size: 12px;
                font-weight: bold;

                white-space: nowrap;
            }

            .announcement p {
                color: #aeb5d0;

                line-height: 1.7;

                margin-left: 57px;
            }

            .important {
                display: inline-block;

                margin-top: 18px;
                margin-left: 57px;

                padding: 6px 12px;

                border-radius: 20px;

                font-size: 11px;
                font-weight: bold;

                color: #ffd27d;

                background: rgba(255,190,80,0.10);

                border: 1px solid rgba(255,190,80,0.15);
            }

            /* EMPTY / INFO */

            .notice {
                margin-top: 30px;

                padding: 20px;

                border-radius: 16px;

                background: rgba(100,100,255,0.06);

                border: 1px solid rgba(130,130,255,0.12);

                color: #aeb5d0;

                text-align: center;
            }

            /* MOBILE */

            @media (max-width: 650px) {

                nav {
                    padding: 0 5%;
                }

                .container {
                    width: 90%;
                    padding: 45px 0;
                }

                .announcement-header {
                    flex-direction: column;
                }

                .announcement p {
                    margin-left: 0;
                }

                .important {
                    margin-left: 0;
                }

                .date {
                    margin-left: 57px;
                }
            }

        </style>
    </head>

    <body>

        <nav>

            <div class="logo">
                Quantum <span>Education</span>
            </div>

            <a class="back-btn" href="{{ url_for('dashboard') }}">
                ← Dashboard
            </a>

        </nav>


        <main class="container">

            <div class="tag">
                QUANTUM EDUCATION · UPDATES
            </div>

            <h1>
                Announcements.
            </h1>

            <p class="intro">
                Stay updated with important academic information,
                quantum learning activities, workshops and platform updates.
            </p>


            <section class="announcement-list">


                <!-- ANNOUNCEMENT 1 -->

                <article class="announcement">

                    <div class="announcement-header">

                        <div class="announcement-title">

                            <div class="icon">
                                📢
                            </div>

                            <h2>
                                Quantum Learning Platform Launched
                            </h2>

                        </div>

                        <div class="date">
                            SEPTEMBER 15
                        </div>

                    </div>

                    <p>
                        Welcome to Quantum Education. Explore quantum
                        computing concepts, interactive learning activities,
                        quizzes and your personal learning progress.
                    </p>

                    <span class="important">
                        NEW
                    </span>

                </article>


                <!-- ANNOUNCEMENT 2 -->

                <article class="announcement">

                    <div class="announcement-header">

                        <div class="announcement-title">

                            <div class="icon">
                                🧪
                            </div>

                            <h2>
                                Interactive Quantum Lab Available
                            </h2>

                        </div>

                        <div class="date">
                            SEPTEMBER 16
                        </div>

                    </div>

                    <p>
                        Students can now experiment with quantum states
                        and explore basic quantum gates through the
                        Interactive Quantum Lab.
                    </p>

                </article>


                <!-- ANNOUNCEMENT 3 -->

                <article class="announcement">

                    <div class="announcement-header">

                        <div class="announcement-title">

                            <div class="icon">
                                🧠
                            </div>

                            <h2>
                                Quantum Quiz Challenge
                            </h2>

                        </div>

                        <div class="date">
                            SEPTEMBER 21
                        </div>

                    </div>

                    <p>
                        A new quantum computing quiz challenge is coming.
                        Test your knowledge and track your performance
                        through the learning dashboard.
                    </p>

                </article>


                <!-- ANNOUNCEMENT 4 -->

                <article class="announcement">

                    <div class="announcement-header">

                        <div class="announcement-title">

                            <div class="icon">
                                ⚛️
                            </div>

                            <h2>
                                New Quantum Course Content
                            </h2>

                        </div>

                        <div class="date">
                            SEPTEMBER 25
                        </div>

                    </div>

                    <p>
                        Additional learning material covering qubits,
                        superposition, entanglement and quantum gates
                        will be added to the platform.
                    </p>

                </article>


            </section>


            <div class="notice">
                💡 Check this page regularly for new Quantum Education updates.
            </div>

        </main>

    </body>

    </html>
    """)

def get_completed_courses(user_id):

    ensure_learning_tables()

    completed = 0
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT course_slug, COUNT(DISTINCT lesson_index)
        FROM lesson_progress
        WHERE user_id = %s
        GROUP BY course_slug
    """, (user_id,))

    progress = cur.fetchall()
    cur.close()
    conn.close()

    for slug, completed_lessons in progress:
        course = COURSE_DATA.get(slug)

        if course and completed_lessons >= len(course["lessons"]):
            completed += 1

    return completed


def ensure_quiz_tables():
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS quiz_results (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                score INT NOT NULL,
                total_questions INT NOT NULL,
                passed BOOLEAN NOT NULL,
                attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
    finally:
        cur.close()
        conn.close()


def mark_lesson_quiz_submitted(user_id, course_slug, lesson_index):
    ensure_learning_tables()

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            UPDATE lesson_quiz_results
            SET submitted_to_admin=TRUE,
                attempted_at=CURRENT_TIMESTAMP
            WHERE user_id=%s AND course_slug=%s AND lesson_index=%s
        """, (user_id, course_slug, lesson_index))
        conn.commit()
    finally:
        cur.close()
        conn.close()


def get_submitted_quizzes(user_id):
    ensure_learning_tables()

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            SELECT COUNT(*)
            FROM lesson_quiz_results
            WHERE user_id = %s AND submitted_to_admin = TRUE
        """, (user_id,))
        result = cur.fetchone()
        return int(result[0]) if result else 0
    finally:
        cur.close()
        conn.close()


def get_passed_quizzes(user_id):
    ensure_quiz_tables()
    ensure_learning_tables()

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            SELECT COUNT(*)
            FROM quiz_results
            WHERE user_id = %s AND passed = TRUE
        """, (user_id,))
        general_passed = cur.fetchone()[0] or 0

        cur.execute("""
            SELECT COUNT(*)
            FROM lesson_quiz_results
            WHERE user_id = %s AND passed = TRUE
        """, (user_id,))
        lesson_passed = cur.fetchone()[0] or 0

        return int(general_passed) + int(lesson_passed)

    finally:
        cur.close()
        conn.close()



@app.route("/achievements")
def achievements():

    user_id = session.get("user_id")

    if not user_id:
        flash("Please login to view your achievements.")
        return redirect(url_for("login"))

    try:
        completed_courses = get_completed_courses(user_id)
        passed_quizzes = get_passed_quizzes(user_id)
        submitted_quizzes = get_submitted_quizzes(user_id)
    except Exception as error:
        flash(f"Unable to load achievements: {error}")
        completed_courses = 0
        passed_quizzes = 0
        submitted_quizzes = 0

    earned_achievements = []

    if completed_courses >= 1:
        earned_achievements.append("First Steps")

    if submitted_quizzes >= 1:
        earned_achievements.append("Quiz Master")

    if completed_courses >= 3:
        earned_achievements.append("Knowledge Seeker")

    if completed_courses >= 5:
        earned_achievements.append("Quantum Explorer")

    achievements_template_path = os.path.join(app.template_folder, "achievements.html")
    with open(achievements_template_path, "r", encoding="utf-8") as achievements_template_file:
        achievements_template = achievements_template_file.read()
    return render_template_string(
        achievements_template,
        achievements=earned_achievements,
        completed_courses=completed_courses,
        passed_quizzes=passed_quizzes,
        submitted_quizzes=submitted_quizzes
    )

@app.route(
    "/forgot_password",
    methods=["GET", "POST"]
)
def forgot_password():

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        if not email:

            flash(
                "Please enter your email address."
            )

            return redirect(
                url_for("forgot_password")
            )

        conn = None
        cursor = None

        try:

            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT id
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

            if not user:

                flash(
                    "Email address was not found."
                )

                return redirect(
                    url_for("forgot_password")
                )

            

            otp = str(
                random.randint(
                    100000,
                    999999
                )
            )

            session["otp"] = otp
            session["email"] = email
            session["otp_created_at"] = time.time()



            send_otp(
                email,
                otp
            )

            flash(
                "OTP sent to your email. Please check your inbox."
            )

            return redirect(
                url_for("verify_otp")
            )

        except mysql.connector.Error as error:

            flash(
                f"Database error: {error.msg}"
            )

            return redirect(
                url_for("forgot_password")
            )

        except Exception as error:

            flash(
                f"Email error: {error}"
            )

            return redirect(
                url_for("forgot_password")
            )

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

    return render_template(
        "forgot_password.html"
    )



@app.route(
    "/verify_otp",
    methods=["GET", "POST"]
)
def verify_otp():

    if request.method == "POST":

        entered_otp = request.form.get(
            "otp", ""
        ).strip()

        stored_otp = session.get(
            "otp"
        )
        otp_created_at = session.get("otp_created_at")
        otp_is_valid = (
            stored_otp
            and otp_created_at
            and time.time() - float(otp_created_at) <= 300
        )

        if (
            otp_is_valid
            and entered_otp == stored_otp
        ):

            session["otp_verified"] = True

            flash(
                "OTP verified successfully."
            )

            return redirect(
                url_for("reset_password")
            )

        flash(
            "Invalid OTP. Please try again."
        )

        return redirect(
            url_for("verify_otp")
        )

    return render_template(
        "verify_otp.html"
    )



@app.route(
    "/reset_password",
    methods=["GET", "POST"]
)
def reset_password():


    if not session.get("otp_verified"):

        flash(
            "Please verify your OTP first."
        )

        return redirect(
            url_for("forgot_password")
        )

    if request.method == "POST":

        email = session.get(
            "email", ""
        )

        new_password = request.form.get(
            "new_password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not email:

            flash(
                "Email information is missing. Please restart password reset."
            )

            return redirect(
                url_for("forgot_password")
            )

        if not new_password or not confirm_password:

            flash(
                "Please fill in all password fields."
            )

            return redirect(
                url_for("reset_password")
            )

        if new_password != confirm_password:

            flash(
                "Passwords do not match. Please try again."
            )

            return redirect(
                url_for("reset_password")
            )

        conn = None
        cursor = None

        try:

            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                UPDATE users
                SET password = %s
                WHERE email = %s
                """,
                (
                    generate_password_hash(new_password),
                    email
                )
            )

            conn.commit()

            if cursor.rowcount == 0:

                flash(
                    "Email address was not found."
                )

                return redirect(
                    url_for("reset_password")
                )



            session.pop(
                "otp",
                None
            )

            session.pop(
                "email",
                None
            )

            session.pop(
                "otp_verified",
                None
            )
            session.pop(
                "otp_created_at",
                None
            )

            flash(
                "Password reset successful! Please login."
            )

            return redirect(
                url_for("login")
            )

        except mysql.connector.Error as error:

            if conn:
                conn.rollback()

            flash(
                f"Database error: {error.msg}"
            )

            return redirect(
                url_for("reset_password")
            )

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

    return render_template(
        "reset_password.html"
    )



@app.route("/logout")
def logout():

    session.clear()

    flash(
        "You have been logged out."
    )

    return redirect(
        url_for("login")
    )


@app.errorhandler(500)
def internal_server_error(error):
    app.logger.exception("Internal server error")
    page = render_template(
        "error.html",
        error_title="Something went wrong",
        error_message="The server could not complete this request. Please try again."
    )
    return page, 500



@app.route("/debug/templates")
def debug_templates():

    if not app.debug:

        return "Debug page available only in development mode."

    template_folder = app.template_folder

    if not os.path.exists(
        template_folder
    ):

        return (
            "<h1>Templates folder NOT FOUND</h1>"
            f"<p>Expected location:</p>"
            f"<pre>{template_folder}</pre>"
        )

    files = os.listdir(
        template_folder
    )

    html_files = [
        file
        for file in files
        if file.lower().endswith(".html")
    ]

    html_files.sort()

    return """
    <h1>Quantum Education - Templates</h1>

    <p><strong>Templates folder:</strong></p>

    <pre>{}</pre>

    <h2>HTML files Flask can see:</h2>

    <ul>
        {}
    </ul>
    """.format(
        template_folder,
        "".join(
            f"<li>{file}</li>"
            for file in html_files
        )
    )


if __name__ == "__main__":

    print()
    print("=" * 60)
    print("QUANTUM EDUCATION")
    print("=" * 60)

    print(
        "App folder:"
    )

    print(
        BASE_DIR
    )

    print()

    print(
        "Templates folder:"
    )

    print(
        app.template_folder
    )

    print()

    if os.path.exists(
        app.template_folder
    ):

        print(
            "Templates Flask can see:"
        )

        for file in sorted(
            os.listdir(
                app.template_folder
            )
        ):

            if file.lower().endswith(".html"):

                print(
                    "  OK",
                    file
                )

    else:

        print(
            "❌ ERROR: templates folder does not exist!"
        )

        print(
            "Create a folder named 'templates' next to app.py."
        )

    print(
        "=" * 60
    )

    app.run(
        debug=os.getenv("FLASK_DEBUG", "0") == "1"
    )