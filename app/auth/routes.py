from flask import render_template, redirect, url_for, flash, request, jsonify, session
from flask_login import login_user, logout_user, login_required, current_user
from app.auth import auth_bp
from app.models import User, Student
from app.services.auth_service import AuthService
from extensions import db, login_manager

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif current_user.role == 'faculty':
            return redirect(url_for('faculty.dashboard'))
        elif current_user.role == 'student':
            return redirect(url_for('student.dashboard'))
            
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        device_data_json = request.form.get('device_data', '{}')
        
        try:
            import json
            device_traits = json.loads(device_data_json)
        except Exception:
            device_traits = {}
            
        user = User.query.filter_by(username=username).first()
        
        if not user or not user.check_password(password):
            flash('Invalid username or password.', 'danger')
            return render_template('auth/login.html')
            
        if not user.is_active:
            flash('Your account has been deactivated. Please contact Admin.', 'warning')
            return render_template('auth/login.html')
            
        # Role Specific Verification
        if user.role == 'student':
            student = Student.query.filter_by(user_id=user.id).first()
            if not student:
                flash('Student profile not found.', 'danger')
                return render_template('auth/login.html')
                
            # Verify Device Lock Rule
            client_ip = request.remote_addr
            device_valid, dev_msg = AuthService.register_or_verify_device(student, device_traits, client_ip)
            
            if not device_valid:
                return render_template('auth/device_blocked.html', message=dev_msg, username=username)
                
        # Successful Login & Persistent Remember Me
        login_user(user, remember=True)
        session.permanent = True
        
        if user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif user.role == 'faculty':
            return redirect(url_for('faculty.dashboard'))
        else:
            return redirect(url_for('student.dashboard'))
            
    return render_template('auth/login.html')

@auth_bp.route('/device-blocked')
def device_blocked():
    message = request.args.get('msg', 'This account is locked to another device. Please contact Admin.')
    return render_template('auth/device_blocked.html', message=message)

@auth_bp.route('/logout')
@login_required
def logout():
    # Strict Student Rule: Students CANNOT logout from their registered device!
    if current_user.role == 'student':
        flash('Logout is disabled for student accounts on registered devices.', 'warning')
        return redirect(url_for('student.dashboard'))
        
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))
