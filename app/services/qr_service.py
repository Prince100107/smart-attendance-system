import uuid
import hmac
import hashlib
import io
import base64
from datetime import datetime, timedelta
import qrcode
from flask import current_app
from extensions import db
from app.models import QRSession, AttendanceSession, Attendance, Student
from app.services.auth_service import AuthService

class QRService:
    
    @classmethod
    def generate_token(cls, session_code: str, secret_key: str) -> str:
        """Generates dynamic time-decaying verification token."""
        time_slot = int(datetime.utcnow().timestamp()) // current_app.config.get('QR_EXPIRY_SECONDS', 30)
        msg = f"{session_code}:{time_slot}".encode('utf-8')
        return hmac.new(secret_key.encode('utf-8'), msg, hashlib.sha256).hexdigest()

    @classmethod
    def create_session(cls, faculty_id: int, subject_id: int, class_id: int):
        """Starts a new faculty attendance session & creates initial dynamic QR token."""
        # Deactivate any existing active session for this faculty/subject/class
        existing = AttendanceSession.query.filter_by(
            faculty_id=faculty_id,
            subject_id=subject_id,
            class_id=class_id,
            status='active'
        ).first()
        
        if existing:
            existing.status = 'completed'
            existing.end_time = datetime.utcnow()
            
        session_code = f"SESS-{uuid.uuid4().hex[:10].upper()}"
        secret_key = current_app.config['SECRET_KEY']
        token = cls.generate_token(session_code, secret_key)
        
        expires_at = datetime.utcnow() + timedelta(seconds=current_app.config.get('QR_EXPIRY_SECONDS', 30))
        
        qr_sess = QRSession(
            session_code=session_code,
            token=token,
            faculty_id=faculty_id,
            subject_id=subject_id,
            class_id=class_id,
            expires_at=expires_at,
            is_active=True
        )
        db.session.add(qr_sess)
        db.session.flush()
        
        attn_sess = AttendanceSession(
            qr_session_id=qr_sess.id,
            faculty_id=faculty_id,
            subject_id=subject_id,
            class_id=class_id,
            start_time=datetime.utcnow(),
            status='active'
        )
        db.session.add(attn_sess)
        db.session.commit()
        
        return attn_sess, qr_sess

    @classmethod
    def get_current_qr_image(cls, qr_session_id: int) -> tuple[str, str, int]:
        """Refreshes and returns base64 PNG QR image string, token, and remaining seconds."""
        qr_sess = db.session.get(QRSession, qr_session_id)
        if not qr_sess or not qr_sess.is_active:
            return "", "", 0
            
        secret_key = current_app.config['SECRET_KEY']
        current_token = cls.generate_token(qr_sess.session_code, secret_key)
        
        # Update token in DB
        qr_sess.token = current_token
        qr_sess.expires_at = datetime.utcnow() + timedelta(seconds=current_app.config.get('QR_EXPIRY_SECONDS', 30))
        db.session.commit()
        
        # Payload embedded in QR Code
        payload = json_payload = f"{qr_sess.session_code}:{current_token}"
        
        # Generate QR Code image in memory
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=8,
            border=2,
        )
        qr.add_data(payload)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#00f2fe", back_color="#0f172a")
        
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        b64_img = base64.b64encode(buf.getvalue()).decode('utf-8')
        
        return b64_img, current_token, current_app.config.get('QR_EXPIRY_SECONDS', 30)

    @classmethod
    def mark_attendance(cls, student: Student, payload: str, device_traits: dict, ip_address: str):
        """Validates QR payload & device lock, then records attendance."""
        if not payload or ':' not in payload:
            return False, "Invalid QR Code format."
            
        session_code, token = payload.split(':', 1)
        
        qr_sess = QRSession.query.filter_by(session_code=session_code, is_active=True).first()
        if not qr_sess:
            return False, "Attendance session is not active or has ended."
            
        attn_sess = AttendanceSession.query.filter_by(qr_session_id=qr_sess.id, status='active').first()
        if not attn_sess:
            return False, "Attendance session closed."
            
        # Check student class assignment
        if student.class_id != attn_sess.class_id:
            return False, "You are not enrolled in this class session."
            
        # Verify Dynamic Token (Check current & previous 30s window to handle clock drift)
        secret_key = current_app.config['SECRET_KEY']
        current_token = cls.generate_token(session_code, secret_key)
        
        if token != current_token and token != qr_sess.token:
            return False, "QR Expired. Please scan the newly generated QR code."
            
        # Verify Student Device Fingerprint
        device_valid, dev_msg = AuthService.register_or_verify_device(student, device_traits, ip_address)
        if not device_valid:
            return False, dev_msg
            
        # Check for duplicate attendance submission
        existing_attn = Attendance.query.filter_by(
            session_id=attn_sess.id,
            student_id=student.id
        ).first()
        
        if existing_attn:
            return False, "Attendance Already Marked for this session."
            
        # Record Attendance
        fp_hash = AuthService.generate_fingerprint_hash(device_traits)
        new_attn = Attendance(
            session_id=attn_sess.id,
            student_id=student.id,
            timestamp=datetime.utcnow(),
            status='present',
            device_fingerprint=fp_hash,
            ip_address=ip_address,
            verification_method='QR'
        )
        db.session.add(new_attn)
        db.session.commit()
        
        return True, "Attendance Marked Successfully!"
