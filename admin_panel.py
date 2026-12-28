
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
import re


def create_admin_blueprint(get_db_connection, course_data):

    admin = Blueprint("admin", __name__, url_prefix="/admin")

    def admin_required():
        return "admin_id" in session

    def db():
        return get_db_connection()

    tables_ready = False

    # =====================================================
    # DATABASE TABLES
    # =====================================================

    def ensure_admin_tables():
        nonlocal tables_ready

        if tables_ready:
            return

        conn = db()
        cur = conn.cursor()

        try:
            cur.execute("""CREATE TABLE IF NOT EXISTS admins (
                id INT AUTO_INCREMENT PRIMARY KEY,
                full_name VARCHAR(120) NOT NULL,
                email VARCHAR(255) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                is_active TINYINT(1) NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")

            cur.execute("""CREATE TABLE IF NOT EXISTS admin_courses (
                slug VARCHAR(80) PRIMARY KEY,
                title VARCHAR(200) NOT NULL,
                icon VARCHAR(20) DEFAULT '📘',
                description TEXT
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")

            cur.execute("""CREATE TABLE IF NOT EXISTS admin_lessons (
                id INT AUTO_INCREMENT PRIMARY KEY,
                course_slug VARCHAR(80) NOT NULL,
                lesson_order INT NOT NULL,
                title VARCHAR(255) NOT NULL,
                content LONGTEXT NOT NULL,
                example LONGTEXT,
                INDEX idx_course_order(course_slug, lesson_order)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")

            cur.execute("""CREATE TABLE IF NOT EXISTS lesson_quiz_questions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                lesson_id INT NOT NULL,
                question_text TEXT NOT NULL,
                option_a VARCHAR(500) NOT NULL,
                option_b VARCHAR(500) NOT NULL,
                option_c VARCHAR(500) NOT NULL,
                option_d VARCHAR(500) NOT NULL,
                correct_option CHAR(1) NOT NULL,
                explanation TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_lesson_quiz (lesson_id),
                CONSTRAINT fk_quiz_lesson
                    FOREIGN KEY (lesson_id)
                    REFERENCES admin_lessons(id)
                    ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")

            cur.execute("SELECT COUNT(*) FROM admin_courses")

            if cur.fetchone()[0] == 0:

                for slug, course in course_data.items():

                    cur.execute(
                        """INSERT INTO admin_courses
                        (slug,title,icon,description)
                        VALUES(%s,%s,%s,%s)""",
                        (
                            slug,
                            course.get("title", slug),
                            course.get("icon", "📘"),
                            course.get("description", "")
                        )
                    )

                    for order, lesson in enumerate(course.get("lessons", [])):

                        cur.execute(
                            """INSERT INTO admin_lessons
                            (course_slug,lesson_order,title,content,example)
                            VALUES(%s,%s,%s,%s,%s)""",
                            (
                                slug,
                                order,
                                lesson[0],
                                lesson[1],
                                lesson[2] if len(lesson) > 2 else ""
                            )
                        )

            cur.execute("""
                SELECT id, title, content, example
                FROM admin_lessons
            """)
            lessons = cur.fetchall()

            for lesson_id, title, content, example in lessons:
                cur.execute(
                    "SELECT COUNT(*) FROM lesson_quiz_questions WHERE lesson_id=%s",
                    (lesson_id,)
                )

                if cur.fetchone()[0] == 0:
                    quiz_text = (content or "").strip()
                    key_point = (example or "").strip() or "The lesson example explains the main concept."
                    questions = [
                        (title, "The lesson topic", "Unrelated history", "Unrelated sports", "Unrelated cooking", "A", "The lesson quiz is about " + title + "."),
                        ("Which statement is part of this lesson?", quiz_text[:500] or "The lesson explains its topic.", "It is about gardening.", "It is about cooking recipes.", "It is about ocean fishing.", "A", "This is the key lesson statement."),
                        ("Which example or key point belongs to this lesson?", key_point[:500] or "Use the lesson example.", "A cooking recipe", "A music concert", "A football score", "A", "The first option is the practical lesson key point."),
                        ("How should a student approach this lesson?", "Read it and complete the quiz.", "Skip all examples.", "Ignore the lesson.", "Guess every answer.", "A", "Studying the lesson and answering carefully is the correct approach."),
                        ("A 5-question quiz is available after this lesson.", "True", "False", "Not sure", "Sometimes", "A", "Each lesson includes a five-question quiz.")
                    ]

                    cur.executemany("""
                        INSERT INTO lesson_quiz_questions
                        (lesson_id,question_text,option_a,option_b,option_c,option_d,correct_option,explanation)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                    """, [(lesson_id,) + question for question in questions])

            conn.commit()

        finally:
            cur.close()
            conn.close()

        tables_ready = True
        load_courses()

    # =====================================================
    # LOAD COURSES
    # =====================================================

    def load_courses():

        conn = db()
        cur = conn.cursor(dictionary=True)

        try:
            cur.execute(
                "SELECT slug,title,icon,description FROM admin_courses ORDER BY title"
            )

            courses = cur.fetchall()

            if not courses:
                return

            updated = {}

            for c in courses:

                cur.execute(
                    """SELECT title,content,example
                    FROM admin_lessons
                    WHERE course_slug=%s
                    ORDER BY lesson_order,id""",
                    (c["slug"],)
                )

                lessons = cur.fetchall()

                updated[c["slug"]] = {
                    "title": c["title"],
                    "icon": c["icon"] or "📘",
                    "description": c["description"] or "",
                    "lessons": [
                        (
                            x["title"],
                            x["content"],
                            x["example"] or ""
                        )
                        for x in lessons
                    ]
                }

            course_data.clear()
            course_data.update(updated)

        finally:
            cur.close()
            conn.close()

    # =====================================================
    # ADMIN LOGIN
    # =====================================================

    @admin.route("/login", methods=["GET", "POST"])
    def login():

        ensure_admin_tables()

        if request.method == "POST":

            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            conn = cur = None

            try:
                conn = db()
                cur = conn.cursor(dictionary=True)

                cur.execute(
                    """SELECT id,full_name,email,password_hash
                    FROM admins
                    WHERE email=%s AND is_active=1""",
                    (email,)
                )

                row = cur.fetchone()

                if row and check_password_hash(row["password_hash"], password):

                    for key in ("user_id", "user_name", "user_email"):
                        session.pop(key, None)

                    session["admin_id"] = row["id"]
                    session["admin_name"] = row["full_name"]
                    session["admin_email"] = row["email"]

                    return redirect(url_for("admin.dashboard"))

                flash("Invalid administrator credentials.", "error")

            except Exception:
                flash("Unable to sign in. Check your database setup.", "error")

            finally:
                if cur:
                    cur.close()
                if conn:
                    conn.close()

        return render_template("admin_login.html")

    # =====================================================
    # ADMIN DASHBOARD
    # =====================================================

    @admin.route("/")
    def dashboard():

        if not admin_required():
            return redirect(url_for("admin.login"))

        stats = {
            "students": 0,
            "courses": len(course_data),
            "lessons": sum(len(c["lessons"]) for c in course_data.values()),
            "completed_lessons": 0,
            "passed_lesson_quizzes": 0
        }

        conn = cur = None

        try:
            conn = db()
            cur = conn.cursor()

            cur.execute("""
                CREATE TABLE IF NOT EXISTS lesson_quiz_results (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    course_slug VARCHAR(40) NOT NULL,
                    lesson_index INT NOT NULL,
                    score INT NOT NULL,
                    passed BOOLEAN NOT NULL DEFAULT FALSE,
                    attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY unique_lesson_quiz (user_id, course_slug, lesson_index)
                )
            """)
            conn.commit()

            cur.execute("SELECT COUNT(*) FROM users")
            stats["students"] = cur.fetchone()[0]

            cur.execute("SELECT COUNT(*) FROM lesson_progress")
            stats["completed_lessons"] = cur.fetchone()[0]

            cur.execute("SELECT COUNT(*) FROM lesson_quiz_results WHERE passed=TRUE")
            stats["passed_lesson_quizzes"] = cur.fetchone()[0]

        except Exception:
            flash("Some dashboard statistics could not be loaded.", "warning")

        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

        return render_template("admin_dashboard.html", stats=stats)

    # =====================================================
    # LESSON QUIZ RESULTS
    # =====================================================

    @admin.route("/quizzes")
    def quizzes():

        if not admin_required():
            return redirect(url_for("admin.login"))

        ensure_admin_tables()

        search = request.args.get("q", "").strip()
        status = request.args.get("status", "all").strip().lower()
        conn = cur = None
        rows = []

        try:
            conn = db()
            cur = conn.cursor(dictionary=True)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS lesson_quiz_results (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    course_slug VARCHAR(40) NOT NULL,
                    lesson_index INT NOT NULL,
                    score INT NOT NULL,
                    passed BOOLEAN NOT NULL DEFAULT FALSE,
                    attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY unique_lesson_quiz (user_id, course_slug, lesson_index)
                )
            """)
            conn.commit()

            cur.execute("""
                SELECT
                    r.id,
                    u.id AS student_id,
                    u.full_name,
                    u.email,
                    r.course_slug,
                    r.lesson_index,
                    r.score,
                    r.passed,
                    r.attempted_at
                FROM lesson_quiz_results r
                JOIN users u ON u.id=r.user_id
                WHERE (u.full_name LIKE %s OR u.email LIKE %s
                       OR r.course_slug LIKE %s)
                ORDER BY r.attempted_at DESC, r.id DESC
            """, (f"%{search}%", f"%{search}%", f"%{search}%"))

            all_rows = cur.fetchall()

            if status == "passed":
                rows = [row for row in all_rows if row["passed"]]
            elif status == "failed":
                rows = [row for row in all_rows if not row["passed"]]
            else:
                rows = all_rows

            passed_count = sum(1 for row in all_rows if row["passed"])
            failed_count = sum(1 for row in all_rows if not row["passed"])
            total_count = len(all_rows)

            for row in rows:
                course = course_data.get(row["course_slug"])
                lesson_index = int(row["lesson_index"])

                if course and 0 <= lesson_index < len(course["lessons"]):
                    row["course_title"] = course["title"]
                    row["lesson_title"] = course["lessons"][lesson_index][0]
                else:
                    row["course_title"] = row["course_slug"]
                    row["lesson_title"] = f"Lesson {lesson_index + 1}"

        except Exception as error:
            flash(f"Unable to load quiz results: {error}", "error")

        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

        return render_template(
            "admin_quizzes.html",
            results=rows,
            search=search,
            status=status,
            passed_count=passed_count,
            failed_count=failed_count,
            total_count=total_count
        )

    @admin.route("/quizzes/reset", methods=["POST"])
    def quiz_reset():

        if not admin_required():
            return redirect(url_for("admin.login"))

        student_id = request.form.get("student_id", "").strip()
        course_slug = request.form.get("course_slug", "").strip()
        lesson_index = request.form.get("lesson_index", "").strip()

        if not student_id or not course_slug or lesson_index == "":
            flash("Invalid quiz reset request.", "error")
            return redirect(url_for("admin.quizzes"))

        conn = cur = None

        try:
            conn = db()
            cur = conn.cursor()
            cur.execute("""
                DELETE FROM lesson_quiz_results
                WHERE user_id=%s AND course_slug=%s AND lesson_index=%s
            """, (int(student_id), course_slug, int(lesson_index)))

            cur.execute("""
                DELETE FROM lesson_progress
                WHERE user_id=%s AND course_slug=%s AND lesson_index=%s
            """, (int(student_id), course_slug, int(lesson_index)))

            conn.commit()
            flash("Student quiz result and lesson completion reset.", "success")

        except Exception as error:
            if conn:
                conn.rollback()
            flash(f"Could not reset quiz result: {error}", "error")

        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

        return redirect(url_for("admin.quizzes"))

    # =====================================================
    # STUDENTS
    # =====================================================

    @admin.route("/students")
    def students():

        if not admin_required():
            return redirect(url_for("admin.login"))

        search = request.args.get("q", "").strip()
        conn = cur = None
        rows = []

        try:
            conn = db()
            cur = conn.cursor(dictionary=True)

            cur.execute(
                """SELECT id,full_name,email FROM users
                WHERE full_name LIKE %s OR email LIKE %s
                ORDER BY id DESC""",
                (f"%{search}%", f"%{search}%")
            )

            rows = cur.fetchall()

        except Exception:
            flash("Unable to load student accounts.", "error")

        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

        return render_template(
            "admin_students.html",
            students=rows,
            search=search
        )

    @admin.route("/students/add", methods=["POST"])
    def student_add():

        if not admin_required():
            return redirect(url_for("admin.login"))

        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Name, email and password are required.", "error")
            return redirect(url_for("admin.students"))

        conn = cur = None

        try:
            conn = db()
            cur = conn.cursor()

            cur.execute(
                "INSERT INTO users(full_name,email,password) VALUES(%s,%s,%s)",
                (name, email, generate_password_hash(password))
            )

            conn.commit()
            flash("Student account created.", "success")

        except Exception:
            if conn:
                conn.rollback()
            flash("Could not create student. Check whether the email already exists.", "error")

        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

        return redirect(url_for("admin.students"))

    @admin.route("/students/<int:student_id>/edit", methods=["POST"])
    def student_edit(student_id):

        if not admin_required():
            return redirect(url_for("admin.login"))

        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()

        if not name or not email:
            flash("Name and email are required.", "error")
            return redirect(url_for("admin.students"))

        conn = cur = None

        try:
            conn = db()
            cur = conn.cursor()

            cur.execute(
                "UPDATE users SET full_name=%s,email=%s WHERE id=%s",
                (name, email, student_id)
            )

            conn.commit()
            flash("Student details updated.", "success")

        except Exception:
            if conn:
                conn.rollback()
            flash("Could not update student. The email may already be in use.", "error")

        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

        return redirect(url_for("admin.students"))

    @admin.route("/students/<int:student_id>/delete", methods=["POST"])
    def student_delete(student_id):

        if not admin_required():
            return redirect(url_for("admin.login"))

        conn = cur = None

        try:
            conn = db()
            cur = conn.cursor()

            cur.execute(
                "DELETE FROM lesson_progress WHERE user_id=%s",
                (student_id,)
            )

            try:
                cur.execute(
                    "DELETE FROM lesson_quiz_results WHERE user_id=%s",
                    (student_id,)
                )
            except Exception:
                pass

            try:
                cur.execute(
                    "DELETE FROM assignment_submissions WHERE user_id=%s",
                    (student_id,)
                )
            except Exception:
                pass

            cur.execute(
                "DELETE FROM users WHERE id=%s",
                (student_id,)
            )

            conn.commit()
            flash("Student account and progress deleted.", "success")

        except Exception:
            if conn:
                conn.rollback()
            flash("Could not delete this student account.", "error")

        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

        return redirect(url_for("admin.students"))

    # =====================================================
    # COURSES
    # =====================================================

    @admin.route("/courses")
    def courses():

        if not admin_required():
            return redirect(url_for("admin.login"))

        rows = [
            {
                "slug": s,
                "title": c["title"],
                "description": c["description"],
                "icon": c["icon"],
                "lesson_count": len(c["lessons"])
            }
            for s, c in course_data.items()
        ]

        return render_template("admin_courses.html", courses=rows)

    @admin.route("/courses/add", methods=["POST"])
    def course_add():

        if not admin_required():
            return redirect(url_for("admin.login"))

        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        icon = request.form.get("icon", "📘").strip() or "📘"
        slug = request.form.get("slug", "").strip().lower()

        if not slug:
            slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")

        if not title or not slug or not re.fullmatch(r"[a-z0-9-]+", slug):
            flash("Enter a valid course title and slug.", "error")
            return redirect(url_for("admin.courses"))

        conn = cur = None

        try:
            conn = db()
            cur = conn.cursor()

            cur.execute(
                """INSERT INTO admin_courses(slug,title,icon,description)
                VALUES(%s,%s,%s,%s)""",
                (slug, title, icon, description)
            )

            conn.commit()
            load_courses()
            flash("Course created.", "success")

        except Exception:
            if conn:
                conn.rollback()
            flash("Could not create course. The slug may already exist.", "error")

        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

        return redirect(url_for("admin.courses"))

    @admin.route("/courses/<slug>/edit", methods=["POST"])
    def course_edit(slug):

        if not admin_required():
            return redirect(url_for("admin.login"))

        title = request.form.get("title", "").strip()
        desc = request.form.get("description", "").strip()
        icon = request.form.get("icon", "📘").strip() or "📘"

        conn = cur = None

        try:
            conn = db()
            cur = conn.cursor()

            cur.execute(
                """UPDATE admin_courses
                SET title=%s,description=%s,icon=%s
                WHERE slug=%s""",
                (title, desc, icon, slug)
            )

            conn.commit()
            load_courses()
            flash("Course updated.", "success")

        except Exception:
            if conn:
                conn.rollback()
            flash("Could not update course.", "error")

        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

        return redirect(url_for("admin.courses"))

    @admin.route("/courses/<slug>/delete", methods=["POST"])
    def course_delete(slug):

        if not admin_required():
            return redirect(url_for("admin.login"))

        conn = cur = None

        try:
            conn = db()
            cur = conn.cursor()

            cur.execute(
                "DELETE FROM admin_lessons WHERE course_slug=%s",
                (slug,)
            )

            cur.execute(
                "DELETE FROM admin_courses WHERE slug=%s",
                (slug,)
            )

            conn.commit()
            load_courses()
            flash("Course and its lessons deleted.", "success")

        except Exception:
            if conn:
                conn.rollback()
            flash("Could not delete course.", "error")

        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

        return redirect(url_for("admin.courses"))

    # =====================================================
    # LESSONS
    # =====================================================

    @admin.route("/courses/<slug>/lessons")
    def lessons(slug):

        if not admin_required():
            return redirect(url_for("admin.login"))

        ensure_admin_tables()

        if slug not in course_data:
            return "Course not found", 404

        conn = db()
        cur = conn.cursor(dictionary=True)

        try:
            cur.execute(
                """SELECT id, lesson_order, title, content, example
                FROM admin_lessons
                WHERE course_slug=%s
                ORDER BY lesson_order, id""",
                (slug,)
            )

            rows = cur.fetchall()

            # Load quiz questions for each lesson
            for lesson in rows:
                cur.execute(
                    """SELECT id, question_text,
                    option_a, option_b, option_c, option_d,
                    correct_option, explanation
                    FROM lesson_quiz_questions
                    WHERE lesson_id=%s
                    ORDER BY id""",
                    (lesson["id"],)
                )

                lesson["questions"] = cur.fetchall()

        finally:
            cur.close()
            conn.close()

        return render_template(
            "admin_lessons.html",
            slug=slug,
            course=course_data[slug],
            lessons=rows
        )

    @admin.route("/courses/<slug>/lessons/add", methods=["POST"])
    def lesson_add(slug):

        if not admin_required():
            return redirect(url_for("admin.login"))

        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        example = request.form.get("example", "").strip()

        if not title or not content:
            flash("Lesson title and content are required.", "error")
            return redirect(url_for("admin.lessons", slug=slug))

        conn = db()
        cur = conn.cursor()

        try:
            cur.execute(
                """SELECT COALESCE(MAX(lesson_order),-1)+1
                FROM admin_lessons WHERE course_slug=%s""",
                (slug,)
            )

            order = cur.fetchone()[0]

            cur.execute(
                """INSERT INTO admin_lessons
                (course_slug,lesson_order,title,content,example)
                VALUES(%s,%s,%s,%s,%s)""",
                (slug, order, title, content, example)
            )

            conn.commit()

        finally:
            cur.close()
            conn.close()

        load_courses()
        flash("Lesson added.", "success")

        return redirect(url_for("admin.lessons", slug=slug))

    @admin.route("/lessons/<int:lesson_id>/edit", methods=["POST"])
    def lesson_edit(lesson_id):

        if not admin_required():
            return redirect(url_for("admin.login"))

        slug = request.form.get("slug", "")

        conn = db()
        cur = conn.cursor()

        try:
            cur.execute(
                """UPDATE admin_lessons
                SET title=%s,content=%s,example=%s
                WHERE id=%s""",
                (
                    request.form.get("title", "").strip(),
                    request.form.get("content", "").strip(),
                    request.form.get("example", "").strip(),
                    lesson_id
                )
            )

            conn.commit()

        finally:
            cur.close()
            conn.close()

        load_courses()
        flash("Lesson updated.", "success")

        return redirect(url_for("admin.lessons", slug=slug))

    @admin.route("/lessons/<int:lesson_id>/delete", methods=["POST"])
    def lesson_delete(lesson_id):

        if not admin_required():
            return redirect(url_for("admin.login"))

        slug = request.form.get("slug", "")

        conn = db()
        cur = conn.cursor()

        try:
            cur.execute(
                "DELETE FROM admin_lessons WHERE id=%s",
                (lesson_id,)
            )

            conn.commit()

            cur.execute("SET @n := -1")

            cur.execute(
                """UPDATE admin_lessons
                SET lesson_order=(@n := @n+1)
                WHERE course_slug=%s
                ORDER BY lesson_order,id""",
                (slug,)
            )

            conn.commit()

        finally:
            cur.close()
            conn.close()

        load_courses()
        flash("Lesson deleted.", "success")

        return redirect(url_for("admin.lessons", slug=slug))
    # =====================================================
    # LESSON QUIZ MANAGEMENT
    # =====================================================

    @admin.route("/lessons/<int:lesson_id>/quiz/seed", methods=["POST"])
    def quiz_seed(lesson_id):

        if not admin_required():
            return redirect(url_for("admin.login"))

        ensure_admin_tables()
        slug = request.form.get("slug", "").strip()
        target_slug = slug
        conn = db()
        cur = conn.cursor(dictionary=True)

        try:
            cur.execute("""
                SELECT l.course_slug, l.title, l.content, l.example
                FROM admin_lessons l
                WHERE l.id=%s
            """, (lesson_id,))
            lesson = cur.fetchone()

            if not lesson:
                flash("Lesson not found.", "error")
                return redirect(url_for("admin.courses"))

            target_slug = lesson["course_slug"]

            cur.execute(
                "DELETE FROM lesson_quiz_questions WHERE lesson_id=%s",
                (lesson_id,)
            )

            title = lesson["title"]
            content = (lesson["content"] or "").strip()
            example = (lesson["example"] or "").strip()

            questions = [
                (f"What is the main topic of this lesson: {title}?", "The lesson topic", "Unrelated history", "Unrelated sports", "Unrelated cooking", "A", f"This lesson focuses on {title}."),
                ("Which statement is most relevant to this lesson?", content[:500] or "The lesson explains its topic.", "It discusses gardening.", "It discusses ocean fishing.", "It discusses cooking.", "A", "The lesson content provides this statement."),
                ("Which practical point belongs to this lesson?", example[:500] or "Use the lesson example.", "A football score", "A music concert", "A cooking recipe", "A", "The first option is the lesson example or key point."),
                ("What is the best study approach for this lesson?", "Read the lesson and complete the quiz.", "Skip the lesson.", "Ignore the example.", "Guess every answer.", "A", "Reading and completing the quiz demonstrates learning."),
                (f"Is this lesson titled “{title}”?", "True", "False", "Not sure", "Sometimes", "A", f"True: the lesson title is {title}.")
            ]

            cur.executemany("""
                INSERT INTO lesson_quiz_questions
                (lesson_id,question_text,option_a,option_b,option_c,option_d,correct_option,explanation)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            """, [(lesson_id,) + question for question in questions])
            conn.commit()
            flash("Five quiz questions created for this lesson.", "success")

        except Exception as error:
            conn.rollback()
            flash(f"Could not create quiz questions: {error}", "error")

        finally:
            cur.close()
            conn.close()

        return redirect(url_for("admin.lessons", slug=target_slug))

    @admin.route("/lessons/<int:lesson_id>/quiz/add", methods=["POST"])
    def quiz_add(lesson_id):

        if not admin_required():
            return redirect(url_for("admin.login"))

        ensure_admin_tables()

        slug = request.form.get("slug", "").strip()
        question = request.form.get("question_text", "").strip()
        option_a = request.form.get("option_a", "").strip()
        option_b = request.form.get("option_b", "").strip()
        option_c = request.form.get("option_c", "").strip()
        option_d = request.form.get("option_d", "").strip()
        correct = request.form.get("correct_option", "").strip().upper()
        explanation = request.form.get("explanation", "").strip()

        if (
            not question or not option_a or not option_b
            or not option_c or not option_d
            or correct not in ("A", "B", "C", "D")
            or not explanation
        ):
            flash("Complete all quiz fields and select the correct answer.", "error")
            return redirect(url_for("admin.lessons", slug=slug))

        conn = db()
        cur = conn.cursor()

        try:
            cur.execute(
                "SELECT id FROM admin_lessons WHERE id=%s AND course_slug=%s",
                (lesson_id, slug)
            )

            if not cur.fetchone():
                flash("Lesson not found.", "error")
                return redirect(url_for("admin.courses"))

            cur.execute(
                "SELECT COUNT(*) FROM lesson_quiz_questions WHERE lesson_id=%s",
                (lesson_id,)
            )
            if cur.fetchone()[0] >= 5:
                flash("This lesson already has 5 quiz questions.", "error")
                return redirect(url_for("admin.lessons", slug=slug))

            cur.execute(
                """INSERT INTO lesson_quiz_questions
                (lesson_id, question_text, option_a, option_b,
                 option_c, option_d, correct_option, explanation)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    lesson_id, question, option_a, option_b,
                    option_c, option_d, correct, explanation
                )
            )

            conn.commit()
            flash("Quiz question added successfully.", "success")

        except Exception:
            conn.rollback()
            flash("Could not add quiz question.", "error")

        finally:
            cur.close()
            conn.close()

        return redirect(url_for("admin.lessons", slug=slug))


    @admin.route("/quiz-questions/<int:question_id>/edit", methods=["POST"])
    def quiz_edit(question_id):

        if not admin_required():
            return redirect(url_for("admin.login"))

        slug = request.form.get("slug", "").strip()

        question = request.form.get("question_text", "").strip()
        option_a = request.form.get("option_a", "").strip()
        option_b = request.form.get("option_b", "").strip()
        option_c = request.form.get("option_c", "").strip()
        option_d = request.form.get("option_d", "").strip()
        correct = request.form.get("correct_option", "").strip().upper()
        explanation = request.form.get("explanation", "").strip()

        if (
            not question or not option_a or not option_b
            or not option_c or not option_d
            or correct not in ("A", "B", "C", "D")
            or not explanation
        ):
            flash("Complete all quiz fields.", "error")
            return redirect(url_for("admin.lessons", slug=slug))

        conn = db()
        cur = conn.cursor()

        try:
            cur.execute(
                """SELECT q.id
                FROM lesson_quiz_questions q
                JOIN admin_lessons l ON l.id=q.lesson_id
                WHERE q.id=%s AND l.course_slug=%s""",
                (question_id, slug)
            )

            if not cur.fetchone():
                flash("Quiz question not found.", "error")
                return redirect(url_for("admin.courses"))

            cur.execute(
                """UPDATE lesson_quiz_questions
                SET question_text=%s, option_a=%s, option_b=%s,
                    option_c=%s, option_d=%s,
                    correct_option=%s, explanation=%s
                WHERE id=%s""",
                (
                    question, option_a, option_b, option_c,
                    option_d, correct, explanation, question_id
                )
            )

            conn.commit()
            flash("Quiz question updated.", "success")

        except Exception:
            conn.rollback()
            flash("Could not update quiz question.", "error")

        finally:
            cur.close()
            conn.close()

        return redirect(url_for("admin.lessons", slug=slug))


    @admin.route("/quiz-questions/<int:question_id>/delete", methods=["POST"])
    def quiz_delete(question_id):

        if not admin_required():
            return redirect(url_for("admin.login"))

        slug = request.form.get("slug", "").strip()

        conn = db()
        cur = conn.cursor()

        try:
            cur.execute(
                """DELETE q FROM lesson_quiz_questions q
                JOIN admin_lessons l ON l.id=q.lesson_id
                WHERE q.id=%s AND l.course_slug=%s""",
                (question_id, slug)
            )

            conn.commit()
            flash("Quiz question deleted.", "success")

        except Exception:
            conn.rollback()
            flash("Could not delete quiz question.", "error")

        finally:
            cur.close()
            conn.close()

        return redirect(url_for("admin.lessons", slug=slug))
    # =====================================================
    # LOGOUT
    # =====================================================

    @admin.route("/logout", methods=["POST"])
    def logout():

        for key in ("admin_id", "admin_name", "admin_email"):
            session.pop(key, None)

        flash("Administrator signed out.", "success")

        return redirect(url_for("admin.login"))

    return admin
