from flask import Flask, render_template, render_template_string, request, redirect, url_for, flash, session
import mysql.connector
import os
import smtplib
import random
from email.mime.text import MIMEText
import json
import urllib.request
import urllib.parse


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static")
)

app.secret_key = "quantum123"



MYSQL_HOST = "localhost"
MYSQL_USER = "root"
MYSQL_PASSWORD = "345190"
MYSQL_DATABASE = "quantum_education3"
MYSQL_PORT = 3306


def get_db_connection():
    return mysql.connector.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DATABASE,
        port=MYSQL_PORT
    )



EMAIL = "quanquantumeducation2026@gmail.com"
APP_PASSWORD = "sandy@2026"


def send_otp(email, otp):

    subject = "Your OTP for Password Reset"

    body = (
        f"Your OTP is: {otp}\n\n"
        "Please use this OTP to reset your password.\n"
        "If you did not request a password reset, please ignore this email."
    )

    msg = MIMEText(body)

    msg["Subject"] = subject
    msg["From"] = EMAIL
    msg["To"] = email

    server = smtplib.SMTP("smtp.gmail.com", 587)

    try:
        server.starttls()
        server.login(EMAIL, APP_PASSWORD)
        server.send_message(msg)

    finally:
        server.quit()



@app.route("/")
def index():
    return render_template("home.html")


@app.route("/home")
def home():
    return render_template("home.html")



@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        # -------------------------------------------------
        # Required fields
        # -------------------------------------------------

        if not full_name or not email or not password or not confirm_password:

            flash(
                "Please fill in all the registration fields."
            )

            return redirect(
                url_for("register")
            )

        # -------------------------------------------------
        # Password confirmation
        # -------------------------------------------------

        if password != confirm_password:

            flash(
                "Passwords do not match."
            )

            return redirect(
                url_for("register")
            )

        conn = None
        cursor = None

        try:

            conn = get_db_connection()
            cursor = conn.cursor()

            # -------------------------------------------------
            # Check existing email
            # -------------------------------------------------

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

                flash(
                    "Email already exists. Please use a different email."
                )

                return redirect(
                    url_for("register")
                )

            # -------------------------------------------------
            # Insert user
            # -------------------------------------------------

            cursor.execute(
                """
                INSERT INTO users
                (full_name, email, password)
                VALUES (%s, %s, %s)
                """,
                (
                    full_name,
                    email,
                    password
                )
            )

            conn.commit()

            flash(
                "Registration successful! Please login."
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
                url_for("register")
            )

        except Exception as error:

            if conn:
                conn.rollback()

            flash(
                f"Registration error: {error}"
            )

            return redirect(
                url_for("register")
            )

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

    return render_template(
        "register.html"
    )



@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get(
            "username", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        if not email or not password:

            flash(
                "Please enter your email and password."
            )

            return redirect(
                url_for("login")
            )

        conn = None
        cursor = None

        try:

            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT id, full_name, email
                FROM users
                WHERE email = %s
                AND password = %s
                """,
                (
                    email,
                    password
                )
            )

            user = cursor.fetchone()

            if user:

                session["user_id"] = user[0]
                session["user_name"] = user[1]
                session["user_email"] = user[2]

                return redirect(
                    url_for("dashboard")
                )

            flash(
                "Invalid email or password."
            )

            return redirect(
                url_for("login")
            )

        except mysql.connector.Error as error:

            flash(
                f"Database error: {error.msg}"
            )

            return redirect(
                url_for("login")
            )

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

    return render_template(
        "login.html"
    )



@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:

        flash(
            "Please login first."
        )

        return redirect(
            url_for("login")
        )

    return render_template(
        "dashboard.html"
    )



def require_login():

    if "user_id" not in session:

        flash(
            "Please login first."
        )

        return False

    return True



@app.route("/courses")
def courses():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Quantum Courses</title>

        <style>
            * {
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }

            body {
                font-family: Arial, sans-serif;
                min-height: 100vh;
                color: white;
                background:
                    radial-gradient(circle at 20% 20%, rgba(91, 80, 255, .18), transparent 30%),
                    radial-gradient(circle at 80% 70%, rgba(0, 210, 255, .12), transparent 30%),
                    #050816;
            }

            nav {
                height: 75px;
                padding: 0 7%;
                display: flex;
                align-items: center;
                justify-content: space-between;
                border-bottom: 1px solid rgba(255,255,255,.1);
                background: rgba(5,8,22,.8);
                backdrop-filter: blur(20px);
            }

            .logo {
                font-size: 22px;
                font-weight: bold;
            }

            .logo span {
                color: #8f8cff;
            }

            nav a {
                color: #cdd2ff;
                text-decoration: none;
                padding: 10px 18px;
                border: 1px solid rgba(140,140,255,.4);
                border-radius: 10px;
            }

            .container {
                width: 86%;
                max-width: 1250px;
                margin: auto;
                padding: 70px 0;
            }

            .tag {
                color: #8f8cff;
                letter-spacing: 3px;
                font-size: 12px;
                font-weight: bold;
                margin-bottom: 15px;
            }

            h1 {
                font-size: clamp(40px, 6vw, 72px);
                margin-bottom: 15px;
            }

            .intro {
                color: #aeb5d0;
                font-size: 18px;
                line-height: 1.7;
                max-width: 700px;
                margin-bottom: 45px;
            }

            .courses {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
                gap: 22px;
            }

            .course {
                position: relative;
                padding: 28px;
                min-height: 230px;
                border-radius: 22px;
                border: 1px solid rgba(255,255,255,.1);
                background: rgba(255,255,255,.045);
                backdrop-filter: blur(18px);
                transition: .3s;
                overflow: hidden;
            }

            .course:hover {
                transform: translateY(-8px);
                border-color: rgba(130,130,255,.6);
                box-shadow: 0 20px 60px rgba(70,70,255,.18);
            }

            .icon {
                font-size: 38px;
                margin-bottom: 20px;
            }

            h2 {
                font-size: 22px;
                margin-bottom: 12px;
            }

            .course p {
                color: #aeb5d0;
                line-height: 1.6;
                margin-bottom: 22px;
            }

            .learn {
                color: #9d9aff;
                font-weight: bold;
            }

            @media(max-width:600px) {
                .container {
                    width: 90%;
                    padding: 45px 0;
                }

                nav {
                    padding: 0 5%;
                }
            }
        </style>
    </head>

    <body>

        <nav>
            <div class="logo">
                Quantum <span>Education</span>
            </div>

            <a href="{{ url_for('dashboard') }}">
                ← Dashboard
            </a>
        </nav>

        <main class="container">

            <div class="tag">QUANTUM LEARNING PLATFORM</div>

            <h1>Quantum Courses.</h1>

            <p class="intro">
                Build your understanding of quantum computing from the
                fundamental concepts to real quantum algorithms.
            </p>

            <section class="courses">

                
<a class="course" href="{{ url_for('course_detail', course_id='basics') }}">
    <div class="icon">⚛️</div>
    <h2>Quantum Computing Basics</h2>
    <p>Understand what quantum computing is and how it differs from classical computing.</p>
    <div class="learn">Start Learning →</div>
</a>

<a class="course" href="{{ url_for('course_detail', course_id='qubits') }}">
    <div class="icon">🔮</div>
    <h2>Qubits</h2>
    <p>Learn how quantum information is represented using qubits and quantum states.</p>
    <div class="learn">Explore Qubits →</div>
</a>

<a class="course" href="{{ url_for('course_detail', course_id='superposition') }}">
    <div class="icon">🌌</div>
    <h2>Superposition</h2>
    <p>Discover one of the most important concepts in quantum mechanics.</p>
    <div class="learn">Learn Concept →</div>
</a>

<a class="course" href="{{ url_for('course_detail', course_id='entanglement') }}">
    <div class="icon">🔗</div>
    <h2>Quantum Entanglement</h2>
    <p>Explore how quantum particles can become connected across different states.</p>
    <div class="learn">Explore →</div>
</a>

<a class="course" href="{{ url_for('course_detail', course_id='gates') }}">
    <div class="icon">⚡</div>
    <h2>Quantum Gates</h2>
    <p>Learn about X, H, Z and other fundamental quantum gates.</p>
    <div class="learn">Learn Gates →</div>
</a>

<a class="course" href="{{ url_for('course_detail', course_id='algorithms') }}">
    <div class="icon">🧠</div>
    <h2>Quantum Algorithms</h2>
    <p>Get introduced to algorithms such as Grover's and other quantum approaches.</p>
    <div class="learn">Explore Algorithms →</div>
</a>


            </section>

        </main>

    </body>
    </html>
    """)


def get_wikipedia_summary(topic):
    try:
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": topic,
            "gsrlimit": 1,
            "prop": "extracts",
            "exintro": 1,
            "explaintext": 1,
            "format": "json"
        }

        url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)

        req = urllib.request.Request(
            url,
            headers={"User-Agent": "QuantumEducation/1.0"}
        )

        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))

        pages = data.get("query", {}).get("pages", {})

        if pages:
            page = next(iter(pages.values()))

            return {
                "title": page.get("title", ""),
                "summary": page.get("extract", ""),
                "link": "https://en.wikipedia.org/?curid=" + str(page["pageid"])
            }

    except Exception as error:
        print("Wikipedia error:", error)

    return None
COURSE_LESSONS = {
    "basics": {
        "title": "Quantum Computing Basics",
        "lessons": [
            {
                "title": "Introduction to Quantum Computing",
                "content": "Quantum computing is a type of computing that uses quantum mechanical principles to process information. Unlike classical computers that use bits, quantum computers use quantum bits called qubits."
            },
            {
                "title": "Classical vs Quantum Computing",
                "content": "Classical computers use bits with values 0 or 1. Quantum computers use qubits that can represent a combination of states through superposition."
            }
        ]
    },
    "qubits": {
        "title": "Qubits",
        "lessons": [
            {
                "title": "Understanding Qubits",
                "content": "A qubit is the basic unit of quantum information. It can be represented using the states |0⟩ and |1⟩."
            },
            {
                "title": "Qubit States",
                "content": "A qubit can exist in a superposition of |0⟩ and |1⟩ until it is measured."
            }
        ]
    },
    "superposition": {
        "title": "Superposition",
        "lessons": [
            {
                "title": "What is Superposition?",
                "content": "Superposition is a quantum property in which a qubit can exist in a combination of multiple possible states."
            },
            {
                "title": "Measurement",
                "content": "When a qubit is measured, the result is one of the possible classical outcomes."
            }
        ]
    },
    "entanglement": {
        "title": "Quantum Entanglement",
        "lessons": [
            {
                "title": "Introduction to Entanglement",
                "content": "Quantum entanglement is a relationship between quantum systems where their measurement outcomes are correlated."
            },
            {
                "title": "Applications",
                "content": "Entanglement is important in quantum communication, quantum computing and quantum cryptography."
            }
        ]
    },
    "gates": {
        "title": "Quantum Gates",
        "lessons": [
            {
                "title": "Introduction to Quantum Gates",
                "content": "Quantum gates are operations that change the state of qubits. Examples include X, Y, Z and Hadamard gates."
            },
            {
                "title": "Hadamard and Pauli Gates",
                "content": "The Hadamard gate creates superposition from computational basis states. Pauli X flips |0⟩ and |1⟩."
            }
        ]
    },
    "algorithms": {
        "title": "Quantum Algorithms",
        "lessons": [
            {
                "title": "Introduction to Algorithms",
                "content": "Quantum algorithms are procedures designed to run on quantum computers."
            },
            {
                "title": "Grover's Algorithm",
                "content": "Grover's algorithm provides a quadratic speedup for searching an unstructured database compared with classical search."
            }
        ]
    }
}


@app.route("/course/<course_id>")
def course_detail(course_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    course = COURSE_LESSONS.get(course_id)

    if not course:
        return "Course not found", 404

    try:
        lesson_number = int(request.args.get("lesson", 0))
    except (ValueError, TypeError):
        lesson_number = 0

    
    lessons = course["lessons"]

    lesson_number = request.args.get("lesson", default=0, type=int)
    lesson_number = max(0, min(lesson_number, len(lessons) - 1))

    lesson = lessons[lesson_number]

    wikipedia_data = get_wikipedia_summary(lesson["title"])

    return render_template_string("""

    <!DOCTYPE html>
    <html>
    <head>
        <title>{{ course.title }}</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {
                font-family: Arial;
                background: #050816;
                color: white;
                padding: 30px;
            }
            .container {
                max-width: 800px;
                margin: 50px auto;
                background: #151a35;
                padding: 35px;
                border-radius: 18px;
            }
            h1 { color: #a59cff; }
            h2 { margin-top: 30px; }
            p {
                line-height: 1.9;
                color: #d0d3e5;
                font-size: 17px;
            }
            a, button {
                display: inline-block;
                padding: 12px 18px;
                margin: 10px 8px 0 0;
                background: #655cff;
                color: white;
                border: none;
                border-radius: 8px;
                text-decoration: none;
                cursor: pointer;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>{{ course.title }}</h1>

            <h2>{{ lesson.title }}</h2>

            <p>{{ lesson.content }}</p>
            {% if wikipedia_data %}
<div class="wikipedia-section">
    <h2>Additional Reading from Wikipedia</h2>

    <h3>{{ wikipedia_data.title }}</h3>

    <p>{{ wikipedia_data.summary }}</p>

    <a href="{{ wikipedia_data.link }}" target="_blank" rel="noopener noreferrer">
        Read More on Wikipedia →
    </a>
</div>
{% endif %}

            <p>
                Lesson {{ lesson_number + 1 }}
                of {{ lessons|length }}
            </p>

            {% if lesson_number > 0 %}
            
            {% if lesson_number > 0 %}
            <a href="{{ url_for('course_detail',
                course_id=course_id,
                lesson=lesson_number-1) }}">
                ← Previous Lesson
            </a>
            {% endif %}

            {% if lesson_number + 1 < lessons|length %}
            <a href="{{ url_for('course_detail',
                course_id=course_id,
                lesson=lesson_number+1) }}">
                Next Lesson →
            </a>
            {% else %}
            <a href="{{ url_for('courses') }}">
                Complete Course ✓
            </a>
            {% endif %}

            <br>
            <a href="{{ url_for('courses') }}">
                Back to Courses
            </a>
        </div>
    </body>
    </html>
    """, course=course, lesson=lesson,
        lessons=lessons, lesson_number=lesson_number,
        course_id=course_id,
        wikipedia_data=wikipedia_data)

            </div>

            <a class="back" href="{{ url_for('dashboard') }}">
                ← Dashboard
            </a>
        </nav>

        <main class="container">

            <div class="eyebrow">
                QUANTUM LAB / EXPERIMENT 01
            </div>

            <h1>
                Explore the <span>Qubit.</span>
            </h1>

            <p class="subtitle">
                Experiment with basic quantum operations and observe how
                a qubit changes between different quantum states.
            </p>

            <section class="lab">

                <div class="panel">
                    <h2>Quantum State</h2>
                    <p>
                        Apply quantum gates to the simulated qubit.
                        Start with the default state and experiment.
                    </p>

                    <div class="qubit">
                        <div class="orbit"></div>
                        <div class="orbit two"></div>
                        <div class="core" id="core">|0⟩</div>
                    </div>
                    
<div class="bloch-section">
    <h3>Interactive Bloch Sphere</h3>

    <p>
        Explore the position of your qubit in the quantum state sphere.
    </p>

    <svg id="blochSphere" viewBox="0 0 260 260"
         width="100%" height="260">

        <!-- Sphere -->
        <circle cx="130" cy="130" r="90"
                fill="rgba(100,120,255,0.08)"
                stroke="#8290ff"
                stroke-width="2"/>

        <!-- Equator -->
        <ellipse cx="130" cy="130" rx="90" ry="28"
                 fill="none"
                 stroke="#8290ff"
                 stroke-dasharray="5,5"/>

        <!-- Axes -->
        <line x1="130" y1="25" x2="130" y2="235"
              stroke="#6875ff" stroke-dasharray="4,4"/>

        <line x1="25" y1="130" x2="235" y2="130"
              stroke="#6875ff" stroke-dasharray="4,4"/>

        <!-- State vector -->
        <line id="blochVector"
              x1="130" y1="130"
              x2="130" y2="40"
              stroke="#ffcc66"
              stroke-width="4"
              stroke-linecap="round"/>

        <circle id="blochPoint"
                cx="130" cy="40" r="7"
                fill="#ffcc66"/>

        <!-- Labels -->
        <text x="130" y="15" fill="white"
              text-anchor="middle">|0⟩</text>

        <text x="130" y="252" fill="white"
              text-anchor="middle">|1⟩</text>

        <text x="245" y="135" fill="white">X</text>
        <text x="135" y="135" fill="white">Z</text>
    </svg>

    <div id="blochInfo" class="result">
        Qubit is at |0⟩
    </div>
</div>


                    <div class="controls">
                        <button onclick="applyGate('X')">
                            X Gate
                        </button>

                        <button onclick="applyGate('H')">
                            Hadamard
                        </button>

                        <button onclick="measure()">
                            Measure
                        </button>

                        <button onclick="resetQubit()">
                            Reset
                        </button>
                    </div>
                </div>

                    <div class="voice-controls">
                        <button onclick="speakExplanation()">
                            🔊 Explain This Experiment
                        </button>

                         <button onclick="stopExplanation()">
                             ⏹ Stop Voice
                        </button>
                </div>

                     <p id="voiceStatus" class="result">
                             Your Quantum Voice Tutor is ready!
                     </p>


                <div class="panel">
                    <h2>Experiment Monitor</h2>

                    <p>
                        Current operation:
                    </p>

                    <div class="result" id="result">
                        Qubit initialized in |0⟩
                    </div>

                    <br>

                    <p>
                        <strong>Concepts explored</strong>
                    </p>

                    <br>

                    <p>01 — Qubit states</p>
                    <p>02 — X gate</p>
                    <p>03 — Superposition</p>
                    <p>04 — Measurement</p>
                </div>

            </section>

        </main>     


<script>
let alpha = 1;
let beta = 0;

// Update Bloch Sphere
function updateBlochSphere() {
    const x = 130 + 90 * (2 * alpha * beta);
    const y = 130 - 90 * (alpha * alpha - beta * beta);

    const vector = document.getElementById("blochVector");
    const point = document.getElementById("blochPoint");
    const info = document.getElementById("blochInfo");

    vector.setAttribute("x2", x);
    vector.setAttribute("y2", y);

    point.setAttribute("cx", x);
    point.setAttribute("cy", y);

    info.innerText =
        "Qubit state: " +
        alpha.toFixed(3) + " |0⟩ + " +
        beta.toFixed(3) + " |1⟩";
}

// Update simulator display
function updateUI(message) {
    const core = document.getElementById("core");
    const result = document.getElementById("result");

    const p0 = alpha * alpha;
    const p1 = beta * beta;

    core.innerText =
        Math.abs(alpha) > 0.999 ? "|0⟩" :
        Math.abs(beta) > 0.999 ? "|1⟩" : "ψ";

    result.innerText =
        message + "\n\n" +
        "Quantum State:\n" +
        alpha.toFixed(3) + " |0⟩ + " +
        beta.toFixed(3) + " |1⟩\n\n" +
        "Probability of 0: " +
        (p0 * 100).toFixed(1) + "%\n" +
        "Probability of 1: " +
        (p1 * 100).toFixed(1) + "%";

    updateBlochSphere();
}

// X Gate and Hadamard Gate
window.applyGate = function(gate) {

    if (gate === "X") {
        let temp = alpha;
        alpha = beta;
        beta = temp;

        updateUI("X Gate applied successfully!");
    }

    if (gate === "H") {
        const oldAlpha = alpha;
        const oldBeta = beta;
        const root2 = Math.sqrt(2);

        alpha = (oldAlpha + oldBeta) / root2;
        beta = (oldAlpha - oldBeta) / root2;

        updateUI("Hadamard Gate applied! Superposition created.");
    }
};

// Measure qubit
window.measure = function() {

    const probabilityZero = alpha * alpha;
    const randomValue = Math.random();

    if (randomValue < probabilityZero) {
        alpha = 1;
        beta = 0;
        updateUI("Measurement result: |0⟩");
    } else {
        alpha = 0;
        beta = 1;
        updateUI("Measurement result: |1⟩");
    }
};

// Reset qubit
window.resetQubit = function() {
    alpha = 1;
    beta = 0;
    updateUI("Qubit initialized in |0⟩");
};

// Voice explanation
window.speakExplanation = function() {

    const status = document.getElementById("voiceStatus");

    if (!("speechSynthesis" in window)) {
        status.innerText = "Your browser does not support voice.";
        return;
    }

    window.speechSynthesis.cancel();

    let explanation = "";

    if (Math.abs(alpha - 1) < 0.001 &&
        Math.abs(beta) < 0.001) {

        explanation =
            "Your qubit is in the zero state. This is the starting state of our quantum experiment.";

    } else if (Math.abs(alpha) < 0.001 &&
               Math.abs(beta - 1) < 0.001) {

        explanation =
            "Your qubit is in the one state. The X gate changes zero into one.";

    } else {
        explanation =
            "Your qubit is in a superposition. This means it has a probability of being measured as zero or one.";
    }

    const speech = new SpeechSynthesisUtterance(explanation);

    speech.lang = "en-US";
    speech.rate = 0.9;
    speech.pitch = 1;

    speech.onstart = function() {
        status.innerText = "Quantum Tutor is speaking...";
    };

    speech.onend = function() {
        status.innerText = "Explanation completed!";
    };

    speech.onerror = function(event) {
        status.innerText = "Voice error: " + event.error;
    };

    window.speechSynthesis.speak(speech);
};

// Stop voice
window.stopExplanation = function() {

    window.speechSynthesis.cancel();

    document.getElementById("voiceStatus").innerText =
        "Voice explanation stopped.";
};

// Initialize
updateUI("Qubit initialized in |0⟩");

</script>
</body>
</html>
""")



@app.route("/quiz")
def quiz():
    if "user_id" not in session:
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

            .course {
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
                display: block;
                color: white;
                text-decoration: none;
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



@app.route("/assignments")
def assignments():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Assignments | Quantum Education</title>

        <style>
            * {
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }

            body {
                min-height: 100vh;
                font-family: Arial, sans-serif;
                color: white;
                background:
                    radial-gradient(circle at 15% 20%, rgba(91,80,255,.18), transparent 30%),
                    radial-gradient(circle at 85% 80%, rgba(0,210,255,.12), transparent 30%),
                    #050816;
            }

            nav {
                height: 75px;
                padding: 0 7%;
                display: flex;
                align-items: center;
                justify-content: space-between;
                border-bottom: 1px solid rgba(255,255,255,.1);
                background: rgba(5,8,22,.8);
                backdrop-filter: blur(20px);
            }

            .logo {
                font-size: 22px;
                font-weight: 700;
            }

            .logo span {
                color: #8f8cff;
            }

            nav a {
                color: #d7d9ff;
                text-decoration: none;
                padding: 10px 18px;
                border: 1px solid rgba(140,140,255,.4);
                border-radius: 10px;
            }

            .container {
                width: 86%;
                max-width: 1200px;
                margin: auto;
                padding: 65px 0;
            }

            .tag {
                color: #8f8cff;
                letter-spacing: 3px;
                font-size: 12px;
                font-weight: bold;
                margin-bottom: 14px;
            }

            h1 {
                font-size: clamp(40px, 6vw, 68px);
                margin-bottom: 15px;
            }

            .intro {
                color: #aeb5d0;
                font-size: 18px;
                line-height: 1.7;
                max-width: 700px;
                margin-bottom: 40px;
            }

            .assignments {
                display: grid;
                gap: 20px;
            }

            .assignment {
                padding: 28px;
                border-radius: 20px;
                border: 1px solid rgba(255,255,255,.1);
                background: rgba(255,255,255,.045);
                backdrop-filter: blur(18px);
                transition: .3s;
            }

            .assignment:hover {
                transform: translateY(-5px);
                border-color: rgba(130,130,255,.55);
                box-shadow: 0 20px 50px rgba(70,70,255,.15);
            }

            .top {
                display: flex;
                justify-content: space-between;
                gap: 20px;
                margin-bottom: 15px;
            }

            h2 {
                font-size: 21px;
            }

            .status {
                padding: 6px 12px;
                border-radius: 20px;
                background: rgba(255,190,80,.12);
                color: #ffd27d;
                font-size: 12px;
                white-space: nowrap;
            }

            .assignment p {
                color: #aeb5d0;
                line-height: 1.6;
                margin-bottom: 18px;
            }

            .deadline {
                color: #9d9aff;
                font-size: 14px;
                font-weight: bold;
            }

            @media(max-width:600px) {
                .container {
                    width: 90%;
                }

                nav {
                    padding: 0 5%;
                }

                .top {
                    flex-direction: column;
                }
            }
        </style>
    </head>

    <body>

        <nav>
            <div class="logo">
                Quantum <span>Education</span>
            </div>

            <a href="{{ url_for('dashboard') }}">
                ← Dashboard
            </a>
        </nav>

        <main class="container">

            <div class="tag">YOUR LEARNING WORKSPACE</div>

            <h1>Assignments.</h1>

            <p class="intro">
                Complete practical activities and strengthen your
                understanding of quantum computing.
            </p>

            <section class="assignments">

                <div class="assignment">
                    <div class="top">
                        <h2>⚛️ Qubit Fundamentals</h2>
                        <span class="status">Pending</span>
                    </div>

                    <p>
                        Explain the difference between a classical bit
                        and a qubit with suitable examples.
                    </p>

                    <div class="deadline">
                        Due: September 20
                    </div>
                </div>

                <div class="assignment">
                    <div class="top">
                        <h2>🔮 Superposition Activity</h2>
                        <span class="status">Pending</span>
                    </div>

                    <p>
                        Explore superposition and describe how a quantum
                        state can represent multiple possibilities.
                    </p>

                    <div class="deadline">
                        Due: September 24
                    </div>
                </div>

                <div class="assignment">
                    <div class="top">
                        <h2>⚡ Quantum Gates</h2>
                        <span class="status">Pending</span>
                    </div>

                    <p>
                        Study the X and Hadamard gates and explain their
                        effect on a qubit.
                    </p>

                    <div class="deadline">
                        Due: September 28
                    </div>
                </div>

            </section>

        </main>

    </body>
    </html>
    """)


# =========================================================
# EVENTS
# =========================================================

@app.route("/events")
def events():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">

        <title>Quantum Events</title>

        <style>
            * {
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }

            body {
                min-height: 100vh;
                font-family: Arial, sans-serif;
                color: white;
                background:
                    radial-gradient(circle at 20% 20%, rgba(91,80,255,.18), transparent 30%),
                    radial-gradient(circle at 80% 80%, rgba(0,210,255,.12), transparent 30%),
                    #050816;
            }

            nav {
                height: 75px;
                padding: 0 7%;
                display: flex;
                justify-content: space-between;
                align-items: center;
                border-bottom: 1px solid rgba(255,255,255,.1);
                background: rgba(5,8,22,.85);
                backdrop-filter: blur(20px);
            }

            .logo {
                font-size: 22px;
                font-weight: bold;
            }

            .logo span {
                color: #8f8cff;
            }

            nav a {
                color: #d8d9ff;
                text-decoration: none;
                padding: 10px 18px;
                border: 1px solid rgba(140,140,255,.4);
                border-radius: 10px;
            }

            .container {
                width: 86%;
                max-width: 1200px;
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
                font-size: clamp(40px, 6vw, 70px);
                margin-bottom: 15px;
            }

            .intro {
                color: #aeb5d0;
                font-size: 18px;
                line-height: 1.7;
                max-width: 700px;
                margin-bottom: 45px;
            }

            .events {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
                gap: 22px;
            }

            .event {
                padding: 28px;
                border-radius: 22px;
                border: 1px solid rgba(255,255,255,.1);
                background: rgba(255,255,255,.045);
                backdrop-filter: blur(18px);
                transition: .3s;
            }

            .event:hover {
                transform: translateY(-7px);
                border-color: rgba(130,130,255,.6);
                box-shadow: 0 20px 55px rgba(70,70,255,.17);
            }

            .date {
                color: #9d9aff;
                font-size: 13px;
                font-weight: bold;
                margin-bottom: 18px;
            }

            .icon {
                font-size: 38px;
                margin-bottom: 18px;
            }

            h2 {
                font-size: 21px;
                margin-bottom: 12px;
            }

            .event p {
                color: #aeb5d0;
                line-height: 1.6;
                margin-bottom: 20px;
            }

            .event button {
                border: 1px solid rgba(140,140,255,.45);
                background: rgba(100,100,255,.1);
                color: #c8c7ff;
                padding: 10px 15px;
                border-radius: 9px;
                cursor: pointer;
            }

            @media(max-width:600px) {
                .container {
                    width: 90%;
                }

                nav {
                    padding: 0 5%;
                }
            }
        </style>
    </head>

    <body>

        <nav>
            <div class="logo">
                Quantum <span>Education</span>
            </div>

            <a href="{{ url_for('dashboard') }}">
                ← Dashboard
            </a>
        </nav>

        <main class="container">

            <div class="tag">QUANTUM COMMUNITY</div>

            <h1>Events.</h1>

            <p class="intro">
                Discover workshops, quantum computing activities,
                competitions and upcoming learning opportunities.
            </p>

            <section class="events">

                <div class="event">
                    <div class="date">SEPTEMBER 18</div>
                    <div class="icon">⚛️</div>
                    <h2>Introduction to Quantum Computing</h2>
                    <p>
                        A beginner-friendly session covering qubits,
                        superposition and quantum states.
                    </p>
                    <button>View Event</button>
                </div>

                <div class="event">
                    <div class="date">SEPTEMBER 21</div>
                    <div class="icon">🧪</div>
                    <h2>Quantum Lab Workshop</h2>
                    <p>
                        Experiment with quantum gates and understand
                        how quantum states change.
                    </p>
                    <button>View Event</button>
                </div>

                <div class="event">
                    <div class="date">SEPTEMBER 28</div>
                    <div class="icon">🏆</div>
                    <h2>Quantum Quiz Challenge</h2>
                    <p>
                        Test your knowledge of quantum computing and
                        compete for a place on the leaderboard.
                    </p>
                    <button>View Event</button>
                </div>

            </section>

        </main>

    </body>
    </html>
    """)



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



@app.route("/achievements")
def achievements():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">

    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">

        <title>Achievements | Quantum Education</title>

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
                    radial-gradient(circle at 15% 15%, rgba(115, 90, 255, .22), transparent 30%),
                    radial-gradient(circle at 85% 70%, rgba(0, 220, 255, .14), transparent 30%),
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

                background: rgba(5, 8, 22, .82);
                border-bottom: 1px solid rgba(255,255,255,.1);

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
                text-decoration: none;
                color: #dddfff;

                padding: 10px 18px;

                border: 1px solid rgba(140,140,255,.4);
                border-radius: 10px;

                transition: .25s;
            }

            .back-btn:hover {
                background: rgba(120,120,255,.13);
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
                letter-spacing: 3px;
                font-weight: bold;
                margin-bottom: 14px;
            }

            h1 {
                font-size: clamp(42px, 6vw, 72px);
                line-height: 1;
                margin-bottom: 18px;
            }

            .intro {
                color: #aeb5d0;
                font-size: 18px;
                line-height: 1.7;
                max-width: 720px;
                margin-bottom: 45px;
            }

            /* LEVEL BAR */

            .level-box {
                padding: 28px;

                border-radius: 24px;

                border: 1px solid rgba(255,255,255,.1);

                background: rgba(255,255,255,.045);

                backdrop-filter: blur(20px);

                margin-bottom: 35px;

                box-shadow: 0 20px 60px rgba(50,50,150,.12);
            }

            .level-top {
                display: flex;
                justify-content: space-between;
                align-items: center;

                margin-bottom: 18px;
            }

            .level-title {
                font-size: 20px;
                font-weight: bold;
            }

            .level {
                color: #918cff;
                font-weight: bold;
            }

            .xp-bar {
                width: 100%;
                height: 12px;

                border-radius: 20px;

                background: rgba(255,255,255,.08);

                overflow: hidden;
            }

            .xp-fill {
                width: 72%;
                height: 100%;

                border-radius: 20px;

                background: linear-gradient(
                    90deg,
                    #746cff,
                    #36d9ff
                );

                box-shadow: 0 0 20px rgba(100,120,255,.7);
            }

            .xp-text {
                display: flex;
                justify-content: space-between;

                color: #8f96b5;
                font-size: 13px;

                margin-top: 10px;
            }

            /* ACHIEVEMENTS */

            .section-title {
                font-size: 25px;
                margin-bottom: 22px;
            }

            .achievements {
                display: grid;

                grid-template-columns:
                    repeat(auto-fit, minmax(260px, 1fr));

                gap: 22px;
            }

            .achievement {
                position: relative;

                padding: 28px;

                min-height: 245px;

                border-radius: 24px;

                border: 1px solid rgba(255,255,255,.1);

                background: rgba(255,255,255,.045);

                backdrop-filter: blur(18px);

                overflow: hidden;

                transition: .3s;
            }

            .achievement:hover {
                transform: translateY(-9px) rotateX(2deg);

                border-color: rgba(140,140,255,.55);

                box-shadow:
                    0 25px 60px rgba(60,60,255,.20);
            }

            .achievement::after {
                content: "";

                position: absolute;

                width: 100px;
                height: 100px;

                right: -35px;
                top: -35px;

                border-radius: 50%;

                background: rgba(120,110,255,.12);

                filter: blur(5px);
            }

            .badge {
                width: 70px;
                height: 70px;

                display: grid;
                place-items: center;

                border-radius: 20px;

                font-size: 34px;

                background:
                    linear-gradient(
                        135deg,
                        rgba(120,110,255,.25),
                        rgba(0,210,255,.12)
                    );

                border: 1px solid rgba(150,150,255,.3);

                margin-bottom: 20px;

                box-shadow:
                    0 0 30px rgba(100,100,255,.15);
            }

            .achievement h3 {
                font-size: 20px;
                margin-bottom: 10px;
            }

            .achievement p {
                color: #aeb5d0;
                line-height: 1.6;
                font-size: 14px;
            }

            .earned {
                display: inline-block;

                margin-top: 18px;

                padding: 6px 12px;

                border-radius: 20px;

                color: #9cffc5;

                background: rgba(50,220,130,.08);

                border: 1px solid rgba(50,220,130,.18);

                font-size: 11px;
                font-weight: bold;
            }

            /* LOCKED */

            .locked {
                opacity: .48;
            }

            .locked .badge {
                filter: grayscale(1);
            }

            .locked .earned {
                color: #aeb5d0;
                background: rgba(255,255,255,.05);
                border-color: rgba(255,255,255,.1);
            }

            /* FUN STATS */

            .stats {
                display: grid;

                grid-template-columns:
                    repeat(auto-fit, minmax(180px, 1fr));

                gap: 18px;

                margin-top: 45px;
            }

            .stat {
                padding: 22px;

                border-radius: 18px;

                background: rgba(255,255,255,.035);

                border: 1px solid rgba(255,255,255,.08);

                text-align: center;
            }

            .stat-number {
                font-size: 30px;
                font-weight: bold;

                color: #918cff;

                margin-bottom: 7px;
            }

            .stat-label {
                color: #9299b8;
                font-size: 13px;
            }

            /* MOTIVATION */

            .motivation {
                margin-top: 35px;

                padding: 28px;

                border-radius: 22px;

                text-align: center;

                background:
                    linear-gradient(
                        135deg,
                        rgba(100,90,255,.10),
                        rgba(0,210,255,.06)
                    );

                border: 1px solid rgba(130,130,255,.15);
            }

            .motivation h2 {
                margin-bottom: 10px;
            }

            .motivation p {
                color: #aeb5d0;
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

                .level-top {
                    flex-direction: column;
                    align-items: flex-start;
                    gap: 8px;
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
                YOUR QUANTUM JOURNEY
            </div>

            <h1>
                Achievements 🏆
            </h1>

            <p class="intro">
                Every concept you learn, every quiz you complete,
                and every challenge you conquer gets you one step
                closer to becoming a quantum explorer.
            </p>


            <!-- LEVEL -->

            <section class="level-box">

                <div class="level-top">

                    <div class="level-title">
                        ⚛️ Quantum Explorer
                    </div>

                    <div class="level">
                        LEVEL 4
                    </div>

                </div>

                <div class="xp-bar">
                    <div class="xp-fill"></div>
                </div>

                <div class="xp-text">
                    <span>720 XP</span>
                    <span>1000 XP</span>
                </div>

            </section>


            <h2 class="section-title">
                🎖️ Your Badges
            </h2>


            <section class="achievements">


                <!-- BADGE 1 -->

                <article class="achievement">

                    <div class="badge">
                        🌟
                    </div>

                    <h3>
                        Quantum Beginner
                    </h3>

                    <p>
                        Completed your first Quantum Computing
                        fundamentals lesson.
                    </p>

                    <span class="earned">
                        ✓ EARNED
                    </span>

                </article>


                <!-- BADGE 2 -->

                <article class="achievement">

                    <div class="badge">
                        ⚛️
                    </div>

                    <h3>
                        Qubit Explorer
                    </h3>

                    <p>
                        Successfully learned the basics of qubits
                        and quantum states.
                    </p>

                    <span class="earned">
                        ✓ EARNED
                    </span>

                </article>


                <!-- BADGE 3 -->

                <article class="achievement">

                    <div class="badge">
                        🧠
                    </div>

                    <h3>
                        Quiz Master
                    </h3>

                    <p>
                        Scored more than 80% in a Quantum Computing
                        quiz challenge.
                    </p>

                    <span class="earned">
                        ✓ EARNED
                    </span>

                </article>


                <!-- BADGE 4 -->

                <article class="achievement">

                    <div class="badge">
                        🧪
                    </div>

                    <h3>
                        Lab Scientist
                    </h3>

                    <p>
                        Completed your first experiment inside the
                        Interactive Quantum Lab.
                    </p>

                    <span class="earned">
                        ✓ EARNED
                    </span>

                </article>


                <!-- BADGE 5 -->

                <article class="achievement">

                    <div class="badge">
                        🔗
                    </div>

                    <h3>
                        Entanglement Expert
                    </h3>

                    <p>
                        Completed the Quantum Entanglement learning
                        challenge.
                    </p>

                    <span class="earned">
                        ✓ EARNED
                    </span>

                </article>


                <!-- LOCKED BADGE -->

                <article class="achievement locked">

                    <div class="badge">
                        🚀
                    </div>

                    <h3>
                        Quantum Pioneer
                    </h3>

                    <p>
                        Complete all core quantum courses to unlock
                        this achievement.
                    </p>

                    <span class="earned">
                        🔒 LOCKED
                    </span>

                </article>


            </section>


            <!-- STATS -->

            <section class="stats">

                <div class="stat">
                    <div class="stat-number">6</div>
                    <div class="stat-label">
                        Courses Completed
                    </div>
                </div>

                <div class="stat">
                    <div class="stat-number">12</div>
                    <div class="stat-label">
                        Quizzes Completed
                    </div>
                </div>

                <div class="stat">
                    <div class="stat-number">86%</div>
                    <div class="stat-label">
                        Average Quiz Score
                    </div>
                </div>

                <div class="stat">
                    <div class="stat-number">5</div>
                    <div class="stat-label">
                        Badges Earned
                    </div>
                </div>

            </section>


            <!-- MOTIVATION -->

            <section class="motivation">

                <h2>
                    🚀 Keep Going, Quantum Explorer!
                </h2>

                <p>
                    One more challenge. One more concept.
                    One more step toward mastering quantum computing.
                </p>

            </section>

        </main>

    </body>

    </html>
    """)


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

        if (
            stored_otp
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
                    new_password,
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
                    "  ✓",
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
        debug=True
    )