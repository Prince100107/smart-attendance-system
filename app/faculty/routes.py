from datetime import datetime
from functools import wraps
from flask import render_template, redirect, url_for, flash, request, jsonify, send_file
from flask_login import login_required, current_user
from app.faculty import faculty_bp
from extensions import db, socketio
from app.models import Faculty, SubjectAssignment, AttendanceSession, QRSession, Attendance, Subject, Class
from app.services.qr_service import QRService
from app.services.report_service import ReportService

def faculty_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role != 'faculty':
            flash('Access denied. Faculty privileges required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@faculty_bp.route('/dashboard')
@faculty_required
def dashboard():
    fac = Faculty.query.filter_by(user_id=current_user.id).first_or_404()
    assignments = SubjectAssignment.query.filter_by(faculty_id=fac.id).all()
    active_sessions = AttendanceSession.query.filter_by(faculty_id=fac.id, status='active').all()
    recent_sessions = AttendanceSession.query.filter_by(faculty_id=fac.id).order_by(AttendanceSession.start_time.desc()).limit(5).all()
    
    return render_template(
        'faculty/dashboard.html',
        faculty=fac,
        assignments=assignments,
        active_sessions=active_sessions,
        recent_sessions=recent_sessions
    )

@faculty_bp.route('/start-session', methods=['GET', 'POST'])
@faculty_required
def start_session():
    fac = Faculty.query.filter_by(user_id=current_user.id).first_or_404()
    
    if request.method == 'POST':
        assignment_id = request.form.get('assignment_id', type=int)
        assign = SubjectAssignment.query.get(assignment_id)
        
        if not assign or assign.faculty_id != fac.id:
            flash('Invalid class assignment selected.', 'danger')
            return redirect(url_for('faculty.start_session'))
            
        attn_sess, qr_sess = QRService.create_session(fac.id, assign.subject_id, assign.class_id)
        return redirect(url_for('faculty.live_session', session_id=attn_sess.id))
        
    assignments = SubjectAssignment.query.filter_by(faculty_id=fac.id).all()
    return render_template('faculty/start_session.html', assignments=assignments)

@faculty_bp.route('/session/<int:session_id>')
@faculty_required
def live_session(session_id):
    fac = Faculty.query.filter_by(user_id=current_user.id).first_or_404()
    attn_sess = AttendanceSession.query.get_or_404(session_id)
    
    if attn_sess.faculty_id != fac.id:
        flash('Unauthorized session access.', 'danger')
        return redirect(url_for('faculty.dashboard'))
        
    qr_img_b64, current_token, remaining_sec = QRService.get_current_qr_image(attn_sess.qr_session_id)
    attendances = Attendance.query.filter_by(session_id=attn_sess.id).order_by(Attendance.timestamp.desc()).all()
    
    return render_template(
        'faculty/session_live.html',
        session=attn_sess,
        qr_img_b64=qr_img_b64,
        current_token=current_token,
        remaining_sec=remaining_sec,
        attendances=attendances
    )

@faculty_bp.route('/session/<int:session_id>/get-qr')
@faculty_required
def get_qr(session_id):
    attn_sess = AttendanceSession.query.get_or_404(session_id)
    qr_img_b64, current_token, remaining_sec = QRService.get_current_qr_image(attn_sess.qr_session_id)
    
    return jsonify({
        'status': 'success',
        'qr_image': qr_img_b64,
        'token': current_token,
        'remaining_seconds': remaining_sec,
        'is_active': attn_sess.status == 'active'
    })

@faculty_bp.route('/session/<int:session_id>/end', methods=['POST'])
@faculty_required
def end_session(session_id):
    attn_sess = AttendanceSession.query.get_or_404(session_id)
    attn_sess.status = 'completed'
    attn_sess.end_time = datetime.utcnow()
    
    if attn_sess.qr_session:
        attn_sess.qr_session.is_active = False
        
    db.session.commit()
    flash('Attendance session closed successfully.', 'info')
    return redirect(url_for('faculty.dashboard'))

@faculty_bp.route('/reports')
@faculty_required
def reports():
    fac = Faculty.query.filter_by(user_id=current_user.id).first_or_404()
    sessions = AttendanceSession.query.filter_by(faculty_id=fac.id).order_by(AttendanceSession.start_time.desc()).all()
    return render_template('faculty/reports.html', sessions=sessions)

@faculty_bp.route('/session/<int:session_id>/export/<fmt>')
@faculty_required
def export_session_report(session_id, fmt):
    attn_sess = AttendanceSession.query.get_or_404(session_id)
    records = Attendance.query.filter_by(session_id=attn_sess.id).all()
    
    title = f"{attn_sess.subject.code} Class {attn_sess.target_class.name} Session"
    if fmt == 'excel':
        buf = ReportService.generate_excel_report(records, title)
        return send_file(buf, download_name=f"{attn_sess.subject.code}_attendance.xlsx", as_attachment=True, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    elif fmt == 'pdf':
        buf = ReportService.generate_pdf_report(records, title)
        return send_file(buf, download_name=f"{attn_sess.subject.code}_attendance.pdf", as_attachment=True, mimetype="application/pdf")
    else:
        flash('Invalid format.', 'danger')
        return redirect(url_for('faculty.reports'))
