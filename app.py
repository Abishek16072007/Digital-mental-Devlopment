from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
import torch
import torch.nn as nn
import torchvision.transforms as transforms
from PIL import Image
import io
import base64
from config import Config

# ------------------- Flask App -------------------
app = Flask(__name__)
app.config.from_object(Config)

# ------------------- Database -------------------
db = SQLAlchemy(app)

# ------------------- Student Model -------------------
class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)

    def __repr__(self):
        return f"<Student {self.student_id}>"

# Create DB tables
with app.app_context():
    db.create_all()

# ------------------- Device -------------------
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print("Using device:", device)

# ------------------- Smile Detection Model -------------------
class EmotionCNN(nn.Module):
    def __init__(self, num_classes):
        super(EmotionCNN, self).__init__()
        self.features = nn.Sequential(
            nn.Conv2d(1, 32, 3, padding=1), nn.ReLU(), nn.BatchNorm2d(32), nn.MaxPool2d(2),
            nn.Conv2d(32, 64, 3, padding=1), nn.ReLU(), nn.BatchNorm2d(64), nn.MaxPool2d(2),
            nn.Conv2d(64, 128, 3, padding=1), nn.ReLU(), nn.BatchNorm2d(128), nn.MaxPool2d(2)
        )
        self.classifier = nn.Sequential(
            nn.Dropout(0.5),
            nn.Linear(128*6*6, 256),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(256, num_classes)
        )

    def forward(self, x):
        x = self.features(x)
        x = x.view(x.size(0), -1)
        x = self.classifier(x)
        return x

# Load model
num_classes = 2
model_path = r"C:\Users\kbabi\Abishek Hackathon project\Models\Train2.pth"
model = EmotionCNN(num_classes)
model.load_state_dict(torch.load(model_path, map_location=device))
model.to(device)
model.eval()
print("✅ Smile Detection Model Loaded!")

# Transforms
transform = transforms.Compose([
    transforms.Grayscale(num_output_channels=1),
    transforms.Resize((48,48)),
    transforms.ToTensor(),
    transforms.Normalize((0.5,), (0.5,))
])

# ------------------- Admin Password -------------------
ADMIN_PASSWORD = "mindmate123"  # Change this as needed

# ------------------- Routes -------------------

# Home
@app.route("/")
def home():
    return redirect(url_for("login"))

# Login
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

# ------------------- Admin Page -------------------
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        password = request.form.get("password")
        student_id = request.form.get("student_id")
        email = request.form.get("email")

        if password != ADMIN_PASSWORD:
            flash("Wrong admin password ❌", "danger")
        else:
            existing = Student.query.filter_by(student_id=student_id).first()
            if existing:
                flash("Student ID already exists ❌", "danger")
            else:
                new_student = Student(student_id=student_id, email=email)
                db.session.add(new_student)
                db.session.commit()
                flash(f"Student {student_id} added successfully ✅", "success")

    students = Student.query.all()
    return render_template("admin.html", students=students)

# Edit Student
@app.route("/edit_student/<int:id>", methods=["GET", "POST"])
def edit_student(id):
    student = Student.query.get_or_404(id)
    if request.method == "POST":
        student.student_id = request.form["student_id"]
        student.email = request.form["email"]
        db.session.commit()
        flash(f"Student {student.student_id} updated successfully ✅", "success")
        return redirect(url_for("admin"))
    return render_template("edit_student.html", student=student)

# Delete Student
@app.route("/delete_student/<int:id>", methods=["POST"])
def delete_student(id):
    student = Student.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    flash(f"Student {student.student_id} deleted ✅", "success")
    return redirect(url_for("admin"))

# ------------------- Facial Scan -------------------
@app.route("/facialscan", methods=["GET","POST"])
def facialscan():
    result = None
    image_data = None
    if request.method == "POST":
        if "image" not in request.files:
            result = {"label":"Error", "probability":0.0}
        else:
            file = request.files["image"]
            img = Image.open(io.BytesIO(file.read()))
            img_for_model = transform(img).unsqueeze(0).to(device)

            buffered = io.BytesIO()
            img.save(buffered, format="PNG")
            image_data = base64.b64encode(buffered.getvalue()).decode()

            with torch.no_grad():
                output = model(img_for_model)
                probs = torch.softmax(output, dim=1)
                prob_smile = probs[0][1].item()
                label = "Smiling" if prob_smile > 0.5 else "Not Smiling"
                result = {"label": label, "probability": round(prob_smile,2)}

    return render_template("facialscan.html", result=result, image_data=image_data)

# ------------------- PHQ-9 Survey -------------------
@app.route("/phq9survey", methods=["GET","POST"])
def phq9survey():
    if request.method == "POST":
        answers = request.form.to_dict()
        print("PHQ-9 Answers:", answers)
        return render_template("phq9survey.html", submitted=True)
    return render_template("phq9survey.html", submitted=False)

@app.route("/submit_phq9", methods=["POST"])
def submit_phq9():
    answers = [int(request.form[f"q{i}"]) for i in range(1, 10)]
    total_score = sum(answers)

    if total_score <= 4:
        message = "Your mood seems good! Keep taking care of yourself 🌟"
    elif total_score <= 9:
        message = "Mild symptoms detected. Try some self-care and relaxing activities 😊"
    elif total_score <= 14:
        message = "Moderate symptoms. Consider talking to a counselor 💬"
    elif total_score <= 19:
        message = "Moderately severe symptoms. Please reach out to a professional 🧑‍⚕️"
    else:
        message = "Severe symptoms. It's important to get help immediately 🚨"

    return render_template("phq9_result.html", score=total_score, message=message)

# ------------------- Other Pages -------------------
@app.route("/chatbot")
def chatbot():
    return render_template("chatbot.html")

@app.route("/game")
def game():
    return render_template("game.html")

@app.route("/questionnaires")
def questionnaires():
    return redirect(url_for("phq9survey"))

@app.route("/contact")
def contact():
    return render_template("contact.html")

@app.route("/motivation")
def motivation():
    return render_template("motivation.html")

# ------------------- Run Flask -------------------
if __name__ == "__main__":
    app.run(debug=True)
