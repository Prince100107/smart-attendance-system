from datetime import datetime
from extensions import db

class Department(db.Model):
    __tablename__ = 'departments'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    code = db.Column(db.String(20), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    faculties = db.relationship('Faculty', backref='department', lazy=True)
    students = db.relationship('Student', backref='department', lazy=True)
    subjects = db.relationship('Subject', backref='department', lazy=True)
    classes = db.relationship('Class', backref='department', lazy=True)

    def __repr__(self):
        return f'<Department {self.code} - {self.name}>'


class Class(db.Model):
    __tablename__ = 'classes'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)  # e.g., "B.Tech CSE 3rd Year"
    section = db.Column(db.String(10), nullable=False, default='A')  # e.g., "A", "B"
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    students = db.relationship('Student', backref='student_class', lazy=True)
    subject_assignments = db.relationship('SubjectAssignment', backref='assigned_class', lazy=True)

    def __repr__(self):
        return f'<Class {self.name} Sec-{self.section}>'


class Subject(db.Model):
    __tablename__ = 'subjects'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), nullable=False, unique=True)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    subject_assignments = db.relationship('SubjectAssignment', backref='subject', lazy=True)

    def __repr__(self):
        return f'<Subject {self.code} - {self.name}>'


class Faculty(db.Model):
    __tablename__ = 'faculty'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    subject_assignments = db.relationship('SubjectAssignment', backref='faculty', lazy=True)
    qr_sessions = db.relationship('QRSession', backref='faculty', lazy=True)
    attendance_sessions = db.relationship('AttendanceSession', backref='faculty', lazy=True)

    def __repr__(self):
        return f'<Faculty {self.name}>'


class Student(db.Model):
    __tablename__ = 'students'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True)
    name = db.Column(db.String(100), nullable=False)
    roll_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    is_locked = db.Column(db.Boolean, default=False)  # True once locked to a device
    is_active = db.Column(db.Boolean, default=True)
    face_embedding = db.Column(db.Text, nullable=True)  # JSON formatted facial feature vector
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    device = db.relationship('StudentDevice', backref='student', uselist=False, cascade='all, delete-orphan')
    attendances = db.relationship('Attendance', backref='student', lazy=True)
    recognition_logs = db.relationship('RecognitionLog', backref='student', lazy=True)

    def __repr__(self):
        return f'<Student {self.roll_number} - {self.name}>'


class SubjectAssignment(db.Model):
    __tablename__ = 'subject_assignments'
    
    id = db.Column(db.Integer, primary_key=True)
    faculty_id = db.Column(db.Integer, db.ForeignKey('faculty.id', ondelete='CASCADE'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id', ondelete='CASCADE'), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id', ondelete='CASCADE'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('faculty_id', 'subject_id', 'class_id', name='_faculty_subject_class_uc'),)

    def __repr__(self):
        return f'<SubjectAssignment Faculty:{self.faculty_id} Subj:{self.subject_id} Class:{self.class_id}>'
