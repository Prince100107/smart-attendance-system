"""
Database Seeding Script for Smart Attendance System
Run this script to initialize the database and populate default admin, faculty, and student accounts.
"""
from app import create_app
from extensions import db
from app.models import User, Department, Faculty, Student, Class, Subject, SubjectAssignment

def seed_database():
    app = create_app()
    with app.app_context():
        print("Creating all database tables...")
        db.create_all()
        
        # 1. Check or Create Admin Account
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin_user = User(username='admin', role='admin', is_active=True)
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            print("[+] Created Default Admin: admin / admin123")
        else:
            print("[=] Admin user already exists.")
            
        # 2. Check or Create Sample Department
        dept = Department.query.filter_by(code='CSE').first()
        if not dept:
            dept = Department(name='Computer Science & Engineering', code='CSE')
            db.session.add(dept)
            db.session.flush()
            print("[+] Created Department: CSE")
        else:
            print("[=] Department CSE already exists.")
            
        # 3. Check or Create Sample Class
        sample_class = Class.query.filter_by(name='B.Tech CSE 3rd Year', section='A').first()
        if not sample_class:
            sample_class = Class(name='B.Tech CSE 3rd Year', section='A', department_id=dept.id)
            db.session.add(sample_class)
            db.session.flush()
            print("[+] Created Class: B.Tech CSE 3rd Year (Sec A)")
        else:
            print("[=] Class B.Tech CSE 3rd Year already exists.")
            
        # 4. Check or Create Sample Subject
        subj = Subject.query.filter_by(code='CS-301').first()
        if not subj:
            subj = Subject(name='Data Structures & Algorithms', code='CS-301', department_id=dept.id)
            db.session.add(subj)
            db.session.flush()
            print("[+] Created Subject: CS-301")
        else:
            print("[=] Subject CS-301 already exists.")
            
        # 5. Check or Create Sample Faculty Account
        fac_user = User.query.filter_by(username='prof_smith').first()
        if not fac_user:
            fac_user = User(username='prof_smith', role='faculty', is_active=True)
            fac_user.set_password('faculty123')
            db.session.add(fac_user)
            db.session.flush()
            
            faculty_profile = Faculty(
                user_id=fac_user.id,
                name='Dr. John Smith',
                email='smith@university.edu',
                phone='+1234567890',
                department_id=dept.id
            )
            db.session.add(faculty_profile)
            db.session.flush()
            print("[+] Created Faculty: prof_smith / faculty123")
        else:
            faculty_profile = fac_user.faculty_profile
            print("[=] Faculty prof_smith already exists.")

        # 6. Check or Create Subject Assignment
        assign = SubjectAssignment.query.filter_by(
            faculty_id=faculty_profile.id,
            subject_id=subj.id,
            class_id=sample_class.id
        ).first()
        if not assign:
            assign = SubjectAssignment(
                faculty_id=faculty_profile.id,
                subject_id=subj.id,
                class_id=sample_class.id
            )
            db.session.add(assign)
            print("[+] Created Subject Assignment: Dr. Smith -> CS-301 -> B.Tech CSE 3rd Year")

        # 7. Check or Create Sample Student Account
        student_user = User.query.filter_by(username='student1').first()
        if not student_user:
            student_user = User(username='student1', role='student', is_active=True)
            student_user.set_password('student123')
            db.session.add(student_user)
            db.session.flush()
            
            student_profile = Student(
                user_id=student_user.id,
                name='Alex Turner',
                roll_number='2026-CSE-001',
                email='alex@university.edu',
                department_id=dept.id,
                class_id=sample_class.id,
                is_locked=False,
                is_active=True
            )
            db.session.add(student_profile)
            print("[+] Created Sample Student: student1 / student123 (Roll: 2026-CSE-001)")
        else:
            print("[=] Student student1 already exists.")
            
        db.session.commit()
        print("\nDatabase seeded successfully!")

if __name__ == '__main__':
    seed_database()
