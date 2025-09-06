from flask import Blueprint, jsonify, request, session
from src.models.user import User, Driver, Settlement, VehicleType, UserType, db
from datetime import datetime, timedelta
from werkzeug.utils import secure_filename
import os

drivers_bp = Blueprint('drivers', __name__)

@drivers_bp.route('/apply-driver', methods=['POST'])
def apply_driver():
    """Apply to become a driver"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        data = request.json
        user_id = session['user_id']
        
        # Check if user already has a driver profile
        existing_driver = Driver.query.filter_by(user_id=user_id).first()
        if existing_driver:
            return jsonify({'error': 'Driver profile already exists'}), 400
        
        # Validate required fields
        required_fields = [
            'vehicle_type', 'governorate', 'national_id', 'license_number',
            'license_expiry', 'vehicle_license', 'vehicle_plate_number',
            'emergency_contact_name', 'emergency_contact_phone',
            'emergency_contact_address', 'emergency_contact_national_id'
        ]
        
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        # Validate vehicle type
        try:
            vehicle_type = VehicleType(data['vehicle_type'])
        except ValueError:
            return jsonify({'error': 'Invalid vehicle type'}), 400
        
        # Parse license expiry date
        try:
            license_expiry = datetime.strptime(data['license_expiry'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid license expiry date format (YYYY-MM-DD)'}), 400
        
        # Create driver profile
        driver = Driver(
            user_id=user_id,
            vehicle_type=vehicle_type,
            governorate=data['governorate'],
            national_id=data['national_id'],
            license_number=data['license_number'],
            license_expiry=license_expiry,
            vehicle_license=data['vehicle_license'],
            vehicle_plate_number=data['vehicle_plate_number'],
            emergency_contact_name=data['emergency_contact_name'],
            emergency_contact_phone=data['emergency_contact_phone'],
            emergency_contact_address=data['emergency_contact_address'],
            emergency_contact_national_id=data['emergency_contact_national_id']
        )
        
        # Update user type
        user = User.query.get(user_id)
        user.user_type = UserType.DRIVER
        
        db.session.add(driver)
        db.session.commit()
        
        return jsonify({
            'message': 'Driver application submitted successfully. You will be contacted within 2 business days.',
            'driver': driver.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@drivers_bp.route('/driver-profile', methods=['GET'])
def get_driver_profile():
    """Get driver profile"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    driver = Driver.query.filter_by(user_id=session['user_id']).first()
    if not driver:
        return jsonify({'error': 'Driver profile not found'}), 404
    
    return jsonify(driver.to_dict()), 200

@drivers_bp.route('/driver-status', methods=['POST'])
def toggle_driver_status():
    """Toggle driver online/offline status"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        driver = Driver.query.filter_by(user_id=session['user_id']).first()
        if not driver:
            return jsonify({'error': 'Driver profile not found'}), 404
        
        if not driver.is_approved:
            return jsonify({'error': 'Driver profile not approved yet'}), 403
        
        # Check if driver has pending settlements over 48 hours
        if driver.pending_settlement > 0 and driver.last_settlement_date:
            hours_since_last_settlement = (datetime.utcnow() - driver.last_settlement_date).total_seconds() / 3600
            if hours_since_last_settlement > 48:
                return jsonify({
                    'error': 'Please settle your pending payments before going online',
                    'pending_amount': driver.pending_settlement
                }), 403
        
        data = request.json
        is_active = data.get('is_active', not driver.is_active)
        
        driver.is_active = is_active
        db.session.commit()
        
        status = 'online' if is_active else 'offline'
        return jsonify({
            'message': f'Driver status changed to {status}',
            'is_active': is_active
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@drivers_bp.route('/daily-settlement', methods=['GET'])
def get_daily_settlement():
    """Get driver's daily settlement information"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    driver = Driver.query.filter_by(user_id=session['user_id']).first()
    if not driver:
        return jsonify({'error': 'Driver profile not found'}), 404
    
    # Calculate today's earnings
    today = datetime.utcnow().date()
    from src.models.user import RideRequest, RideStatus
    
    today_rides = RideRequest.query.filter(
        RideRequest.driver_id == driver.id,
        RideRequest.status == RideStatus.COMPLETED,
        db.func.date(RideRequest.completed_at) == today
    ).all()
    
    today_earnings = sum(ride.final_price for ride in today_rides)
    today_commission = today_earnings * 0.15  # 15% commission
    today_net_earnings = today_earnings - today_commission
    
    # Calculate settlement deadline
    settlement_deadline = None
    if driver.last_settlement_date:
        settlement_deadline = driver.last_settlement_date + timedelta(hours=48)
    elif driver.pending_settlement > 0:
        # If no last settlement date but has pending amount, set deadline to 48 hours from now
        settlement_deadline = datetime.utcnow() + timedelta(hours=48)
    
    return jsonify({
        'today_rides': len(today_rides),
        'today_earnings': today_earnings,
        'today_commission': today_commission,
        'today_net_earnings': today_net_earnings,
        'pending_settlement': driver.pending_settlement,
        'settlement_deadline': settlement_deadline.isoformat() if settlement_deadline else None,
        'can_go_online': settlement_deadline is None or settlement_deadline > datetime.utcnow()
    }), 200

@drivers_bp.route('/submit-settlement', methods=['POST'])
def submit_settlement():
    """Submit settlement payment"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        driver = Driver.query.filter_by(user_id=session['user_id']).first()
        if not driver:
            return jsonify({'error': 'Driver profile not found'}), 404
        
        if driver.pending_settlement <= 0:
            return jsonify({'error': 'No pending settlement amount'}), 400
        
        data = request.json
        amount = float(data.get('amount', 0))
        payment_method = data.get('payment_method')
        
        if amount <= 0:
            return jsonify({'error': 'Invalid amount'}), 400
        
        if payment_method not in ['instapay', 'bank_transfer']:
            return jsonify({'error': 'Invalid payment method'}), 400
        
        if amount > driver.pending_settlement:
            return jsonify({'error': 'Amount exceeds pending settlement'}), 400
        
        # Create settlement record
        settlement = Settlement(
            driver_id=driver.id,
            amount=amount,
            payment_method=payment_method,
            payment_screenshot=data.get('payment_screenshot')  # Base64 or file path
        )
        
        db.session.add(settlement)
        db.session.commit()
        
        return jsonify({
            'message': 'Settlement submitted successfully. Awaiting admin approval.',
            'settlement_id': settlement.id
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@drivers_bp.route('/settlements', methods=['GET'])
def get_settlements():
    """Get driver's settlement history"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    driver = Driver.query.filter_by(user_id=session['user_id']).first()
    if not driver:
        return jsonify({'error': 'Driver profile not found'}), 404
    
    settlements = Settlement.query.filter_by(driver_id=driver.id).order_by(
        Settlement.created_at.desc()
    ).all()
    
    return jsonify([{
        'id': s.id,
        'amount': s.amount,
        'payment_method': s.payment_method,
        'status': s.status,
        'created_at': s.created_at.isoformat(),
        'processed_at': s.processed_at.isoformat() if s.processed_at else None
    } for s in settlements]), 200

@drivers_bp.route('/driver-stats', methods=['GET'])
def get_driver_stats():
    """Get driver statistics and performance metrics"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    driver = Driver.query.filter_by(user_id=session['user_id']).first()
    if not driver:
        return jsonify({'error': 'Driver profile not found'}), 404
    
    # Calculate insurance level based on points
    insurance_level = 'bronze'
    if driver.points >= 1000:
        insurance_level = 'gold'
    elif driver.points >= 500:
        insurance_level = 'silver'
    
    # Update insurance level if changed
    if driver.insurance_level != insurance_level:
        driver.insurance_level = insurance_level
        db.session.commit()
    
    # Calculate weekly and monthly stats
    from src.models.user import RideRequest, RideStatus
    
    # This week's rides
    week_start = datetime.utcnow() - timedelta(days=7)
    weekly_rides = RideRequest.query.filter(
        RideRequest.driver_id == driver.id,
        RideRequest.status == RideStatus.COMPLETED,
        RideRequest.completed_at >= week_start
    ).count()
    
    # This month's rides
    month_start = datetime.utcnow().replace(day=1)
    monthly_rides = RideRequest.query.filter(
        RideRequest.driver_id == driver.id,
        RideRequest.status == RideStatus.COMPLETED,
        RideRequest.completed_at >= month_start
    ).count()
    
    return jsonify({
        'total_rides': driver.total_rides,
        'rating': driver.rating,
        'points': driver.points,
        'insurance_level': insurance_level,
        'weekly_rides': weekly_rides,
        'monthly_rides': monthly_rides,
        'wallet_balance': driver.wallet_balance,
        'pending_settlement': driver.pending_settlement,
        'is_active': driver.is_active,
        'is_approved': driver.is_approved
    }), 200

@drivers_bp.route('/emergency-contact', methods=['GET'])
def get_emergency_contacts():
    """Get emergency contact information for safety"""
    return jsonify({
        'police': '122',
        'ambulance': '123',
        'fire_department': '180',
        'mirhal_support': '+201234567890'  # Replace with actual support number
    }), 200

# Admin routes for driver management
@drivers_bp.route('/admin/pending-drivers', methods=['GET'])
def get_pending_drivers():
    """Get drivers pending approval (Admin only)"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    # Check if user is admin
    user = User.query.get(session['user_id'])
    if not user or user.user_type != UserType.ADMIN:
        return jsonify({'error': 'Admin access required'}), 403
    
    pending_drivers = Driver.query.filter_by(is_approved=False).all()
    
    return jsonify([{
        'id': d.id,
        'user_id': d.user_id,
        'full_name': d.user.full_name,
        'phone_number': d.user.phone_number,
        'vehicle_type': d.vehicle_type.value,
        'governorate': d.governorate,
        'national_id': d.national_id,
        'license_number': d.license_number,
        'vehicle_plate_number': d.vehicle_plate_number,
        'created_at': d.created_at.isoformat()
    } for d in pending_drivers]), 200

@drivers_bp.route('/admin/approve-driver/<int:driver_id>', methods=['POST'])
def approve_driver(driver_id):
    """Approve a driver application (Admin only)"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    # Check if user is admin
    user = User.query.get(session['user_id'])
    if not user or user.user_type != UserType.ADMIN:
        return jsonify({'error': 'Admin access required'}), 403
    
    try:
        driver = Driver.query.get_or_404(driver_id)
        data = request.json
        
        is_approved = data.get('is_approved', True)
        driver.is_approved = is_approved
        
        db.session.commit()
        
        status = 'approved' if is_approved else 'rejected'
        return jsonify({
            'message': f'Driver {status} successfully',
            'driver_id': driver_id
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@drivers_bp.route('/admin/approve-settlement/<int:settlement_id>', methods=['POST'])
def approve_settlement(settlement_id):
    """Approve a settlement payment (Admin only)"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    # Check if user is admin
    user = User.query.get(session['user_id'])
    if not user or user.user_type != UserType.ADMIN:
        return jsonify({'error': 'Admin access required'}), 403
    
    try:
        settlement = Settlement.query.get_or_404(settlement_id)
        data = request.json
        
        is_approved = data.get('is_approved', True)
        
        if is_approved:
            settlement.status = 'approved'
            settlement.processed_at = datetime.utcnow()
            
            # Update driver's pending settlement
            driver = settlement.driver
            driver.pending_settlement -= settlement.amount
            driver.last_settlement_date = datetime.utcnow()
            
            # Award bonus points for timely settlement
            driver.points += 5
        else:
            settlement.status = 'rejected'
            settlement.processed_at = datetime.utcnow()
        
        db.session.commit()
        
        status = 'approved' if is_approved else 'rejected'
        return jsonify({
            'message': f'Settlement {status} successfully',
            'settlement_id': settlement_id
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

