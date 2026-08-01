from datetime import datetime
from extensions import db

class QRSession(db.Model):
    __tablename__ = 'qr_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    session_code = db.Column(db.String(100), unique=True, nullable=False, index=True)
    token = db.Column(db.String(255), nullable=False)
    faculty_id = db.Column(db.Integer, db.ForeignKey('faculty.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    
    attendance_session = db.relationship('AttendanceSession', backref='qr_session', uselist=False)

    def is_expired(self):
        return datetime.utcnow() > self.expires_at


class AttendanceSession(db.Model):
    __tablename__ = 'attendance_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    qr_session_id = db.Column(db.Integer, db.ForeignKey('qr_sessions.id'), nullable=False)
    faculty_id = db.Column(db.Integer, db.ForeignKey('faculty.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    start_time = db.Column(db.DateTime, default=datetime.utcnow)
    end_time = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(20), default='active')  # active, completed
    
    subject = db.relationship('Subject', backref='attendance_sessions')
    target_class = db.relationship('Class', backref='attendance_sessions')
    attendances = db.relationship('Attendance', backref='session', lazy=True, cascade='all, delete-orphan')


class Attendance(db.Model):
    __tablename__ = 'attendance'
    
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('attendance_sessions.id', ondelete='CASCADE'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='present')  # present, absent
    device_fingerprint = db.Column(db.String(255), nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    verification_method = db.Column(db.String(50), default='QR')  # QR, Face, Hybrid
    
    __table_args__ = (db.UniqueConstraint('session_id', 'student_id', name='_session_student_uc'),)


class RecognitionLog(db.Model):
    __tablename__ = 'recognition_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), nullable=False)  # SUCCESS, FAILED, NO_FACE, SPOOF_DETECTED
    confidence = db.Column(db.Float, default=0.0)
    log_message = db.Column(db.Text, nullable=True)
