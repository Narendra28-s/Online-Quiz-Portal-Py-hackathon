# Online Quiz Portal

## Project Overview
The Online Quiz Portal is a web-based application developed using Python and Flask. It allows students to attend online quizzes and teachers to manage quizzes, monitor student performance, and manage student accounts.

## Technologies Used
- Python
- Flask
- HTML5
- CSS3
- Jinja2
- SQLite
- Werkzeug

## Main Features

### Student
- Student login
- View available quizzes
- Attend multiple-choice quizzes
- View quiz results

### Teacher
- Teacher login
- View student quiz performance
- Monitor scores and grades
- Reset student quiz attempts
- Unlock locked student accounts

### Security
- Password hashing
- Login account locking after 3 failed attempts
- Teacher-controlled account unlocking

## Project Structure

```text
Online_Quiz_Portal/
│
├── app.py
├── requirements.txt
├── README.md
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── student_dashboard.html
│   ├── teacher_dashboard.html
│   ├── quiz_list.html
│   ├── attempt_quiz.html
│   └── result.html
│
└── static/
    └── style.css
```

## How to Run the Project

1. Clone the repository:

```bash
git clone https://github.com/Narendra28-s/Online-Quiz-Portal-Py-hackathon.git
```

2. Open the project folder:

```bash
cd Online-Quiz-Portal-Py-hackathon
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run the application:

```bash
python app.py
```

5. Open your browser and visit:

```text
http://127.0.0.1:5000
```

## Developed By
Narendra S

MCA – Generative AI

## Conclusion
This project provides a simple and secure platform for conducting online quizzes and managing student performance.