# SmartMark-Face-Recognition-Attendance-System

SmartMark – Face Recognition Attendance System is a web-based application that automates student attendance using computer vision and database integration. 
The system eliminates manual attendance, reduces proxy entries, and ensures accurate real-time tracking. 
Features include student registration with course and year details, face capture using webcam, face recognition using the LBPH algorithm, real-time attendance marking, role-based access for students and professors, subject-wise attendance reports, duplicate attendance prevention (once per subject per day), secure data storage using MySQL, and a clean responsive interface. Technologies used include Flask for backend, HTML CSS Bootstrap for frontend, MySQL for database, and OpenCV with Haar Cascade and LBPH for face detection and recognition. 
System workflow: Student registers with details → captures face images → trains the model → marks attendance using camera → system verifies identity and stores attendance → professor logs in → views assigned subjects → generates attendance reports. 
Database includes students table (student details and training status), professors table (login credentials), courses table (mapping of subjects and professors), and attendance table (records of date, time, subject, and status). 
Setup steps: clone the repository → install dependencies (Flask, OpenCV, MySQL connector, NumPy) → create MySQL database face_attendance → create required tables → run app.py → open localhost in browser. 
Limitations include dependency on webcam and lighting conditions and lack of mobile camera support. Future scope includes mobile integration, cloud deployment, and advanced deep learning models. 
Overall, the project demonstrates integration of computer vision, database systems, and full-stack development to create an efficient automated attendance solution.
