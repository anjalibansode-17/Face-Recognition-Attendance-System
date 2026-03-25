import cv2
import numpy as np
import os
from datetime import datetime
import mysql.connector
import tkinter as tk
from tkinter import messagebox

# DB Connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="system",
    database="face_attendance"
)
cursor = db.cursor()

# Haar Cascade Classifier for Face Detection
face_cascade = cv2.CascadeClassifier(
    "haarcascade_frontalface_default.xml"
)

# Dataset
DATASET_PATH = "dataset"
if not os.path.exists(DATASET_PATH):
    os.mkdir(DATASET_PATH)

recognizer = cv2.face.LBPHFaceRecognizer_create()

# Face Capturing
def capture_face():
    name = name_entry.get().strip()
    if name == "":
        messagebox.showerror("Error", "Enter Name")
        return

    cam = cv2.VideoCapture(0)
    count = 0
    user_path = os.path.join(DATASET_PATH, name)

    if not os.path.exists(user_path):
        os.mkdir(user_path)

    while True:
        ret, frame = cam.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            count += 1
            face = gray[y:y+h, x:x+w]
            cv2.imwrite(f"{user_path}/{count}.jpg", face)
            cv2.rectangle(frame, (x,y), (x+w,y+h), (0,255,0), 2)

        cv2.imshow("Capture Face - Press ESC to Exit", frame)

        if cv2.waitKey(1) & 0xFF == 27 or count >= 50:
            break

    cam.release()
    cv2.destroyAllWindows()
    messagebox.showinfo("Success", "Face Captured Successfully")

# Model Training
def train_model():
    faces = []
    labels = []
    label_dict = {}
    label_id = 0

    for person in os.listdir(DATASET_PATH):
        person_path = os.path.join(DATASET_PATH, person)
        if not os.path.isdir(person_path):
            continue

        label_dict[label_id] = person

        for img in os.listdir(person_path):
            img_path = os.path.join(person_path, img)
            image = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
            faces.append(image)
            labels.append(label_id)

        label_id += 1

    recognizer.train(faces, np.array(labels))
    recognizer.save("trainer.yml")

    with open("labels.txt", "w") as f:
        for k, v in label_dict.items():
            f.write(f"{k},{v}\n")

    messagebox.showinfo("Success", "Training Completed")

# Attendance Marking
def mark_attendance():
    recognizer.read("trainer.yml")

    labels = {}
    with open("labels.txt", "r") as f:
        for line in f:
            k, v = line.strip().split(",")
            labels[int(k)] = v

    cam = cv2.VideoCapture(0)
    marked_today = set()

    while True:
        ret, frame = cam.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            face = gray[y:y+h, x:x+w]
            id_, confidence = recognizer.predict(face)

            if confidence < 60:
                name = labels[id_]

                today = datetime.now().date()
                now_time = datetime.now().time()

                if name not in marked_today:
                    cursor.execute(
                        "INSERT INTO attendance (student_id, name, date, time, status) VALUES (%s,%s,%s,%s,%s)",
                        (None, name, today, now_time, "Present")
                    )
                    db.commit()
                    marked_today.add(name)

                cv2.putText(frame, name, (x, y-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0,255,0), 2)
            else:
                cv2.putText(frame, "Unknown", (x, y-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0,0,255), 2)

            cv2.rectangle(frame, (x,y), (x+w,y+h), (255,0,0), 2)

        cv2.imshow("Attendance - Press ESC to Exit", frame)

        # ✅ CAMERA CLOSE FIX
        if cv2.waitKey(1) & 0xFF == 27:
            break

    cam.release()
    cv2.destroyAllWindows()

# Monthly Attendance Report
def show_report():
    cursor.execute("""
        SELECT name, COUNT(*) 
        FROM attendance 
        GROUP BY name
    """)
    result = cursor.fetchall()

    report = ""
    for row in result:
        report += f"{row[0]} : {row[1]} days\n"

    if report == "":
        report = "No attendance records found."

    messagebox.showinfo("Monthly Attendance Report", report)

#GUI
root = tk.Tk()
root.title("SmartMark")
root.geometry("350x350")

tk.Label(root, text="Enter Name").pack(pady=5)
name_entry = tk.Entry(root)
name_entry.pack(pady=5)

tk.Button(root, text="Capture Face", command=capture_face).pack(pady=5)
tk.Button(root, text="Train Model", command=train_model).pack(pady=5)
tk.Button(root, text="Mark Attendance", command=mark_attendance).pack(pady=5)
tk.Button(root, text="Monthly Report", command=show_report).pack(pady=5)

root.mainloop()
