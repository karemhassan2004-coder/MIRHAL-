from flask import Blueprint, request, jsonify, session
from datetime import datetime, timedelta
import json

driver_dashboard_bp = Blueprint('driver_dashboard', __name__)

# Mock database for demonstration
drivers_db = {}
rides_db = {}
settlements_db = {}

@driver_dashboard_bp.route('/api/driver/register', methods=['POST'])
def register_driver():
    """Register a new driver"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['full_name', 'phone', 'national_id', 'license_number', 
                          'vehicle_type', 'vehicle_model', 'vehicle_year', 
                          'vehicle_plate', 'bank_account']
        
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'حقل {field} مطلوب'}), 400
        
        driver_id = len(drivers_db) + 1
        
        driver_data = {
            'id': driver_id,
            'full_name': data['full_name'],
            'phone': data['phone'],
            'national_id': data['national_id'],
            'license_number': data['license_number'],
            'license_expiry': data.get('license_expiry'),
            'vehicle_type': data['vehicle_type'],
            'vehicle_model': data['vehicle_model'],
            'vehicle_year': data['vehicle_year'],
            'vehicle_plate': data['vehicle_plate'],
            'vehicle_color': data.get('vehicle_color', ''),
            'bank_account': data['bank_account'],
            'emergency_contact': data.get('emergency_contact', ''),
            'address': data.get('address', ''),
            'status': 'pending_approval',
            'rating': 5.0,
            'total_rides': 0,
            'total_earnings': 0.0,
            'created_at': datetime.now().isoformat(),
            'is_online': False,
            'current_location': None
        }
        
        drivers_db[driver_id] = driver_data
        
        return jsonify({
            'message': 'تم تسجيل طلب الانضمام بنجاح! سيتم مراجعة البيانات والتواصل معك قريباً.',
            'driver_id': driver_id
        }), 201
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ أثناء التسجيل'}), 500

@driver_dashboard_bp.route('/api/driver/login', methods=['POST'])
def driver_login():
    """Driver login"""
    try:
        data = request.get_json()
        phone = data.get('phone')
        license_number = data.get('license_number')
        
        # Find driver by phone and license
        driver = None
        for d in drivers_db.values():
            if d['phone'] == phone and d['license_number'] == license_number:
                driver = d
                break
        
        if not driver:
            return jsonify({'error': 'بيانات الدخول غير صحيحة'}), 401
        
        if driver['status'] != 'approved':
            return jsonify({'error': 'حسابك قيد المراجعة أو غير مفعل'}), 403
        
        # Store driver session
        session['driver_id'] = driver['id']
        session['user_type'] = 'driver'
        
        return jsonify({
            'message': 'تم تسجيل الدخول بنجاح',
            'driver': {
                'id': driver['id'],
                'name': driver['full_name'],
                'phone': driver['phone'],
                'vehicle_type': driver['vehicle_type'],
                'rating': driver['rating'],
                'status': driver['status']
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ أثناء تسجيل الدخول'}), 500

@driver_dashboard_bp.route('/api/driver/dashboard', methods=['GET'])
def get_driver_dashboard():
    """Get driver dashboard data"""
    try:
        driver_id = session.get('driver_id')
        if not driver_id:
            return jsonify({'error': 'غير مسموح بالوصول'}), 401
        
        driver = drivers_db.get(driver_id)
        if not driver:
            return jsonify({'error': 'السائق غير موجود'}), 404
        
        # Get driver's rides for today
        today = datetime.now().date()
        today_rides = []
        total_today_earnings = 0
        
        for ride in rides_db.values():
            if (ride.get('driver_id') == driver_id and 
                datetime.fromisoformat(ride['created_at']).date() == today):
                today_rides.append(ride)
                if ride['status'] == 'completed':
                    total_today_earnings += ride.get('fare', 0)
        
        # Get pending rides (available for acceptance)
        pending_rides = []
        for ride in rides_db.values():
            if (ride['status'] == 'pending' and 
                ride.get('vehicle_type') == driver['vehicle_type']):
                pending_rides.append({
                    'id': ride['id'],
                    'pickup_address': ride['pickup_location']['address'],
                    'destination_address': ride['destination_location']['address'],
                    'distance': ride['distance_km'],
                    'estimated_fare': ride['estimated_fare'],
                    'created_at': ride['created_at']
                })
        
        # Get weekly earnings
        week_start = datetime.now() - timedelta(days=7)
        weekly_earnings = 0
        weekly_rides = 0
        
        for ride in rides_db.values():
            if (ride.get('driver_id') == driver_id and 
                datetime.fromisoformat(ride['created_at']) >= week_start and
                ride['status'] == 'completed'):
                weekly_earnings += ride.get('fare', 0)
                weekly_rides += 1
        
        dashboard_data = {
            'driver_info': {
                'name': driver['full_name'],
                'rating': driver['rating'],
                'total_rides': driver['total_rides'],
                'vehicle_info': f"{driver['vehicle_type']} - {driver['vehicle_model']} {driver['vehicle_year']}",
                'is_online': driver['is_online']
            },
            'today_stats': {
                'rides_count': len(today_rides),
                'earnings': total_today_earnings,
                'hours_online': 8.5  # Mock data
            },
            'weekly_stats': {
                'rides_count': weekly_rides,
                'earnings': weekly_earnings,
                'average_rating': driver['rating']
            },
            'pending_rides': pending_rides[:5],  # Show only first 5
            'recent_rides': [
                {
                    'id': ride['id'],
                    'pickup_address': ride['pickup_location']['address'][:50] + '...',
                    'destination_address': ride['destination_location']['address'][:50] + '...',
                    'fare': ride.get('fare', 0),
                    'status': ride['status'],
                    'completed_at': ride.get('completed_at', ride['created_at'])
                }
                for ride in today_rides[-5:]  # Last 5 rides
            ]
        }
        
        return jsonify(dashboard_data), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ في تحميل البيانات'}), 500

@driver_dashboard_bp.route('/api/driver/toggle-online', methods=['POST'])
def toggle_online_status():
    """Toggle driver online/offline status"""
    try:
        driver_id = session.get('driver_id')
        if not driver_id:
            return jsonify({'error': 'غير مسموح بالوصول'}), 401
        
        driver = drivers_db.get(driver_id)
        if not driver:
            return jsonify({'error': 'السائق غير موجود'}), 404
        
        data = request.get_json()
        is_online = data.get('is_online', not driver['is_online'])
        location = data.get('location')
        
        driver['is_online'] = is_online
        if location:
            driver['current_location'] = location
        
        status_text = 'متاح' if is_online else 'غير متاح'
        
        return jsonify({
            'message': f'تم تغيير الحالة إلى {status_text}',
            'is_online': is_online
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ في تغيير الحالة'}), 500

@driver_dashboard_bp.route('/api/driver/accept-ride', methods=['POST'])
def accept_ride():
    """Accept a ride request"""
    try:
        driver_id = session.get('driver_id')
        if not driver_id:
            return jsonify({'error': 'غير مسموح بالوصول'}), 401
        
        data = request.get_json()
        ride_id = data.get('ride_id')
        
        ride = rides_db.get(ride_id)
        if not ride:
            return jsonify({'error': 'الرحلة غير موجودة'}), 404
        
        if ride['status'] != 'pending':
            return jsonify({'error': 'هذه الرحلة غير متاحة للقبول'}), 400
        
        driver = drivers_db.get(driver_id)
        if not driver['is_online']:
            return jsonify({'error': 'يجب أن تكون متاحاً لقبول الرحلات'}), 400
        
        # Accept the ride
        ride['status'] = 'accepted'
        ride['driver_id'] = driver_id
        ride['accepted_at'] = datetime.now().isoformat()
        
        return jsonify({
            'message': 'تم قبول الرحلة بنجاح!',
            'ride': {
                'id': ride['id'],
                'pickup_address': ride['pickup_location']['address'],
                'destination_address': ride['destination_location']['address'],
                'passenger_phone': ride.get('passenger_phone', 'غير متاح')
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ في قبول الرحلة'}), 500

@driver_dashboard_bp.route('/api/driver/update-ride-status', methods=['POST'])
def update_ride_status():
    """Update ride status (start trip, complete trip)"""
    try:
        driver_id = session.get('driver_id')
        if not driver_id:
            return jsonify({'error': 'غير مسموح بالوصول'}), 401
        
        data = request.get_json()
        ride_id = data.get('ride_id')
        new_status = data.get('status')  # 'started', 'completed'
        
        ride = rides_db.get(ride_id)
        if not ride or ride.get('driver_id') != driver_id:
            return jsonify({'error': 'الرحلة غير موجودة أو غير مخصصة لك'}), 404
        
        if new_status == 'started' and ride['status'] == 'accepted':
            ride['status'] = 'started'
            ride['started_at'] = datetime.now().isoformat()
            message = 'تم بدء الرحلة'
            
        elif new_status == 'completed' and ride['status'] == 'started':
            ride['status'] = 'completed'
            ride['completed_at'] = datetime.now().isoformat()
            
            # Calculate actual fare (for now, use estimated fare)
            ride['fare'] = float(ride['estimated_fare'].replace(' جنيه', ''))
            
            # Update driver stats
            driver = drivers_db.get(driver_id)
            driver['total_rides'] += 1
            driver['total_earnings'] += ride['fare']
            
            message = 'تم إنهاء الرحلة بنجاح'
            
        else:
            return jsonify({'error': 'حالة الرحلة غير صحيحة'}), 400
        
        return jsonify({
            'message': message,
            'ride_status': ride['status']
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ في تحديث حالة الرحلة'}), 500

@driver_dashboard_bp.route('/api/driver/earnings', methods=['GET'])
def get_driver_earnings():
    """Get driver earnings breakdown"""
    try:
        driver_id = session.get('driver_id')
        if not driver_id:
            return jsonify({'error': 'غير مسموح بالوصول'}), 401
        
        # Get earnings for different periods
        now = datetime.now()
        today = now.date()
        week_start = now - timedelta(days=7)
        month_start = now - timedelta(days=30)
        
        earnings_data = {
            'today': {'rides': 0, 'earnings': 0},
            'week': {'rides': 0, 'earnings': 0},
            'month': {'rides': 0, 'earnings': 0},
            'total': {'rides': 0, 'earnings': 0}
        }
        
        for ride in rides_db.values():
            if (ride.get('driver_id') == driver_id and 
                ride['status'] == 'completed'):
                
                ride_date = datetime.fromisoformat(ride['completed_at'])
                fare = ride.get('fare', 0)
                
                earnings_data['total']['rides'] += 1
                earnings_data['total']['earnings'] += fare
                
                if ride_date.date() == today:
                    earnings_data['today']['rides'] += 1
                    earnings_data['today']['earnings'] += fare
                
                if ride_date >= week_start:
                    earnings_data['week']['rides'] += 1
                    earnings_data['week']['earnings'] += fare
                
                if ride_date >= month_start:
                    earnings_data['month']['rides'] += 1
                    earnings_data['month']['earnings'] += fare
        
        return jsonify(earnings_data), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ في تحميل بيانات الأرباح'}), 500

@driver_dashboard_bp.route('/api/driver/logout', methods=['POST'])
def driver_logout():
    """Driver logout"""
    try:
        driver_id = session.get('driver_id')
        if driver_id and driver_id in drivers_db:
            drivers_db[driver_id]['is_online'] = False
        
        session.clear()
        
        return jsonify({'message': 'تم تسجيل الخروج بنجاح'}), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ أثناء تسجيل الخروج'}), 500

