import hashlib
import json
from extensions import db
from app.models import Student, StudentDevice, User

class AuthService:
    
    @staticmethod
    def generate_fingerprint_hash(data):
        """Generate a deterministic SHA256 hash from client device traits."""
        raw = f"{data.get('user_agent', '')}|{data.get('screen_res', '')}|{data.get('platform', '')}|{data.get('timezone', '')}|{data.get('random_device_id', '')}"
        return hashlib.sha256(raw.encode('utf-8')).hexdigest()

    @classmethod
    def register_or_verify_device(cls, student: Student, device_data: dict, ip_address: str):
        """
        Enforce Strict 1-Device Lock Policy:
        - If student has never logged in on a device: Lock account to this device fingerprint.
        - If student is already locked: Ensure login attempt matches registered device fingerprint & UUID.
        """
        fingerprint_hash = cls.generate_fingerprint_hash(device_data)
        random_device_id = device_data.get('random_device_id', '')
        
        existing_device = StudentDevice.query.filter_by(student_id=student.id).first()
        
        if not existing_device:
            # First time login - Bind device permanently
            new_device = StudentDevice(
                student_id=student.id,
                device_fingerprint=fingerprint_hash,
                user_agent=device_data.get('user_agent'),
                screen_res=device_data.get('screen_res'),
                platform=device_data.get('platform'),
                timezone=device_data.get('timezone'),
                random_device_id=random_device_id,
                ip_address=ip_address,
                is_locked=True
            )
            student.is_locked = True
            db.session.add(new_device)
            db.session.commit()
            return True, "Device successfully registered and locked to your account."
        
        # Verify device fingerprint and random device UUID match
        fp_match = (existing_device.device_fingerprint == fingerprint_hash)
        uuid_match = (existing_device.random_device_id == random_device_id) if random_device_id else True
        
        if fp_match or uuid_match:
            return True, "Device verified."
        else:
            return False, "This account is already registered on another device. Please contact Admin."

    @staticmethod
    def reset_device(student_id: int):
        """Admin functionality to clear locked device registration."""
        student = db.session.get(Student, student_id)
        if not student:
            return False, "Student not found."
            
        if student.device:
            db.session.delete(student.device)
            
        student.is_locked = False
        db.session.commit()
        return True, "Student device lock reset successfully. Student can now register a new device."

    @staticmethod
    def toggle_student_status(student_id: int, active_status: bool):
        """Admin functionality to activate/deactivate student account."""
        student = db.session.get(Student, student_id)
        if not student:
            return False, "Student not found."
            
        student.is_active = active_status
        student.user.is_active = active_status
        db.session.commit()
        return True, f"Student account {'activated' if active_status else 'deactivated'}."
