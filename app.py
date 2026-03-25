from flask import Flask, render_template, request, redirect, session, flash
import mysql.connector
import face_attendance as fa

app = Flask(__name__)
app.secret_key = "smartmark_secret"

#Database Connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="system",
    database="face_attendance"
)
cursor = db.cursor(dictionary=True)

#Role Selection
@app.route("/")
def role():
    return render_template("role.html")

#Student Flow

@app.route("/student/register", methods=["GET", "POST"])
def student_register():
    if request.method == "POST":
        name = request.form["name"]
        student_id = request.form["student_id"]
        course = request.form["course"]
        year = request.form["year"]

        cursor.execute(
            "SELECT * FROM students WHERE student_id = %s",
            (student_id,)
        )
        student = cursor.fetchone()

        if not student:
            cursor.execute(
                """
                INSERT INTO students (student_id, name, course, year, face_trained)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (student_id, name, course, year, 0)
            )
            db.commit()

        session.clear()
        session["role"] = "student"
        session["student_id"] = student_id

        return redirect("/student/setup")

    return render_template("student_register.html")


@app.route("/student/setup")
def student_setup():
    if session.get("role") != "student":
        return redirect("/")

    cursor.execute(
        "SELECT face_trained FROM students WHERE student_id = %s",
        (session["student_id"],)
    )
    trained = cursor.fetchone()["face_trained"]

    if trained:
        return redirect("/student/home")

    return render_template("student_setup.html")


@app.route("/student/capture")
def student_capture():
    if session.get("role") != "student":
        return redirect("/")

    fa.capture_face(session["student_id"])
    flash("Face captured successfully. Please train your face next.", "success")
    return redirect("/student/setup")


@app.route("/student/train")
def student_train():
    if session.get("role") != "student":
        return redirect("/")

    fa.train_model()

    cursor.execute(
        "UPDATE students SET face_trained = 1 WHERE student_id = %s",
        (session["student_id"],)
    )
    db.commit()

    flash("Face trained successfully! You can now mark attendance.", "success")
    return redirect("/student/home")


@app.route("/student/home")
def student_home():
    if session.get("role") != "student":
        return redirect("/")

    cursor.execute(
        "SELECT course, year FROM students WHERE student_id = %s",
        (session["student_id"],)
    )
    student = cursor.fetchone()

    cursor.execute(
        """
        SELECT subject_name, teacher_name
        FROM courses
        WHERE course = %s AND year = %s
        """,
        (student["course"], student["year"])
    )
    subjects = cursor.fetchall()

    return render_template("student_home.html", subjects=subjects)


@app.route("/student/mark/<subject>")
def student_mark_attendance(subject):
    if session.get("role") != "student":
        return redirect("/")

    fa.mark_attendance(subject)
    flash(f"Attendance marked successfully for {subject}.", "success")
    return redirect("/student/home")

# Professor Flow

@app.route("/professor", methods=["GET", "POST"])
def professor_register_login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        name = request.form.get("name")

        cursor.execute(
            "SELECT * FROM professors WHERE email = %s",
            (email,)
        )
        prof = cursor.fetchone()

        if not prof:
            cursor.execute(
                """
                INSERT INTO professors (name, email, password)
                VALUES (%s, %s, %s)
                """,
                (name, email, password)
            )
            db.commit()
        else:
            if prof["password"] != password:
                flash("Invalid credentials", "danger")
                return redirect("/professor")

        session.clear()
        session["role"] = "professor"
        session["prof_email"] = email

        return redirect("/professor/home")

    return render_template("professor_form.html")


@app.route("/professor/home")
def professor_home():
    if session.get("role") != "professor":
        return redirect("/")

    cursor.execute(
        "SELECT name FROM professors WHERE email = %s",
        (session["prof_email"],)
    )
    prof = cursor.fetchone()

    cursor.execute(
        """
        SELECT subject_name
        FROM courses
        WHERE teacher_email = %s
        """,
        (session["prof_email"],)
    )
    subjects = cursor.fetchall()

    return render_template(
        "professor_home.html",
        subjects=subjects,
        prof_name=prof["name"]
    )

@app.route("/professor/report/<subject>")
def professor_report(subject):
    if session.get("role") != "professor":
        return redirect("/")

    cursor.execute(
        """
        SELECT s.student_id, s.name, COUNT(*) AS days_present
        FROM attendance a
        JOIN students s ON s.student_id = a.student_id
        WHERE LOWER(TRIM(a.subject_name)) = LOWER(TRIM(%s))
        GROUP BY s.student_id, s.name
        """,
        (subject,)
    )
    report = cursor.fetchall()

    return render_template("report.html", report=report, subject=subject)

# Logout

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# Run app
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)