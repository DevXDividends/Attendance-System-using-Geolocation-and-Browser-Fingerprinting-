import sqlite3
from tkinter import Image
from aiohttp import Fingerprint
from flask_migrate import Migrate
from flask_socketio import SocketIO
from flask import current_app, g, Flask, render_template, redirect, send_file, send_from_directory, url_for, session, request, flash, get_flashed_messages
from flask import Response,jsonify
from datetime import datetime, timezone  # ✅ Correct import
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_wtf import FlaskForm
from openpyxl import Workbook
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import InputRequired
from flask_bcrypt import Bcrypt
import  sys, numpy as np, json, os, base64, joblib
from io import BytesIO
import os, io, base64, logging
from time import sleep
import pandas as pd
from werkzeug.utils import secure_filename 
import subprocess
import random
from flask_mail import Mail, Message
import pandas as pd
app = Flask(__name__, static_folder='static')
from geopy.distance import geodesic
import requests
import keys
account_sid = keys.account_sid
auth_token = keys.auth_token
from sqlalchemy import func
from collections import Counter
from collections import Counter
from datetime import datetime
import pandas as pd  
from datetime import datetime
import pytz  # Import pytz for timezone handling
import pandas as pd
from openpyxl import load_workbook
from flask import request, redirect, url_for
import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from io import BytesIO
from sqlalchemy import and_, or_  # ✅ Import these functions
from datetime import timedelta
from geopy.distance import geodesic  # For calculating distances between latitude/longitude points
import requests  # For making API calls to fetch location data from IP addresses


app = Flask(__name__)
app.config['SECRET_KEY'] = 'attendance_noproxy'  # ✅ Set a secure secret key

#AISSMS_COORDINATES = (18.494705,73.851338) #Home coordinates

AISSMS_COORDINATES = (18.531504, 73.866406) # AISSMS coordinates

# 🔹 Mapping short usernames to full teacher names
full_name_mapping = {
    "sssonawane": "Sunil Sonawane",
    "vrpalandurkar": "Varsha Palandurkar",
    "abdodake": "Ashwini Dodake",
    "vvshetkar": "Vishal Shetkar",
    
    "rbgurav": "Rohini Gurav",
    "askhandagale": "Anjali Khandagale",
    "sashete":"Santoshi Shete"
}


@app.after_request
def add_header(response):
    response.cache_control.no_store = True
    return response

socketio = SocketIO(app)

# Use SQLite database file named 'users.db' located in the project directory
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
db = SQLAlchemy(app)
migrate = Migrate(app, db)  # ✅ Initialize Flask-Migrate


# Configuration for Gmail SMTP
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'adityadengale16@gmail.com'  # Replace with your email
app.config['MAIL_PASSWORD'] = 'umed ybkk akxd xdjv'   # Replace with your password or app-specific password

mail = Mail(app)


# Define the TimeSlot model (similar to the AttendancePost model)
class NewStudent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    roll_no = db.Column(db.String(50), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    batch = db.Column(db.String(50), nullable=False)
    phoneno = db.Column(db.String(15), nullable=False)

class FeedbackSubmitted(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rollno = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    teacher_id = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='submitted')
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)


    def __repr__(self):
        return f"<FeedbackSubmitted id={self.id}, name={self.name}, status={self.status}, teacher_id={self.teacher_id}>"

    # ✅ ADD the missing Feedback model here!
class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    teacher_id = db.Column(db.Integer, nullable=False)
    is_active_for_students = db.Column(db.Boolean, default=False)  # New field

@app.route("/post_feedback", methods=['GET', 'POST'])
def post_feedback():
    if request.method == 'POST':
        start_time = datetime.strptime(request.form['start_time'], "%Y-%m-%dT%H:%M")
        end_time = datetime.strptime(request.form['end_time'], "%Y-%m-%dT%H:%M")
        selected_teachers = request.form.getlist('selected_teachers')

        if start_time >= end_time:
            flash("End time must be after start time.", "danger")
            return redirect(url_for('post_feedback'))

        for teacher_id in selected_teachers:
            teacher_id = int(teacher_id)  # Ensure integer conversion

            # ✅ Check if feedback already exists within this time range
            existing_feedback = Feedback.query.filter(
                Feedback.teacher_id == teacher_id,
                Feedback.start_time <= end_time,
                Feedback.end_time >= start_time
            ).first()

            if existing_feedback:
                flash(f"Feedback for teacher {teacher_id} already exists in the selected time range.", "warning")
                continue  # Skip duplicate entries

            # ✅ Insert new feedback entry with is_active_for_students=True
            feedback = Feedback(
                start_time=start_time,
                end_time=end_time,
                teacher_id=teacher_id,
                is_active_for_students=True  # Mark as active for students
            )
            db.session.add(feedback)

        db.session.commit()
        flash("Feedback posted successfully!", "success")
        
        # ✅ Redirect to admin.html after successful posting
        return redirect(url_for('admin_page'))  

    # ✅ Automatically mark expired feedback as inactive
    current_time = datetime.utcnow()
    expired_feedback = Feedback.query.filter(Feedback.end_time < current_time, Feedback.is_active_for_students == True).all()

    for fb in expired_feedback:
        fb.is_active_for_students = False  # Mark expired feedback as inactive

    db.session.commit()  # ✅ Save changes

    teachers = TeacherMap.query.all()  
    return render_template("post_feedback.html", teachers=teachers)


@app.route('/submit_feedback', methods=['GET', 'POST'])
@login_required
def submit_feedback():
    print("Session Data:", {"username": session.get("username"), "teacher_index": session.get("teacher_index")})

    local_tz = pytz.timezone('Asia/Kolkata')
    utc_tz = pytz.utc

    all_feedback = Feedback.query.all()
    active_feedback = []
    current_utc_time = datetime.utcnow().replace(tzinfo=utc_tz)

    for feedback in all_feedback:
        local_start_time = local_tz.localize(feedback.start_time)
        utc_start_time = local_start_time.astimezone(utc_tz)

        local_end_time = local_tz.localize(feedback.end_time)
        utc_end_time = local_end_time.astimezone(utc_tz)

        if utc_start_time <= current_utc_time <= utc_end_time:
            active_feedback.append(feedback)

    if not active_feedback:
        print("No active feedback found. Redirecting to feedback_not_available page.")
        flash("No active feedback is available at this time. Please check back later.", "info")
        return redirect(url_for('feedback_not_available'))

    teacher_ids = [feedback.teacher_id for feedback in active_feedback]
    teachers = TeacherMap.query.filter(TeacherMap.sno.in_(teacher_ids)).all()

    current_index = session.get('teacher_index', 0)
    print(f"Current Teacher Index: {current_index}")

    # ✅ Get roll_no from session (username is same as roll_no)
    roll_no = session.get('username')

    # ✅ Fetch student details where roll_no = username
    student = Student.query.filter_by(roll_no=roll_no).first()
    if not student:
        flash("Error: Student not found. Please log in again.", "danger")
        return redirect(url_for('login'))

    name = student.name  # Get the name from the student table
    print(f"Roll No: {roll_no}, Name: {name}")

    if current_index >= len(teachers):
        print("All selected teachers' feedback submitted. Storing feedback record...")

        for teacher in teachers:
            existing_feedback = FeedbackSubmitted.query.filter_by(rollno=roll_no, teacher_id=teacher.sno).first()
            if not existing_feedback:
                feedback_entry = FeedbackSubmitted(
                    rollno=roll_no,
                    name=name,
                    status="Not Submitted",
                    timestamp=datetime.utcnow(),
                    teacher_id=teacher.sno
                )
                db.session.add(feedback_entry)

        try:
            db.session.commit()
            print("Feedback record stored successfully.")
        except Exception as e:
            db.session.rollback()
            print(f"Error storing feedback record: {e}")
            flash("An error occurred while submitting feedback. Please try again.", "error")
            return redirect(url_for('submit_feedback'))

        session.pop('teacher_index', None)  
        flash("Feedback submitted for all assigned teachers. Thank you!", "success")
        return redirect(url_for('home'))

    teacher = teachers[current_index]
    print(f"Current Teacher: {teacher.teacherName}")

    existing_feedback = FeedbackSubmitted.query.filter_by(rollno=roll_no, teacher_id=teacher.sno).first()
    if existing_feedback and existing_feedback.status == "Submitted":
        print(f"Feedback already submitted for {teacher.teacherName}. Redirecting to feedback_already_submitted page.")
        return redirect(url_for('feedback_already_submitted'))

    if request.method == 'POST':
        print(f"Submitting Feedback for {teacher.teacherName} -> Roll No: {roll_no}, Name: {name}")

        feedback_submission = FeedbackSubmitted(
            rollno=roll_no,
            name=name,
            status="Submitted",
            timestamp=datetime.utcnow(),
            teacher_id=teacher.sno
        )
        db.session.add(feedback_submission)
        db.session.commit()

        session['teacher_index'] = current_index + 1
        return redirect(url_for('submit_feedback'))

    return render_template('submit_feedback.html', teacher=teacher)

@app.route('/view_feedback')
@login_required
def view_feedback():
    # Ensure only HOD can access this page
    if session.get('role') != 'HOD':
        flash("Access Denied! Only HODs can view this page.", "danger")
        return redirect(url_for('home'))

    # Fetch feedback submission data
    feedback_data = FeedbackSubmitted.query.all()
    
    return render_template('view_feedback.html', feedback_data=feedback_data)


@app.route('/feedback_not_available')
def feedback_not_available():
    return render_template('feedback_not_available.html')

@app.route('/feedback_already_submitted')
def feedback_already_submitted():
    return render_template('feedback_already_submitted.html')

# Route to display the add student form
@app.route('/add_new_students')
def add_new_students():
    return render_template('add_new_students.html')

@app.route('/upload_students', methods=['POST'])
def upload_students():
    try:
        roll_nos = request.form.getlist('roll_no[]')
        names = request.form.getlist('name[]')
        emails = request.form.getlist('email[]')
        batches = request.form.getlist('batch[]')
        phonenos = request.form.getlist('phoneno[]')

        for roll_no, name, email, batch, phoneno in zip(roll_nos, names, emails, batches, phonenos):
            if roll_no or name or email or batch or phoneno:  # Ensure at least one field is filled
                new_student = NewStudent(
                    roll_no=roll_no,
                    name=name,
                    email=email,
                    batch=batch,
                    phoneno=phoneno
                )
                db.session.add(new_student)

        db.session.commit()
        flash('Students uploaded successfully!', 'success')
    except Exception as e:
        print(f"Error uploading students: {e}")
        flash('An error occurred while uploading students.', 'danger')

    return redirect(url_for('home'))


class AttendancePost(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(200), nullable=False)
    date_time = db.Column(db.DateTime, nullable=False)
    batch = db.Column(db.String(20), nullable=False)
    posted_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)

    def is_active(self):
      if self.expires_at.tzinfo is None:  # ✅ Convert to timezone-aware if naive
         expires_at = self.expires_at.replace(tzinfo=timezone.utc)
      else:
        expires_at = self.expires_at

      return datetime.now(timezone.utc) < expires_at  # ✅ Now both are timezone-awareed
    
class Authenticate(db.Model, UserMixin):
    sno = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(200), nullable=False, unique=True)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200), nullable=True, unique=True)  # ✅ Corrected Indentation
    profile_pic = db.Column(db.String(300), nullable=True, default="static/images/admin.jpg")  # ✅ Corrected Indentation
    fingerprint = db.Column(db.String(512), nullable=True)  # 🔥 New Field


    def __repr__(self) -> str:
        return f"{self.sno} - {self.username} - {self.email} - {self.profile_pic}"

    def get_id(self):
        return str(self.sno)

class TimeSlot(db.Model):
    __tablename__ = 'time_slots'  # Correct table name
    id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(100), nullable=False)
    date_time = db.Column(db.DateTime, nullable=False)
    batch = db.Column(db.String(20), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)

    
class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    roll_no = db.Column(db.String(10), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=False, nullable=False)
    batch = db.Column(db.String(50), nullable=False)
    phone_no = db.Column(db.String, unique=True, nullable = False)


    def __repr__(self):
        return f"{self.roll_number} - {self.name}"



class AttendanceRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    roll_no = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    date = db.Column(db.Date, nullable=False)
    batch = db.Column(db.String(10), nullable=True)
    subject = db.Column(db.String(100), nullable=False)
    present = db.Column(db.String(1), default='n')  # 'y' for present, 'n' for absent



class TeacherMap(db.Model):
    sno = db.Column(db.Integer, primary_key=True)
    teacherName = db.Column(db.String(200), nullable=False, unique=True)
    subject = db.Column(db.String(200), nullable=False)
    post = db.Column(db.String(100), nullable=True) 

class TimeTable(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    batch = db.Column(db.String(20), nullable=False)
    day = db.Column(db.String(20), nullable=False)
    slot1 = db.Column(db.String(200))
    slot2 = db.Column(db.String(200))
    slot3 = db.Column(db.String(200))
    slot4 = db.Column(db.String(200))
    slot5 = db.Column(db.String(200))
    slot6 = db.Column(db.String(200))
    slot7 = db.Column(db.String(200))
    slot8 = db.Column(db.String(200))
    def __repr__(self):
        return f"{self.day}"

class markedAttendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date,nullable=False)
    batch = db.Column(db.String(20),nullable=False)
    slot = db.Column(db.String(200),nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return Authenticate.query.get(int(user_id))


'''
@app.route("/", methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        uname = request.form['uname']
        pwd = request.form['pwd']

        user = Authenticate.query.filter_by(username=uname).first()
        if user and (user.password == pwd):
            login_user(user)
            if current_user.is_authenticated:
                flash('Login Successful!','info')

            session['role'] = user.role
            return redirect(url_for('home'))
        else:
            flash('Invalid Credentials','danger')
            return render_template('login.html', error="Invalid credentials")

    return render_template("login.html")
'''


@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        uname = request.form.get('uname')
        password = request.form.get('pwd')
        fingerprint_hash = request.form.get('fingerprint')  # ✅ Get fingerprint from JS

        user = Authenticate.query.filter_by(username=uname).first()

        if user and user.password == password:  # ✅ No bcrypt, plain text password check
            login_user(user)

            # ✅ Set session properties
            session.permanent = True  # Keeps session active
            session['user_id'] = user.sno  # Store user ID
            session['username'] = user.username
            session['role'] = user.role
            session['roll_no'] = user.sno  # Ensure roll_no is stored
            session['name'] = user.username  # Store student name
            session['teacher_index'] = 0  # Reset feedback progress

            # ✅ Fingerprint Authentication (Only for Students)
            if user.role == "user":
                print(f"\n[DEBUG] Generated Fingerprint for {uname}: {fingerprint_hash}\n")

                if not user.fingerprint:  # ✅ First-time login: Store fingerprint
                    user.fingerprint = fingerprint_hash
                    db.session.commit()
                    print(f"[INFO] New fingerprint stored for {uname}")

                else:  # ✅ Compare fingerprint for future logins
                    print(f"[DEBUG] Stored Fingerprint: {user.fingerprint}")
                    if user.fingerprint != fingerprint_hash:
                        print("[ALERT] Unauthorized device detected! Login blocked.")
                        flash("Unauthorized device detected! Please log in from your original device.", "danger")
                        logout_user()
                        return redirect(url_for('login'))  # Redirect back to login page

                session['fingerprint'] = fingerprint_hash  # Store fingerprint in session

            # ✅ Flash message based on role
            if user.role == "admin":
                flash("Admin Login Successful!", "success")
                return redirect(url_for('admin_page'))  # Redirect to admin page
            elif user.role == "HOD":
                flash("HOD Login Successful!", "success")
                return redirect(url_for('admin_page'))  # Redirect to admin page
            elif user.role == "user":  # ✅ Ensure students are redirected to home
                flash("Student Login Successful!", "success")
                return redirect(url_for('home'))  # Redirect to home page
            
        else:
            flash("Invalid username or password!", "danger")

    return render_template('login.html')



@app.route("/home")
@login_required
def home():
        user_id = session.get('user_id')
        # Fetch the subjects assigned to the teacher from the teacher_map table
        teacher_subjects = db.session.query(TeacherMap.subject).filter_by(teacherName=user_id).all()
        return render_template("home.html") 


@app.route("/showAdmin")
@login_required
def showAdmin():
    return render_template("admin_page.html") 

@app.route("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    flash("You have been logged out", "info")
    return redirect(url_for('login'))

@app.route('/addstudent')
def to_addStudent():
    return render_template('addStudent.html')

@app.route('/uploadStudentData')
def to_uploadStudentData():
    return render_template('uploadStudentData.html')

@app.route('/markattendance')
def markattendance():
    record1 = Student.query.filter_by(roll_no=current_user.username).first()
    u_name = record1.name
    email = record1.email
    print(u_name)
    return render_template('markAttendance.html',email=email,u_name=u_name)
    
@socketio.on('load_lectures')
def handle_load_lectures(data):
    print("Here")
    selected_day = data['selectedDay']
    print(selected_day)
    selected_batch = data['selectedBatch']
    print(selected_batch)
    if(selected_batch=="Lecture"):
        slots_data = TimeTable.query.filter_by(batch='1', day=selected_day).first()
        # Check if slots_data is not None to avoid errors
        if slots_data:
            print("Here i Am")
            # Iterate through each attribute of the record
            for attr, value in vars(slots_data).items():
                value_str = str(value)
                if '[PR]' in value_str:
                    # If it contains '[PR]', replace the value with an empty string
                    setattr(slots_data, attr, value_str.replace(value_str, '-'))
    else:    
        # Use SQLAlchemy to query the database
        slots_data = TimeTable.query.filter_by(batch=selected_batch, day=selected_day).first()
        if slots_data:
            print("Here i Am")
            # Iterate through each attribute of the record
            for attr_name in slots_data.__table__.columns.keys():
                # Get the value of the attribute
                value = getattr(slots_data, attr_name)
                # Convert the value to a string
                value_str = str(value)
                if '[PR]' not in value_str:
                    # If it doesn't contain '[PR]', replace the value with '-'
                    setattr(slots_data, attr_name, '-')
    # Convert the result to a dictionary for sending over Socket.IO
    slots_data_dict = {
        'slot1': slots_data.slot1,
        'slot2': slots_data.slot2,
        'slot3': slots_data.slot3,
        'slot4': slots_data.slot4,
        'slot5': slots_data.slot5
    }
    # Emit the response back to the client
    slots_data_list = list(slots_data_dict.values())
    for item in slots_data_list:
        print(item)
    socketio.emit('lectures_loaded', slots_data_list)

@app.route("/showAttendance", methods = ['POST'])
@login_required
def showAttendance():
    # try:   
    #     selected_day_str = request.form['selectedDay']
    #     selected_day = datetime.strptime(selected_day_str, "%a %b %d %Y %H:%M:%S GMT%z (%Z)")  
    #     dte = selected_day.strftime("%A, %d %B %Y")
    #     selected_batch = request.form['selectedBatch']
    #     if(selected_batch == "Lecture"):
    #         selected_batch='L'
    #     selected_slot = request.form['selectedSlot']
    #     print(selected_day.date(),selected_batch,selected_slot)
    #     attendanceRecord = AttendanceRecord.query.filter_by(date=selected_day.date(), batch=selected_batch, slot=selected_slot).order_by(AttendanceRecord.roll_no).all()
    #     attendance_data = []
    #     for record in attendanceRecord:
    #         attendance_data.append({
    #             'roll_no': record.roll_no,
    #             'name': record.name,
    #             'email': record.email,
    #             'present': record.present
    #             # Add more fields as needed
    #         })
    #     count = len(attendance_data)
    #     print(attendance_data)
    #     if(selected_batch == "L"):
    #         selected_batch="Lecture"
    #     elif(selected_batch=="1"):
    #         selected_batch="IF1"
    #     elif(selected_batch=="2"):
    #         selected_batch="IF2"
    #     elif(selected_batch=="3"):
    #         selected_batch="IF3"
    #     # result = AttendanceRecord.query.with_entities(AttendanceRecord.date, AttendanceRecord.subject, AttendanceRecord.batch).first()
    # except Exception as e:
    #     return jsonify({'error': 'An error occurred while fetching attendance data'})
    #     return []
    # print(attendance_data,count,dte, selected_batch, selected_slot)
    # return jsonify({'attendance': attendance_data,'count': count, 'selected_day':dte,'selected_batch':selected_batch,'selected_slot':selected_slot})
    return render_template('generate_otp.html')
@app.route("/fetchAttendance")
@login_required
def fetchAttendance():
    return render_template('fetchAttendance.html')

@app.route("/fetch_marked_attendance",methods = ['POST'])
@login_required
def handle_fetch_marked_attendance():
    try:   
        selected_day_str = request.form['selectedDay']
        selected_day = datetime.strptime(selected_day_str, "%a %b %d %Y %H:%M:%S GMT%z (%Z)")  
        print(selected_day.date())
        attendance_records = markedAttendance.query.filter_by(date=selected_day.date()).with_entities(markedAttendance.batch, markedAttendance.slot).all()
        unique_records = set((record.batch, record.slot) for record in attendance_records)
        print(unique_records)
        attendance_data = []
        for record in unique_records:
            attendance_data.append({
                'batch': record[0],
                'slot': record[1],
            })
            print(attendance_data)
        # result = AttendanceRecord.query.with_entities(AttendanceRecord.date, AttendanceRecord.subject, AttendanceRecord.batch).first()
    except Exception as e:
        return jsonify({'error': 'An error occurred while fetching attendance data'})
        return []
    return jsonify({'slots_batches': attendance_data})

@app.route('/upload_student_data', methods=['POST'])
def upload_student_data():
    if 'studentData' in request.files:
        student_data_file = request.files['studentData']
        df = pd.read_excel(student_data_file.stream)

        # Create a BytesIO buffer to store the Excel data
        output = BytesIO()

        # Save the DataFrame to the buffer using openpyxl as the engine
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Sheet1', index=False)

        # Load the workbook from the buffer
        output.seek(0)
        workbook = load_workbook(output)
        sheet = workbook.active

        # Autofit columns
        for col in sheet.columns:
            max_length = 0
            column = col[0].column_letter  # Get the column name
            for cell in col:
                try:  # Necessary to avoid error on empty cells
                    if len(str(cell.value)) > max_length:
                        max_length = len(cell.value)
                except:
                    pass
            adjusted_width = (max_length + 2) * 1.2  # Add some padding
            sheet.column_dimensions[column].width = adjusted_width

        # Save the modified workbook back to the buffer
        output = BytesIO()
        workbook.save(output)
        output.seek(0)

        # Send the Excel file as a response
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='students_autofitted.xlsx'
        )

    return redirect(url_for('some_route'))  # Handle the case where no file is uploaded

@app.route('/autocomplete')
def autocomplete():
    search_term = request.args.get('q')
    results = Student.query.filter(
        db.or_(
            Student.roll_no.like(f'%{search_term}%'),
            Student.name.like(f'%{search_term}%'),
            Student.email.like(f'%{search_term}%')
        )
    ).all()

    data = [{
        'roll_no': student.roll_no,
        'name': student.name,
        'email': student.email
    } for student in results]

    return jsonify(data)



# Dummy route to indicate successful attendance marking
@app.route('/attendance_success')
def attendance_success():
    return render_template('success.html')  # No OTP session variable needed


@app.route('/initVerifyLocation')
def initVerifyLocation():
    return render_template('verifyLocation.html')

'''
@app.route('/verifyLocation', methods=['POST'])
def verify_location():
    try:
        # Get latitude and longitude from the request
        data = request.json
        user_lat = data.get('latitude')
        user_lon = data.get('longitude')
        
        if not user_lat or not user_lon:
            return jsonify({"error": "Latitude and Longitude are required!"}), 400

        user_coordinates = (float(user_lat), float(user_lon))

        # Calculate the distance in meters
        distance = geodesic(AISSMS_COORDINATES, user_coordinates).meters

        # Check if within 50 meters
        if distance <= 50:
            session['location_flag'] = True
            return jsonify({"status": "success", "message": "Within the range, Location verified!"})
        else:
            session['location_flag'] = False
            return jsonify({"status": "failed", "message": "Not within range."})

    except Exception as e:
        print(e)
        return jsonify({"error": str(e)}), 500

@app.route('/fetch_lectures', methods=['POST'])
def fetch_lectures():
    # Get the selected day and batch from the AJAX request
    selected_day = request.form.get('selectedDay')
    selected_batch = request.form.get('selectedBatch')
    
    # Determine the current batch value
    if selected_batch == "Lecture":
        cur = '1'
    else:
        cur = selected_batch  # Assuming selected_batch can be '1', '2', or '3'

    timetable_entries = TimeTable.query.filter_by(day=selected_day, batch=cur).all()
    if not timetable_entries:
        return jsonify({"message": "No timetable found for the selected day and batch.", "slotsData": []}), 404

    # Prepare slots data for all matching entries
    slots_data = []
    for entry in timetable_entries:
        slots = []
        for i in range(1, 9):  # Assuming there are 8 slots (slot1 to slot8)
            slot_value = getattr(entry, f'slot{i}')
            if selected_batch == "Lecture":
                # Omit slots containing [ PR ]
                if "[PR]" not in slot_value:
                    slots.append(slot_value)
            else:
                # Append only slots containing [ PR ]
                if "[PR]" in slot_value:
                    slots.append(slot_value)

        # Append the filtered slots to the slots_data
        slots_data.append(slots)

    # Return the data in JSON format
    return jsonify({"slotsData": slots_data}), 200

'''


location_verified_students = {}  # ✅ Dictionary to store location verification status

@app.route('/verifyLocation', methods=['POST'])
@login_required
def verify_location():
    try:
        data = request.json
        user_lat = data.get('latitude')
        user_lon = data.get('longitude')

        if not user_lat or not user_lon:
            return jsonify({"error": "Latitude and Longitude are required!"}), 400

        user_coordinates = (float(user_lat), float(user_lon))
        distance = geodesic(AISSMS_COORDINATES, user_coordinates).meters

        # Check if within 500 meters
        if distance <= 500:
            student_roll = current_user.username
            student = Student.query.filter_by(roll_no=student_roll).first()

            if not student:
                return jsonify({"error": "Student not found!"}), 404

            # Get the latest attendance session
            latest_attendance_post = AttendancePost.query.order_by(AttendancePost.date_time.desc()).first()
            subject = latest_attendance_post.subject if latest_attendance_post else "Unknown"

            # Mark attendance automatically
            attendance = AttendanceRecord(
                roll_no=student.roll_no,
                name=student.name,
                email=student.email if student.email else "not_provided@example.com",
                date=datetime.now(timezone.utc),
                subject=subject,
                batch=student.batch,
                present='y'
            )
            db.session.add(attendance)
            db.session.commit()

            print(f"[DEBUG] Attendance stored for {student.roll_no} ({student.name})")

            return jsonify({"status": "success", "message": "Location verified, attendance marked!"})

        else:
            return jsonify({"status": "failed", "message": "Not within range."})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/mark_attendance', methods=['POST'])
@login_required
def mark_attendance():
    record_id = request.form.get('record_id')
    date_time = request.form.get('date_time')
    subject = request.form.get('subject')

    session['location_flag'] = False  # Reset for fresh verification

    # Convert the date_time string to a datetime object
    date_time_obj = datetime.fromisoformat(date_time)

    # Format the date and time
    formatted_date = date_time_obj.strftime('%B %d, %Y')  # e.g., February 01, 2025
    formatted_time = date_time_obj.strftime('%I:%M %p')   # e.g., 01:13 AM

    return render_template(
        'newMarkAttendance.html',
        record_id=record_id,
        formatted_date=formatted_date,
        formatted_time=formatted_time,
        subject=subject
    )


@app.route('/submit_user_attendance', methods=['POST'])
@login_required
def submit_user_attendance():
    roll_no = current_user.username

    # ✅ Check if location is verified
    location_verified = session.get('location_flag', False)

    if location_verified:
        student = Student.query.filter_by(roll_no=roll_no).first()
        if not student:
            return jsonify({'status': 'failed', 'message': 'Student record not found.'})

        print("✅ Location verified successfully ...storing in the DB")

        # ✅ Get student details
        u_name = student.name
        email = student.email

        # ✅ Get attendance data from frontend
        data = request.get_json()
        formatted_time = data.get('formatted_time')
        date_time_str = data.get('formatted_date', '').strip()

        try:
            formatted_date = datetime.strptime(date_time_str, '%B %d, %Y')
        except ValueError as e:
            return jsonify({'status': 'failed', 'message': f'Error: {str(e)}'})

        subject = data.get('subject')

        # ✅ Extract batch and subject details
        subject_parts = subject.split(' - ')
        if len(subject_parts) < 2:
            return jsonify({'status': 'failed', 'message': 'Invalid subject format.'})

        subject_name = subject_parts[0]
        attendance_type = subject_parts[1]
        batch = None

        if attendance_type == 'PR' and len(subject_parts) == 3:
            batch = subject_parts[2]

        print(f"✅ Storing Attendance: {formatted_date}, {batch}, {formatted_time}, {subject_name}, {roll_no}")

        # ✅ Store attendance in DB
        new_attendance = AttendanceRecord(
            date=formatted_date,
            batch=batch if batch else 'Lecture',
            slot=formatted_time,
            subject=subject_name,
            roll_no=roll_no,
            name=u_name,
            email=email,
            present='y'  # Mark as present
        )

        db.session.add(new_attendance)
        db.session.commit()

        flash('Attendance marked successfully!', 'success')
        return jsonify({'status': 'success', 'message': 'Attendance marked successfully.'})

    else:
        return jsonify({'status': 'failed', 'message': 'Location not verified. Please verify your location.'})


# @app.route('/submitAttendance', methods=['POST'])
# def submitAttendance():
#     record1 = Student.query.filter_by(roll_no=current_user.username).first()
#     u_name = record1.name
#     email = record1.email
#     rollno = current_user.username
#     batch = request.form.get('selectedBatch')
#     date = request.form.get('selectedDay')
#     slot = request.form.get('selectedSlot')

#     # Insert into AttendanceRecord
#     new_attendance = AttendanceRecord(
#         date=datetime.fromisoformat(date),
#         batch=batch,
#         slot=slot,
#         roll_no=rollno,
#         name=u_name,
#         email=email,
#         present='y'  # Mark as present
#     )
#     db.session.add(new_attendance)
#     db.session.commit()

#     session.pop('location_flag', None)  # Only clear location flag if needed
#     flash('Attendance Marked Successfully!')
#     return jsonify({'status': 'success', 'message': 'Attendance marked successfully'})

@app.route("/admin_page", methods=['GET', 'POST'])
@login_required
def admin_page():
    # ✅ Allow both "admin" and "HOD" roles
    if current_user.role not in ['admin', 'HOD']:
        return render_template('access_denied.html', message="You cannot access this page.")

    # 🔹 Fetch the teacher's data from TeacherMap
    from sqlalchemy import func

    teacher = TeacherMap.query.filter(
        func.replace(func.lower(TeacherMap.teacherName), ".", "") ==
        func.replace(func.lower(current_user.username), ".", "")
    ).first()

    if teacher:
        teacher_name = full_name_mapping.get(teacher.teacherName, "Unknown")
        subject = teacher.subject  # ✅ Fetch single subject
    else:
        teacher_name = "Unknown"
        subject = "Unknown"

    return render_template(
        'admin_page.html',
        u_name=current_user.username,
        email=current_user.email,
        profile_pic=current_user.profile_pic,
        role=current_user.role,
        teacher_name=teacher_name,
        subject=subject,
        teacher=teacher  # ✅ Pass the 'teacher' object to the template
    )


@app.route("/post_attendance", methods=['POST'])
@login_required
def post_attendance():
    try:
        subject = request.form.get('subject', '').strip()
        start_time_str = request.form.get('start_time', '').strip()
        end_time_str = request.form.get('end_time', '').strip()
        batch = request.form.get('batch', '').strip()

        if not subject or not start_time_str or not end_time_str or not batch:
            flash("Error: Missing required fields.", 'danger')
            return redirect(url_for('admin_page'))

        start_time = datetime.fromisoformat(start_time_str)
        end_time = datetime.fromisoformat(end_time_str)

        # 🔥 Check if time slot overlaps 🔥
        overlapping_slot = TimeSlot.query.filter(
            and_(
                TimeSlot.batch == batch,  
                or_(
                    and_(TimeSlot.date_time < end_time, TimeSlot.expires_at > start_time),  
                    and_(TimeSlot.date_time == start_time, TimeSlot.expires_at == end_time)  
                )
            )
        ).first()

        if overlapping_slot:
            flash(f"⛔ Time slot from {start_time.strftime('%I:%M %p')} to {end_time.strftime('%I:%M %p')} is already booked for {overlapping_slot.subject}.", 'danger')
            return redirect(url_for('admin_page'))

        # ✅ Save new time slot
        new_time_slot = TimeSlot(
            subject=subject,
            date_time=start_time,
            batch=batch,
            expires_at=end_time  
        )
        db.session.add(new_time_slot)

        # ✅ Insert into AttendancePost table (Using `posted_at` correctly)
        # ✅ Insert into AttendancePost table (Using `posted_at` correctly)
        attendance_post = AttendancePost(
            subject=subject,
            date_time=start_time,  # 🔥 This was missing before
            posted_at=start_time,  # ✅ Changed 'date_time' → 'posted_at'
            batch=batch,
            expires_at=end_time  
        )
        db.session.add(attendance_post)

        db.session.commit()

        flash('✅ Attendance posted successfully!', 'success')
        return redirect(url_for('admin_page'))

    except Exception as e:
        print(f"Error in post_attendance: {e}")
        flash('⚠️ An error occurred while posting attendance. Please try again.', 'danger')
        return redirect(url_for('admin_page'))


@app.route("/view_attendance")
@login_required
def view_attendance():
    student = Student.query.filter(Student.roll_no == current_user.username).first()
    attendance_records = []

    if student and student.batch:
        attendance_records = AttendancePost.query.filter(
            (AttendancePost.batch == student.batch) | 
            (AttendancePost.batch == 'Lecture')
        ).all()

    print("Fetched Records:", attendance_records)  # Debugging line

    return render_template('view_attendance.html', records=attendance_records)



from sqlalchemy import text, cast,String
@app.route("/show_records")
def show_records():
    total_students = db.session.query(func.count(Student.id)).scalar()  # ✅ Get total students count

    records = (
        db.session.query(
            AttendanceRecord.subject,
            AttendanceRecord.batch,
            (cast(AttendanceRecord.date, String) + " " + AttendanceRecord.slot).label("date_time"),
            func.count(func.nullif(AttendanceRecord.present == "n", True)).label("present_count"),
            (total_students - func.count(func.nullif(AttendanceRecord.present == "n", True))).label("absent_count"),  # ✅ Fixed absent count
        )
        .group_by(AttendanceRecord.subject, AttendanceRecord.batch, AttendanceRecord.date, AttendanceRecord.slot)
        .all()
    )

    return render_template("show_records.html", records=records)


@app.route('/about_us')
def about_us():
    return render_template('about_us.html')

# The  all code for the announcements is from here 

class Announcement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)
    posted_at = db.Column(db.DateTime, default=datetime.utcnow)
    file_path = db.Column(db.String(512), nullable=True)  # ✅ Store file path (relative)

    def __repr__(self):
        return f"<Announcement {self.title}>"

    
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'docx', 'txt'}

# ✅ Ensure the upload directory exists
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def allowed_file(filename):
    """Check if the uploaded file has an allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/post_announcement', methods=['GET', 'POST'])
@login_required
def post_announcement():
    if current_user.role not in ['admin', 'HOD']:  
        return render_template('access_denied.html', message="You cannot access this page.")

    if request.method == 'POST':
        title = request.form.get('title')
        message = request.form.get('message')
        file = request.files.get('file')

        if not title or not message:
            flash("Title and Message are required!", "danger")
            return redirect(url_for('post_announcement'))

        file_path = None  
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)  # ✅ Save the file in the 'uploads' folder

        # ✅ Save the announcement to the database with posted_at timestamp
        new_announcement = Announcement(
            title=title, 
            message=message, 
            file_path=file_path, 
            posted_at=datetime.utcnow()  # ✅ Ensure timestamp is recorded
        )
        db.session.add(new_announcement)
        db.session.commit()

        flash("Announcement posted successfully!", "success")
        return redirect(url_for('admin_page'))

    return render_template("post_announcement.html")

@app.route('/view_announcements')
@login_required
def view_announcements():
    # Fetch all announcements from the database, ordered by the latest first
    announcements = Announcement.query.order_by(Announcement.posted_at.desc()).all()
    return render_template('view_announcements.html', announcements=announcements)


from datetime import datetime, timezone

from flask import render_template

@app.route('/TimeTable')
def TimeTable():
    return render_template('TimeTable.html')

@app.route('/show_modify_attendance')
@login_required
def show_modify_attendance():
    if current_user.role not in ["admin", "HOD"]:  
        flash("Unauthorized access!", "danger")
        return redirect(url_for('home'))

    print(f"[DEBUG] Current Admin Username: {current_user.username}")

    # ✅ Fetch the subject assigned to the current admin
    teacher_mapping = TeacherMap.query.filter_by(teacherName=current_user.username).first()
    if not teacher_mapping:
        flash("No subject assigned to this admin!", "danger")
        return redirect(url_for('admin_page'))  

    admin_subject = teacher_mapping.subject  
    print(f"[DEBUG] Admin Subject: {admin_subject}")

    # ✅ Fetch all students
    all_students = Student.query.all()

    # ✅ Fetch attendance records ONLY for today's date and the teacher's subject
    today_date = datetime.now(timezone.utc).date()
    attendance_records = AttendanceRecord.query.filter(
        AttendanceRecord.subject.like(f"%{admin_subject}%"),
        db.func.date(AttendanceRecord.date) == today_date
    ).all()

    print(f"[DEBUG] Attendance Records Found: {len(attendance_records)}")

    # ✅ Create a dictionary for quick lookup
    attendance_dict = {record.roll_no: record for record in attendance_records}

    student_attendance_list = []
    for student in all_students:
        record = attendance_dict.get(student.roll_no)
        if record:
            student_attendance_list.append({
                "id": record.id,
                "roll_no": student.roll_no,
                "name": student.name,
                "batch": student.batch,
                "subject": record.subject,
                "date": record.date.strftime("%Y-%m-%d"),
                "present": record.present  
            })
            print(f"[INFO] Attendance found for {student.roll_no} - {student.name}")
        else:
            student_attendance_list.append({
                "id": None,
                "roll_no": student.roll_no,
                "name": student.name,
                "batch": student.batch,
                "subject": "Not Marked",
                "date": "N/A",
                "present": "n"  
            })
            print(f"[INFO] No attendance record for {student.roll_no} - {student.name}, defaulting to 'Absent'")

    print("\n[INFO] Fetching all students with attendance status completed.\n")

    # ✅ Now return the template (Make sure the template name matches your actual file)
    return render_template('show_modifyattendance.html', student_attendance_list=student_attendance_list)




@app.route('/toggle_attendance/<int:record_id>', methods=['POST'])
@login_required
def toggle_attendance(record_id):
    if current_user.role not in ['admin', 'HOD']:  # Ensure HOD is allowed
        
        return jsonify({"status": "error", "message": "Unauthorized"}), 403

    # ✅ Get the subject assigned to the logged-in admin
    teacher_mapping = TeacherMap.query.filter_by(teacherName=current_user.username).first()
    if not teacher_mapping:
        return jsonify({"status": "error", "message": "No subject assigned to this teacher"}), 403

    admin_subject = teacher_mapping.subject
    today_date = datetime.now(timezone.utc).date()

    print(f"[DEBUG] Admin Subject: {admin_subject}, Date: {today_date}")

    # ✅ Try to find an attendance record by `id`
    attendance = AttendanceRecord.query.filter(
        AttendanceRecord.id == record_id,
        AttendanceRecord.subject.like(f"%{admin_subject}%")
    ).first()

    # ✅ If no record found, assume `record_id` is actually a `roll_no`
    if not attendance:
        print(f"[INFO] No attendance record found for ID {record_id}. Trying to find student by roll_no...")

        student = Student.query.filter_by(roll_no=record_id).first()
        if not student:
            print(f"[ERROR] Student not found with roll_no {record_id}")
            return jsonify({"status": "error", "message": "Student not found"}), 404

        # ✅ Create a new attendance record for this student
        new_attendance = AttendanceRecord(
            roll_no=student.roll_no,
            name=student.name,
            email=student.email if student.email else "not_provided@example.com",
            date=today_date,  
            subject=admin_subject,
            batch=student.batch,
            present='y'
        )

        db.session.add(new_attendance)
        db.session.commit()

        print(f"[INFO] New attendance record created for {student.roll_no}")
        return jsonify({"status": "success", "message": "Attendance Marked (Admin Override)", "new_status": 'y'})

    else:
        # ✅ Toggle attendance if record exists
        attendance.present = 'n' if attendance.present == 'y' else 'y'
        db.session.commit()
        print(f"[INFO] Attendance updated for {attendance.roll_no} - {attendance.present}")
        return jsonify({"status": "success", "message": "Attendance updated", "new_status": attendance.present})



from collections import Counter
from datetime import datetime, timedelta

@app.route('/attendance_chart')
@login_required
def attendance_chart():
    # ✅ Fetch the subject assigned to the current admin
    teacher_mapping = TeacherMap.query.filter_by(teacherName=current_user.username).first()
    if not teacher_mapping:
        flash("No subject assigned to this admin!", "danger")
        return redirect(url_for('admin_page'))  

    admin_subject = teacher_mapping.subject  
    print(f"[DEBUG] Admin Subject for Chart: {admin_subject}")

    # ✅ Find the first and last attendance dates for this subject
    first_record = AttendanceRecord.query.filter(
        AttendanceRecord.subject.like(f"%{admin_subject}%")
    ).order_by(AttendanceRecord.date.asc()).first()

    last_record = AttendanceRecord.query.filter(
        AttendanceRecord.subject.like(f"%{admin_subject}%")
    ).order_by(AttendanceRecord.date.desc()).first()

    if not first_record or not last_record:
        flash("No attendance records found for your subject!", "warning")
        return redirect(url_for('admin_page'))

    first_date = first_record.date.strftime('%Y-%m-%d')
    last_date = last_record.date.strftime('%Y-%m-%d')

    # ✅ Generate all dates from the first attendance record to the latest
    date_range = pd.date_range(start=first_date, end=last_date).strftime('%Y-%m-%d').tolist()

    # ✅ Fetch attendance records dynamically for the teacher's subject
    attendance_records = AttendanceRecord.query.filter(
        AttendanceRecord.subject.like(f"%{admin_subject}%"),
        AttendanceRecord.date >= first_record.date
    ).all()

    # ✅ Count attendance per day
    attendance_counter = Counter(record.date.strftime('%Y-%m-%d') for record in attendance_records)

    # ✅ Prepare labels (dates) and data (attendance count)
    labels = date_range  # Dynamic date range from first to last record
    data = [attendance_counter.get(date, 0) for date in date_range]  # Get count or 0 if no attendance recorded

    return render_template('chart.html', labels=labels, data=data)


def check_fingerprint():
    if current_user.role == "user":  # ✅ Only for students
        stored_fingerprint = current_user.fingerprint  # Fetch from DB
        current_fingerprint = Fingerprint.get()  # Get browser fingerprint
        
        print(f"\n[DEBUG] Stored Fingerprint: {stored_fingerprint}")
        print(f"[DEBUG] Current Fingerprint: {current_fingerprint}\n")

        if stored_fingerprint != current_fingerprint:
            print("[ALERT] Unauthorized device detected! Login blocked.")
            flash("Unauthorized device detected! Please log in from your original device.", "danger")
            logout_user()
            return False
    return True



from flask import Flask, render_template, request, send_file
from flask_sqlalchemy import SQLAlchemy
from io import BytesIO
from openpyxl import Workbook
from openpyxl.drawing.image import Image
from datetime import datetime
from PIL import Image as PILImage

from datetime import datetime
from openpyxl.drawing.image import Image
from io import BytesIO
from PIL import Image as PILImage
import os

@app.route("/generate_report", methods=['GET'])
@login_required
def select_batch():
    batches = AttendanceRecord.query.with_entities(AttendanceRecord.batch).distinct().all()
    return render_template('select_batch.html', batches=batches)

@app.route("/generate_report/<batch>", methods=['GET', 'POST'])
@login_required
def select_date(batch):
    if request.method == 'POST':
        selected_date = request.form.get('date')
        return redirect(url_for('generate_report', batch=batch, date=selected_date))
    return render_template('select_date.html', batch=batch)

from openpyxl.styles import Font
from openpyxl.utils import get_column_letter


@app.route("/generate_report/<batch>/<date>", methods=['GET'])
@login_required
def generate_report(batch, date):
    teacher_entry = TeacherMap.query.filter_by(teacherName=current_user.username).first()
    subject = teacher_entry.subject if teacher_entry else "Unknown Subject"

    # Filter logic for 'lecture' or specific batch
    filter_criteria = {'subject': subject, 'date': date}
    if batch != 'lecture':
        filter_criteria['batch'] = batch

    attendance_data = AttendanceRecord.query.filter_by(**filter_criteria).order_by(AttendanceRecord.roll_no).all()

    if not attendance_data:
        flash("No attendance records found for the selected date.")
        return redirect(url_for('select_date', batch=batch))

    wb = Workbook()
    ws = wb.active
    ws.title = f"Batch {batch}"

    img_path = r"static/img/AISSMS-POLY-NEW.png"
    if os.path.exists(img_path):
        img = Image(img_path)
        ws.add_image(img, 'A1')

    # **Move Date, Subject, and Batch Labels to Row 9, 10, 11**
    ws['A9'] = f"Date: {date}"
    ws['A9'].font = Font(bold=True)

    ws['A10'] = f"Subject: {subject}"
    ws['A10'].font = Font(bold=True)

    ws['A11'] = f"Batch: {batch}"
    ws['A11'].font = Font(bold=True)

    # **Headers in Row 13**
    headers = ['Roll No', 'Student Name', 'Attendance Status']
    col_letters = ['A', 'B', 'C']

    for col, header in zip(col_letters, headers):
        ws[f"{col}13"] = header
        ws[f"{col}13"].font = Font(bold=True)  # Apply bold font to header

    # **Start Attendance Data from Row 14**
    row = 14
    for record in attendance_data:
        ws[f'A{row}'] = record.roll_no
        ws[f'B{row}'] = record.name
        ws[f'C{row}'] = 'Present' if record.present == 'y' else 'Absent'
        row += 1

    # **Autofit Column Widths**
    for col in range(1, ws.max_column + 1):
        max_length = 0
        col_letter = get_column_letter(col)
        for row in range(1, ws.max_row + 1):
            cell_value = ws[f"{col_letter}{row}"].value
            if cell_value:
                max_length = max(max_length, len(str(cell_value)))
        ws.column_dimensions[col_letter].width = max_length + 2  # Adding padding

    # Save the workbook to a BytesIO stream
    file_stream = BytesIO()
    wb.save(file_stream)
    file_stream.seek(0)

    return send_file(
        file_stream,
        as_attachment=True,
        download_name=f"Attendance_Report_Of{subject}{batch}{date}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )






if __name__ == "__main__":
    app.run(debug=True)


