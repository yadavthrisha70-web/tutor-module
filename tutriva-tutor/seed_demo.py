"""Create a demo student and 3 pending requests for a tutor, so the Booking Requests page has data.
Usage: python seed_demo.py tutor@email.com"""
import sys
from datetime import date, timedelta
from werkzeug.security import generate_password_hash
from app import app
import db

if len(sys.argv) != 2:
    sys.exit('Usage: python seed_demo.py <tutor email>')

with app.app_context():
    tutor = db.query("SELECT id FROM users WHERE email=%s AND role='tutor'", (sys.argv[1].lower(),), one=True)
    if not tutor: sys.exit('No tutor with that email. Register first.')
    stu = db.query("SELECT id FROM users WHERE email='student.demo@example.com'", one=True)
    sid = stu['id'] if stu else db.execute(
        "INSERT INTO users (name,email,phone,password_hash,role) VALUES ('Aisha Rahman','student.demo@example.com','0700000000',%s,'student')",
        (generate_password_hash('Student123'),))[0]
    d = lambda n: date.today() + timedelta(days=n)
    rows = [(sid, tutor['id'], 'Mathematics', d(2), '16:00', '17:00', 'online', 'Need help with calculus before my mid-term.'),
            (sid, tutor['id'], 'Physics', d(3), '10:00', '11:30', 'offline', 'Prefer to meet near the library.'),
            (sid, tutor['id'], 'Chemistry', d(5), '18:00', '19:00', 'online', '')]
    for r in rows:
        db.execute('INSERT INTO bookings (student_id,tutor_id,subject,booking_date,start_time,end_time,mode,note) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)', r)
    print('Added 3 pending requests.')
