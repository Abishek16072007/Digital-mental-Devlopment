from flask import render_template, request, redirect, url_for, flash, session
from app.models import Student
from app import db

def init_app(app):
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            student_id = request.form.get("student_id")
            email = request.form.get("email")

            student = Student.query.filter_by(student_id=student_id, email=email).first()
            if student:
                session["student_id"] = student.student_id
                flash("Login successful ✅", "success")
                return redirect(url_for("dashboard"))
            else:
                flash("Invalid Student ID or Email ❌", "danger")

        return render_template("login.html")

    # Dashboard
    @app.route("/dashboard")
    def dashboard():
        if "student_id" not in session:
            flash("Please log in first ❌", "warning")
            return redirect(url_for("login"))
        name = session.get("student_id", "Dear")
        return render_template("dashboard.html", name=name)

    # Logout
    @app.route("/logout")
    def logout():
        session.clear()
        flash("Logged out successfully ✅", "success")
        return redirect(url_for("login"))
