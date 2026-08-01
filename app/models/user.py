from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from extensions import db

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='student')  # admin, faculty, student
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    faculty_profile = db.relationship('Faculty', backref='user', uselist=False, cascade='all, delete-orphan')
    student_profile = db.relationship('Student', backref='user', uselist=False, cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


class StudentDevice(db.Model):
    __tablename__ = 'student_devices'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False, unique=True)
    device_fingerprint = db.Column(db.String(255), nullable=False, index=True)
    user_agent = db.Column(db.Text, nullable=True)
    screen_res = db.Column(db.String(50), nullable=True)
    platform = db.Column(db.String(50), nullable=True)
    timezone = db.Column(db.String(50), nullable=True)
    random_device_id = db.Column(db.String(100), nullable=False)
    ip_address = db.Column(db.String(45), nullable=True)
    registered_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_locked = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f'<StudentDevice Student:{self.student_id} Fingerprint:{self.device_fingerprint[:8]}...>'
