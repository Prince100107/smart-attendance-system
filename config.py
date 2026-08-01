import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'smart-attendance-local-secret-key-2026-production'
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or f"sqlite:///{os.path.join(BASE_DIR, 'smart_attendance.db')}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Session Security & Persistence
    SESSION_COOKIE_NAME = 'smart_attn_session'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 31536000  # 1 Year for persistent student login
    
    # QR Code Configuration
    QR_EXPIRY_SECONDS = 30
    
    # Security Rules
    DEVICE_LOCK_STRICT = True
