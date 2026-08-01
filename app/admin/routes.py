from functools import wraps
from flask import render_template, redirect, url_for, flash, request, send_file, jsonify
from flask_login import login_required, current_user
from app.admin import admin_bp
from extensions import db
from app.models import (
    User, Department, Faculty, Student, Class, Subject,
    SubjectAssignment, StudentDevice, Attendance, AttendanceSession, RecognitionLog
)
from app.services.auth_service import AuthService
from app.services.report_service import ReportService
from app.services.face_service import FaceService

def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role != 'admin':
            flash('Access denied. Admin privileges required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    total_students = Student.query.count()
    total_faculty = Faculty.query.count()
    total_departments = Department.query.count()
    total_classes = Class.query.count()
    total_subjects = Subject.query.count()
    total_attendances = Attendance.query.count()
    recent_attendances = Attendance.query.order_by(Attendance.timestamp.desc()).limit(10).all()
    locked_devices_count = StudentDevice.query.filter_by(is_locked=True).count()
    
    return render_template(
        'admin/dashboard.html',
        total_students=total_students,
        total_faculty=total_faculty,
        total_departments=total_departments,
        total_classes=total_classes,
        total_subjects=total_subjects,
        total_attendances=total_attendances,
        recent_attendances=recent_attendances,
        locked_devices_count=locked_devices_count
    )

# ==================== DEPARTMENTS ====================
@admin_bp.route('/departments', methods=['GET', 'POST'])
@admin_required
def departments():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        code = request.form.get('code', '').strip().upper()
        
        if Department.query.filter((Department.name == name) | (Department.code == code)).first():
            flash('Department with this name or code already exists.', 'warning')
        else:
            dept = Department(name=name, code=code)
            db.session.add(dept)
            db.session.commit()
            flash('Department added successfully!', 'success')
            return redirect(url_for('admin.departments'))
            
    all_depts = Department.query.order_by(Department.name).all()
    return render_template('admin/departments.html', departments=all_depts)

@admin_bp.route('/departments/delete/<int:dept_id>', methods=['POST'])
@admin_required
def delete_department(dept_id):
    dept = Department.query.get_or_404(dept_id)
    db.session.delete(dept)
    db.session.commit()
    flash('Department deleted successfully.', 'info')
    return redirect(url_for('admin.departments'))

# ==================== CLASSES ====================
@admin_bp.route('/classes', methods=['GET', 'POST'])
@admin_required
def classes():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        section = request.form.get('section', 'A').strip().upper()
        dept_id = request.form.get('department_id', type=int)
        
        cls = Class(name=name, section=section, department_id=dept_id)
        db.session.add(cls)
        db.session.commit()
        flash('Class created successfully!', 'success')
        return redirect(url_for('admin.classes'))
        
    all_classes = Class.query.all()
    departments = Department.query.all()
    return render_template('admin/classes.html', classes=all_classes, departments=departments)

@admin_bp.route('/classes/delete/<int:class_id>', methods=['POST'])
@admin_required
def delete_class(class_id):
    cls = Class.query.get_or_404(class_id)
    db.session.delete(cls)
    db.session.commit()
    flash('Class deleted successfully.', 'info')
    return redirect(url_for('admin.classes'))

# ==================== SUBJECTS ====================
@admin_bp.route('/subjects', methods=['GET', 'POST'])
@admin_required
def subjects():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        code = request.form.get('code', '').strip().upper()
        dept_id = request.form.get('department_id', type=int)
        
        if Subject.query.filter_by(code=code).first():
            flash('Subject code already exists.', 'warning')
        else:
            subj = Subject(name=name, code=code, department_id=dept_id)
            db.session.add(subj)
            db.session.commit()
            flash('Subject added successfully!', 'success')
            return redirect(url_for('admin.subjects'))
            
    all_subjects = Subject.query.all()
    departments = Department.query.all()
    return render_template('admin/subjects.html', subjects=all_subjects, departments=departments)

@admin_bp.route('/subjects/delete/<int:subject_id>', methods=['POST'])
@admin_required
def delete_subject(subject_id):
    subj = Subject.query.get_or_404(subject_id)
    db.session.delete(subj)
    db.session.commit()
    flash('Subject deleted.', 'info')
    return redirect(url_for('admin.subjects'))

# ==================== FACULTY ====================
@admin_bp.route('/faculty', methods=['GET', 'POST'])
@admin_required
def faculty():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        dept_id = request.form.get('department_id', type=int)
        
        if User.query.filter_by(username=username).first():
            flash('Username already taken.', 'warning')
        elif Faculty.query.filter_by(email=email).first():
            flash('Email already registered.', 'warning')
        else:
            user = User(username=username, role='faculty')
            user.set_password(password)
            db.session.add(user)
            db.session.flush()
            
            fac = Faculty(user_id=user.id, name=name, email=email, phone=phone, department_id=dept_id)
            db.session.add(fac)
            db.session.commit()
            flash('Faculty registered successfully!', 'success')
            return redirect(url_for('admin.faculty'))
            
    all_faculty = Faculty.query.all()
    departments = Department.query.all()
    return render_template('admin/faculty.html', faculty_list=all_faculty, departments=departments)

@admin_bp.route('/faculty/delete/<int:faculty_id>', methods=['POST'])
@admin_required
def delete_faculty(faculty_id):
    fac = Faculty.query.get_or_404(faculty_id)
    user = fac.user
    db.session.delete(fac)
    if user:
        db.session.delete(user)
    db.session.commit()
    flash('Faculty deleted successfully.', 'info')
    return redirect(url_for('admin.faculty'))

# ==================== STUDENTS ====================
@admin_bp.route('/students', methods=['GET', 'POST'])
@admin_required
def students():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        name = request.form.get('name', '').strip()
        roll_number = request.form.get('roll_number', '').strip().upper()
        email = request.form.get('email', '').strip()
        dept_id = request.form.get('department_id', type=int)
        class_id = request.form.get('class_id', type=int)
        
        if User.query.filter_by(username=username).first():
            flash('Username already taken.', 'warning')
        elif Student.query.filter_by(roll_number=roll_number).first():
            flash('Roll number already exists.', 'warning')
        else:
            user = User(username=username, role='student')
            user.set_password(password)
            db.session.add(user)
            db.session.flush()
            
            student = Student(
                user_id=user.id,
                name=name,
                roll_number=roll_number,
                email=email,
                department_id=dept_id,
                class_id=class_id,
                is_locked=False,
                is_active=True
            )
            db.session.add(student)
            db.session.commit()
            flash('Student registered successfully!', 'success')
            return redirect(url_for('admin.students'))
            
    all_students = Student.query.all()
    departments = Department.query.all()
    classes = Class.query.all()
    return render_template('admin/students.html', students=all_students, departments=departments, classes=classes)

@admin_bp.route('/students/delete/<int:student_id>', methods=['POST'])
@admin_required
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    user = student.user
    db.session.delete(student)
    if user:
        db.session.delete(user)
    db.session.commit()
    flash('Student account deleted.', 'info')
    return redirect(url_for('admin.students'))

@admin_bp.route('/students/toggle-status/<int:student_id>', methods=['POST'])
@admin_required
def toggle_student_status(student_id):
    student = Student.query.get_or_404(student_id)
    new_status = not student.is_active
    AuthService.toggle_student_status(student.id, new_status)
    flash(f"Student {'activated' if new_status else 'deactivated'} successfully.", 'success')
    return redirect(url_for('admin.students'))

# ==================== ASSIGNMENTS ====================
@admin_bp.route('/assignments', methods=['GET', 'POST'])
@admin_required
def assignments():
    if request.method == 'POST':
        faculty_id = request.form.get('faculty_id', type=int)
        subject_id = request.form.get('subject_id', type=int)
        class_id = request.form.get('class_id', type=int)
        
        existing = SubjectAssignment.query.filter_by(faculty_id=faculty_id, subject_id=subject_id, class_id=class_id).first()
        if existing:
            flash('This subject and class assignment already exists.', 'warning')
        else:
            assign = SubjectAssignment(faculty_id=faculty_id, subject_id=subject_id, class_id=class_id)
            db.session.add(assign)
            db.session.commit()
            flash('Subject assigned to faculty successfully!', 'success')
            return redirect(url_for('admin.assignments'))
            
    all_assignments = SubjectAssignment.query.all()
    faculties = Faculty.query.all()
    subjects = Subject.query.all()
    classes = Class.query.all()
    return render_template('admin/assignments.html', assignments=all_assignments, faculties=faculties, subjects=subjects, classes=classes)

@admin_bp.route('/assignments/delete/<int:assignment_id>', methods=['POST'])
@admin_required
def delete_assignment(assignment_id):
    assign = SubjectAssignment.query.get_or_404(assignment_id)
    db.session.delete(assign)
    db.session.commit()
    flash('Subject assignment removed.', 'info')
    return redirect(url_for('admin.assignments'))

# ==================== DEVICE MANAGEMENT ====================
@admin_bp.route('/devices')
@admin_required
def devices():
    student_devices = StudentDevice.query.all()
    return render_template('admin/devices.html', devices=student_devices)

@admin_bp.route('/devices/reset/<int:student_id>', methods=['POST'])
@admin_required
def reset_device(student_id):
    success, msg = AuthService.reset_device(student_id)
    flash(msg, 'success' if success else 'danger')
    return redirect(url_for('admin.devices'))

# ==================== REPORTS ====================
@admin_bp.route('/reports')
@admin_required
def reports():
    subject_id = request.args.get('subject_id', type=int)
    class_id = request.args.get('class_id', type=int)
    
    query = Attendance.query.join(AttendanceSession)
    if subject_id:
        query = query.filter(AttendanceSession.subject_id == subject_id)
    if class_id:
        query = query.filter(AttendanceSession.class_id == class_id)
        
    records = query.order_by(Attendance.timestamp.desc()).all()
    subjects = Subject.query.all()
    classes = Class.query.all()
    
    return render_template('admin/reports.html', records=records, subjects=subjects, classes=classes, selected_subject=subject_id, selected_class=class_id)

@admin_bp.route('/reports/export/<fmt>')
@admin_required
def export_report(fmt):
    subject_id = request.args.get('subject_id', type=int)
    class_id = request.args.get('class_id', type=int)
    
    query = Attendance.query.join(AttendanceSession)
    if subject_id:
        query = query.filter(AttendanceSession.subject_id == subject_id)
    if class_id:
        query = query.filter(AttendanceSession.class_id == class_id)
        
    records = query.order_by(Attendance.timestamp.desc()).all()
    
    if fmt == 'excel':
        buf = ReportService.generate_excel_report(records, "System Attendance Report")
        return send_file(buf, download_name="attendance_report.xlsx", as_attachment=True, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    elif fmt == 'pdf':
        buf = ReportService.generate_pdf_report(records, "System Attendance Report")
        return send_file(buf, download_name="attendance_report.pdf", as_attachment=True, mimetype="application/pdf")
    else:
        flash('Invalid export format.', 'danger')
        return redirect(url_for('admin.reports'))
