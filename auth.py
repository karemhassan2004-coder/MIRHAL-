from flask import Blueprint, jsonify, request, session
from werkzeug.security import generate_password_hash, check_password_hash
from src.models.user import User, OTPVerification, UserType, db
from datetime import datetime, timedelta
import random
import string

auth_bp = Blueprint('auth', __name__)

def generate_otp():
    """Generate a 6-digit OTP code"""
    return ''.join(random.choices(string.digits, k=6))

def send_otp(phone_number, otp_code):
    """
    Send OTP via SMS or WhatsApp
    This is a placeholder - in production, integrate with SMS/WhatsApp API
    """
    print(f"Sending OTP {otp_code} to {phone_number}")
    return True

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.json
        
        # Validate required fields
        required_fields = ['full_name', 'phone_number', 'password']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        # Check if user already exists
        existing_user = User.query.filter_by(phone_number=data['phone_number']).first()
        if existing_user:
            return jsonify({'error': 'User with this phone number already exists'}), 400
        
        # Generate OTP
        otp_code = generate_otp()
        expires_at = datetime.utcnow() + timedelta(minutes=10)
        
        # Save OTP to database
        otp_verification = OTPVerification(
            phone_number=data['phone_number'],
            otp_code=otp_code,
            expires_at=expires_at
        )
        db.session.add(otp_verification)
        
        # Create user (unverified)
        user = User(
            full_name=data['full_name'],
            phone_number=data['phone_number'],
            password_hash=generate_password_hash(data['password']),
            user_type=UserType.PASSENGER
        )
        db.session.add(user)
        db.session.commit()
        
        # Send OTP
        send_otp(data['phone_number'], otp_code)
        
        return jsonify({
            'message': 'Registration successful. Please verify your phone number with the OTP sent.',
            'user_id': user.id
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/verify-otp', methods=['POST'])
def verify_otp():
    """Verify OTP and activate user account"""
    try:
        data = request.json
        phone_number = data.get('phone_number')
        otp_code = data.get('otp_code')
        
        if not phone_number or not otp_code:
            return jsonify({'error': 'Phone number and OTP code are required'}), 400
        
        # Find the OTP record
        otp_record = OTPVerification.query.filter_by(
            phone_number=phone_number,
            otp_code=otp_code,
            is_used=False
        ).first()
        
        if not otp_record:
            return jsonify({'error': 'Invalid OTP code'}), 400
        
        if otp_record.expires_at < datetime.utcnow():
            return jsonify({'error': 'OTP code has expired'}), 400
        
        # Mark OTP as used
        otp_record.is_used = True
        
        # Verify user
        user = User.query.filter_by(phone_number=phone_number).first()
        if user:
            user.is_verified = True
            db.session.commit()
            
            # Create session
            session['user_id'] = user.id
            session['user_type'] = user.user_type.value
            
            return jsonify({
                'message': 'Phone number verified successfully',
                'user': user.to_dict()
            }), 200
        else:
            return jsonify({'error': 'User not found'}), 404
            
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """User login"""
    try:
        data = request.json
        phone_number = data.get('phone_number')
        password = data.get('password')
        
        if not phone_number or not password:
            return jsonify({'error': 'Phone number and password are required'}), 400
        
        # Find user
        user = User.query.filter_by(phone_number=phone_number).first()
        
        if not user or not check_password_hash(user.password_hash, password):
            return jsonify({'error': 'Invalid phone number or password'}), 401
        
        if not user.is_verified:
            return jsonify({'error': 'Please verify your phone number first'}), 401
        
        # Create session
        session['user_id'] = user.id
        session['user_type'] = user.user_type.value
        
        return jsonify({
            'message': 'Login successful',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/logout', methods=['POST'])
def logout():
    """User logout"""
    session.clear()
    return jsonify({'message': 'Logged out successfully'}), 200

@auth_bp.route('/resend-otp', methods=['POST'])
def resend_otp():
    """Resend OTP for phone verification"""
    try:
        data = request.json
        phone_number = data.get('phone_number')
        
        if not phone_number:
            return jsonify({'error': 'Phone number is required'}), 400
        
        # Check if user exists
        user = User.query.filter_by(phone_number=phone_number).first()
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        if user.is_verified:
            return jsonify({'error': 'User is already verified'}), 400
        
        # Generate new OTP
        otp_code = generate_otp()
        expires_at = datetime.utcnow() + timedelta(minutes=10)
        
        # Mark previous OTPs as used
        OTPVerification.query.filter_by(
            phone_number=phone_number,
            is_used=False
        ).update({'is_used': True})
        
        # Create new OTP
        otp_verification = OTPVerification(
            phone_number=phone_number,
            otp_code=otp_code,
            expires_at=expires_at
        )
        db.session.add(otp_verification)
        db.session.commit()
        
        # Send OTP
        send_otp(phone_number, otp_code)
        
        return jsonify({'message': 'OTP sent successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/profile', methods=['GET'])
def get_profile():
    """Get current user profile"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    user = User.query.get(session['user_id'])
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    return jsonify(user.to_dict()), 200

@auth_bp.route('/profile', methods=['PUT'])
def update_profile():
    """Update current user profile"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        user = User.query.get(session['user_id'])
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        data = request.json
        
        # Update allowed fields
        if 'full_name' in data:
            user.full_name = data['full_name']
        
        user.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify(user.to_dict()), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

