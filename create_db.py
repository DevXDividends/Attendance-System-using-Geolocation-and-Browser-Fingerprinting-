from app import app, db, Authenticate, TeacherMap, Student, bcrypt, AttendanceRecord, TimeTable, markedAttendance
import pandas as pd
import random
from app import Announcement
from datetime import datetime, timezone



# Create an application context
with app.app_context():
    try:
        # Create the database and the db table
        db.create_all()

        # Use session.no_autoflush context manager to disable autoflush temporarily
        
        # Use session.no_autoflush context manager to disable autoflush temporarily
        with db.session.no_autoflush:
            
            # Insert user data (No Changes Here)
            df = pd.read_excel('student_data.xlsx')
            for index, row in df.iterrows():
                authenticate = Authenticate(
                    username=row['roll_no'],
                    password=row['roll_no'],
                    role = row['role']
                )
                db.session.add(authenticate)
            
            # ✅ Admins with Email & Profile Pic Added
            authenticate1 = Authenticate(
                    username='sssonawane',
                    password='sunil123',  # ✅ Hash Password
                    role='admin',
                    email='sunilsonawane@gmail.com',
                    profile_pic='static/images/admin1.jpg'
                )
            authenticate2 = Authenticate(
                    username='vrpalandurkar',
                    password='varsha123',
                    role='admin',
                    email='vrpalandurkar@aissms.org.in',
                    profile_pic='static/images/admin2.jpg'
                )
            authenticate3 = Authenticate(
                    username='askhandagale',
                    password='anjali123',
                    role='admin',
                    email='khandagale.anjali17@gmail.com',
                    profile_pic='static/images/admin3.jpg'
                )
            authenticate4 = Authenticate(
                    username='vvshetkar',
                    password='vishal123',
                    role='admin',
                    email='vv.shetkar@gmail.com',
                    profile_pic='static/images/admin4.jpg'
                )
            authenticate5 = Authenticate(
                    username='rbgurav',
                    password='rohini123',
                    role='admin',
                    email='rbgurav@aissmspoly.org.in',
                    profile_pic='static/images/admin5.jpg'
                )
            authenticate6 = Authenticate(
                  username='abdodake',
                    password='ashwini123',
                    role='admin',
                    email='rbgurav@aissmspoly.org.in',
                    profile_pic='static/images/admin5.jpg'
            )
            authenticate7 = Authenticate(
                  username='sashete',
                    password='santoshi123',
                    role='admin',
                    email='sashete@aissmspoly.org.in',
                    profile_pic='static/images/admin6.jpg'
            )
            db.session.add(authenticate1)
            db.session.add(authenticate2)
            db.session.add(authenticate3)
            db.session.add(authenticate4)
            db.session.add(authenticate5)
            # commit the changes without autoflush
            db.session.commit()

            # No Changes Here
            map1 = TeacherMap(
                teacherName = "sssonawane",
                subject = 'WMN'
            )
            map2 = TeacherMap(
                teacherName = "vrpalandurkar",
                subject = 'MAD'
            )
            map3 = TeacherMap(
                teacherName = "abdodake",
                subject = 'MGT'
            )
            map4 = TeacherMap(
                teacherName = "vvshetkar",
                subject = 'ETI'
            )
            map5 = TeacherMap(
                teacherName = "rbgurav",
                subject = 'NIS'
            )
            map6 = TeacherMap(
                teacherName = "askhandagale",
                subject = "CPP"
            )
            map7 = TeacherMap(
                teacherName = "sashete",
                subject = "AJP"
            )
          
            db.session.add(map1)
            db.session.add(map2)
            db.session.add(map3)
            db.session.add(map4)
            db.session.add(map5)
            db.session.add(map6)
            db.session.add(map7)

            db.session.commit()  # ✅ This ensures data is saved!


    # ✅ Fix: Move db.session.add(student) **inside** the loop so all students are inserted
        for index, row in df.iterrows():
            phone_no = str(row['phone_no']) if pd.notna(row['phone_no']) else str(random.randint(1000000000, 9999999999))

            student = Student(
                roll_no=row['roll_no'],
                name=row['name'],
                email=row.get('email', f"{row['roll_no']}@example.com"),  # ✅ Default email if missing
                batch=row['batch'],
                phone_no='+91' + phone_no  # ✅ Ensure no `NaN`
            )
            db.session.add(student)  # ✅ Now each student is correctly inserted

        db.session.commit()  # ✅ Commit after all records are added

        df = pd.read_excel('TimeTable.xlsx')

    # No Changes Here
        for index, row in df.iterrows():
                tb= TimeTable(
                    batch = row['batch'],
                    day = row['day'],
                    slot1 = row['slot1'],
                    slot2 = row['slot2'],
                    slot3 = row['slot3'],
                    slot4 = row['slot4'],
                    slot5 = row['slot5'],
                    slot6 = row['slot6'],
                    slot7 = row['slot7'],
                    slot8 = row['slot8'],
                )
                db.session.add(tb)

        db.session.commit()

        if not Announcement.query.first():
            announcement = Announcement(
                title="Welcome to the Attendance System!",
                message="This is a test announcement. Admins can post new messages here.",
                posted_at=datetime.now(timezone.utc)  # ✅ Fix for future compatibility
            )
            db.session.add(announcement)
            db.session.commit()
            print("✅ Sample announcement inserted successfully.")

    except Exception as e:
        print(f"Error during database creation: {e}")
