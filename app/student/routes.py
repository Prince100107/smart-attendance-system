from datetime import datetime
from functools import wraps
from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.student import student_bp
from extensions import db, socketio
from app.models import Student, Attendance, AttendanceSession, Subject
from app.services.qr_service import QRService

def student_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role != 'student':
            flash('Access denied. Student privileges required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@student_bp.route('/dashboard')
@student_required
def dashboard():
    student = Student.query.filter_by(user_id=current_user.id).first_or_404()
    attendances = Attendance.query.filter_by(student_id=student.id).order_by(Attendance.timestamp.desc()).all()
    total_marked = len(attendances)
    
    return render_template(
        'student/dashboard.html',
        student=student,
        attendances=attendances[:10],
        total_marked=total_marked
    )

@student_bp.route('/scan-qr')
@student_required
def scan_qr():
    student = Student.query.filter_by(user_id=current_user.id).first_or_404()
    return render_template('student/scan_qr.html', student=student)

@student_bp.route('/submit-qr', methods=['POST'])
@student_required
def submit_qr():
    student = Student.query.filter_by(user_id=current_user.id).first_or_404()
    data = request.get_json() or {}
    
    payload = data.get('qr_payload', '').strip()
    device_traits = data.get('device_data', {})
    client_ip = request.remote_addr
    
    success, message = QRService.mark_attendance(student, payload, device_traits, client_ip)
    
    if success:
        # Broadcast real-time Socket.IO event to Faculty Live Dashboard
        try:
            if ':' in payload:
                session_code, _ = payload.split(':', 1)
                socketio.emit('new_attendance', {
                    'student_name': student.name,
                    'roll_number': student.roll_number,
                    'timestamp': datetime.utcnow().strftime("%H:%M:%S"),
                    'status': 'PRESENT',
                    'session_code': session_code
                })
        except Exception:
            pass
            
        return jsonify({'status': 'success', 'message': message})
    else:
        return jsonify({'status': 'error', 'message': message}), 400

@student_bp.route('/history')
@student_required
def history():
    student = Student.query.filter_by(user_id=current_user.id).first_or_404()
    attendances = Attendance.query.filter_by(student_id=student.id).order_by(Attendance.timestamp.desc()).all()
    return render_template('student/history.html', student=student, attendances=attendances)
