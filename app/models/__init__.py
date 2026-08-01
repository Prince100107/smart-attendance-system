from app.models.user import User, StudentDevice
from app.models.academic import Department, Class, Subject, Faculty, Student, SubjectAssignment
from app.models.attendance import QRSession, AttendanceSession, Attendance, RecognitionLog

__all__ = [
    'User',
    'StudentDevice',
    'Department',
    'Class',
    'Subject',
    'Faculty',
    'Student',
    'SubjectAssignment',
    'QRSession',
    'AttendanceSession',
    'Attendance',
    'RecognitionLog'
]
