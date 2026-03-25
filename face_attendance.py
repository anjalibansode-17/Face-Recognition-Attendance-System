import cv2
import numpy as np
import os
from datetime import datetime
import mysql.connector

#Database Connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="system",
    database="face_attendance"
)
cursor = db.cursor()

# Face Cascade for face detection
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

#Dataset
DATASET_PATH = "dataset"
os.makedirs(DATASET_PATH, exist_ok=True)

recognizer = cv2.face.LBPHFaceRecognizer_create()

FACE_SIZE = (200, 200)

#Capture Face for Registration
def capture_face(student_id):
    cam = cv2.VideoCapture(0)
    count = 0

    user_path = os.path.join(DATASET_PATH, student_id)
    os.makedirs(user_path, exist_ok=True)

    while True:
        ret, frame = cam.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            count += 1
            face = gray[y:y+h, x:x+w]
            face = cv2.resize(face, FACE_SIZE)

            cv2.imwrite(f"{user_path}/{count}.jpg", face)
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)

        cv2.imshow("Capture Face - Press ESC to Exit", frame)

        if cv2.waitKey(1) & 0xFF == 27 or count >= 40:
            break

    cam.release()
    cv2.destroyAllWindows()
    return "Face captured successfully"

#Train model with captured faces
def train_model():
    faces = []
    labels = []
    label_map = {}
    label_id = 0

    for student_id in os.listdir(DATASET_PATH):
        student_path = os.path.join(DATASET_PATH, student_id)
        if not os.path.isdir(student_path):
            continue

        label_map[label_id] = student_id

        for img in os.listdir(student_path):
            img_path = os.path.join(student_path, img)
            image = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)

            if image is None:
                continue

            image = cv2.resize(image, FACE_SIZE)
            faces.append(image)
            labels.append(label_id)

        label_id += 1

    recognizer.train(faces, np.array(labels))
    recognizer.save("trainer.yml")

    with open("labels.txt", "w") as f:
        for k, v in label_map.items():
            f.write(f"{k},{v}\n")

    return "Model trained successfully"

#Mark attendance using face recognition
def mark_attendance(subject_name):
    recognizer.read("trainer.yml")

    labels = {}
    with open("labels.txt") as f:
        for line in f:
            k, v = line.strip().split(",")
            labels[int(k)] = v.strip()

    cam = cv2.VideoCapture(0)
    today = datetime.now().date()
    marked = set()

    while True:
        ret, frame = cam.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            face = gray[y:y+h, x:x+w]
            face = cv2.resize(face, FACE_SIZE)

            label_id, confidence = recognizer.predict(face)

            # LBPH: lower confidence = better match
            if confidence < 85:
                student_id = labels[label_id]

                cursor.execute(
                    "SELECT name FROM students WHERE student_id = %s",
                    (student_id,)
                )
                result = cursor.fetchone()
                student_name = result[0] if result else student_id

                cursor.execute(
                    """
                    SELECT id FROM attendance
                    WHERE student_id = %s
                    AND subject_name = %s
                    AND date = %s
                    """,
                    (student_id, subject_name, today)
                )

                if not cursor.fetchone() and student_id not in marked:
                    cursor.execute(
                        """
                        INSERT INTO attendance
                        (student_id, name, subject_name, date, time, status)
                        VALUES (%s,%s,%s,%s,%s,%s)
                        """,
                        (
                            student_id,
                            student_name,
                            subject_name,
                            today,
                            datetime.now().time(),
                            "Present"
                        )
                    )
                    db.commit()
                    marked.add(student_id)

                text = student_name
                color = (0, 255, 0)
            else:
                text = "Unknown"
                color = (0, 0, 255)

            cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
            cv2.putText(
                frame,
                text,
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                color,
                2
            )

        cv2.imshow("Mark Attendance - Press ESC to Exit", frame)

        if cv2.waitKey(1) & 0xFF == 27:
            break

    cam.release()
    cv2.destroyAllWindows()
    return "Attendance marked successfully"