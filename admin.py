from flask import Blueprint, request, jsonify, session
from datetime import datetime, timedelta
import json

admin_bp = Blueprint('admin', __name__)

# Mock data for demonstration
mock_drivers = [
    {
        'id': 1,
        'name': 'أحمد محمد',
        'phone': '01123456789',
        'vehicle_type': 'سيدان',
        'vehicle_plate': 'أ ب ج 123',
        'status': 'active',
        'rating': 4.8,
        'total_rides': 156,
        'total_earnings': 12500,
        'pending_settlement': 2300,
        'is_online': True,
        'registration_date': '2024-01-15',
        'last_active': '2024-09-06 10:30:00'
    },
    {
        'id': 2,
        'name': 'محمد علي',
        'phone': '01234567890',
        'vehicle_type': 'سوزوكي',
        'vehicle_plate': 'د ه و 456',
        'status': 'active',
        'rating': 4.6,
        'total_rides': 89,
        'total_earnings': 7800,
        'pending_settlement': 1200,
        'is_online': False,
        'registration_date': '2024-02-20',
        'last_active': '2024-09-05 18:45:00'
    },
    {
        'id': 3,
        'name': 'خالد حسن',
        'phone': '01345678901',
        'vehicle_type': 'تويوتا هاي ايس',
        'vehicle_plate': 'ز ح ط 789',
        'status': 'pending',
        'rating': 0,
        'total_rides': 0,
        'total_earnings': 0,
        'pending_settlement': 0,
        'is_online': False,
        'registration_date': '2024-09-05',
        'last_active': '2024-09-05 14:20:00'
    }
]

mock_shipping_requests = [
    {
        'id': 1,
        'client_name': 'سارة أحمد',
        'client_phone': '01111111111',
        'type': 'local',
        'cargo_type': 'بضائع عامة',
        'pickup_address': 'القاهرة - مدينة نصر',
        'delivery_address': 'الجيزة - المهندسين',
        'pieces_count': 5,
        'total_weight': 25,
        'cargo_value': 5000,
        'pickup_date': '2024-09-07',
        'delivery_date': '2024-09-08',
        'status': 'pending',
        'created_at': '2024-09-06 09:15:00',
        'estimated_cost': 350
    },
    {
        'id': 2,
        'client_name': 'محمد يوسف',
        'client_phone': '01222222222',
        'type': 'international',
        'cargo_type': 'إلكترونيات',
        'pickup_address': 'القاهرة - التجمع الخامس',
        'delivery_address': 'دبي - الإمارات',
        'pieces_count': 2,
        'total_weight': 15,
        'cargo_value': 25000,
        'pickup_date': '2024-09-10',
        'delivery_date': '2024-09-15',
        'status': 'in_progress',
        'created_at': '2024-09-04 14:30:00',
        'estimated_cost': 2500
    }
]

mock_rides = [
    {
        'id': 1,
        'passenger_name': 'فاطمة علي',
        'passenger_phone': '01333333333',
        'driver_name': 'أحمد محمد',
        'pickup_address': 'القاهرة - وسط البلد',
        'destination_address': 'القاهرة - مصر الجديدة',
        'vehicle_type': 'سيدان',
        'distance': 12.5,
        'fare': 85,
        'status': 'completed',
        'created_at': '2024-09-06 08:30:00',
        'completed_at': '2024-09-06 09:15:00'
    },
    {
        'id': 2,
        'passenger_name': 'عمر حسن',
        'passenger_phone': '01444444444',
        'driver_name': 'محمد علي',
        'pickup_address': 'الجيزة - الدقي',
        'destination_address': 'القاهرة - مدينة نصر',
        'vehicle_type': 'سوزوكي',
        'distance': 18.2,
        'fare': 120,
        'status': 'in_progress',
        'created_at': '2024-09-06 10:00:00',
        'completed_at': None
    }
]

@admin_bp.route('/dashboard', methods=['GET'])
def get_admin_dashboard():
    """Get admin dashboard overview data"""
    try:
        # Calculate statistics
        total_drivers = len(mock_drivers)
        active_drivers = len([d for d in mock_drivers if d['status'] == 'active'])
        online_drivers = len([d for d in mock_drivers if d['is_online']])
        pending_drivers = len([d for d in mock_drivers if d['status'] == 'pending'])
        
        total_rides = len(mock_rides)
        completed_rides = len([r for r in mock_rides if r['status'] == 'completed'])
        active_rides = len([r for r in mock_rides if r['status'] == 'in_progress'])
        
        total_shipping = len(mock_shipping_requests)
        pending_shipping = len([s for s in mock_shipping_requests if s['status'] == 'pending'])
        active_shipping = len([s for s in mock_shipping_requests if s['status'] == 'in_progress'])
        
        total_revenue = sum([r['fare'] for r in mock_rides if r['status'] == 'completed'])
        pending_settlements = sum([d['pending_settlement'] for d in mock_drivers])
        
        # Recent activities
        recent_rides = sorted(mock_rides, key=lambda x: x['created_at'], reverse=True)[:5]
        recent_shipping = sorted(mock_shipping_requests, key=lambda x: x['created_at'], reverse=True)[:5]
        
        return jsonify({
            'success': True,
            'dashboard_stats': {
                'drivers': {
                    'total': total_drivers,
                    'active': active_drivers,
                    'online': online_drivers,
                    'pending': pending_drivers
                },
                'rides': {
                    'total': total_rides,
                    'completed': completed_rides,
                    'active': active_rides
                },
                'shipping': {
                    'total': total_shipping,
                    'pending': pending_shipping,
                    'active': active_shipping
                },
                'financial': {
                    'total_revenue': total_revenue,
                    'pending_settlements': pending_settlements
                }
            },
            'recent_activities': {
                'rides': recent_rides,
                'shipping': recent_shipping
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/drivers', methods=['GET'])
def get_drivers():
    """Get all drivers with filtering options"""
    try:
        status_filter = request.args.get('status', 'all')
        search = request.args.get('search', '').lower()
        
        filtered_drivers = mock_drivers
        
        # Apply status filter
        if status_filter != 'all':
            filtered_drivers = [d for d in filtered_drivers if d['status'] == status_filter]
        
        # Apply search filter
        if search:
            filtered_drivers = [d for d in filtered_drivers if 
                             search in d['name'].lower() or 
                             search in d['phone'] or 
                             search in d['vehicle_plate'].lower()]
        
        return jsonify({
            'success': True,
            'drivers': filtered_drivers,
            'total_count': len(filtered_drivers)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/drivers/<int:driver_id>/approve', methods=['POST'])
def approve_driver(driver_id):
    """Approve a pending driver"""
    try:
        driver = next((d for d in mock_drivers if d['id'] == driver_id), None)
        if not driver:
            return jsonify({'success': False, 'error': 'السائق غير موجود'}), 404
        
        if driver['status'] != 'pending':
            return jsonify({'success': False, 'error': 'السائق معتمد بالفعل'}), 400
        
        driver['status'] = 'active'
        
        return jsonify({
            'success': True,
            'message': 'تم اعتماد السائق بنجاح'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/drivers/<int:driver_id>/suspend', methods=['POST'])
def suspend_driver(driver_id):
    """Suspend a driver"""
    try:
        driver = next((d for d in mock_drivers if d['id'] == driver_id), None)
        if not driver:
            return jsonify({'success': False, 'error': 'السائق غير موجود'}), 404
        
        driver['status'] = 'suspended'
        driver['is_online'] = False
        
        return jsonify({
            'success': True,
            'message': 'تم إيقاف السائق بنجاح'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/settlements', methods=['GET'])
def get_settlements():
    """Get driver settlements"""
    try:
        settlements = []
        for driver in mock_drivers:
            if driver['pending_settlement'] > 0:
                settlements.append({
                    'driver_id': driver['id'],
                    'driver_name': driver['name'],
                    'driver_phone': driver['phone'],
                    'pending_amount': driver['pending_settlement'],
                    'total_rides': driver['total_rides'],
                    'last_settlement': '2024-08-30'  # Mock date
                })
        
        return jsonify({
            'success': True,
            'settlements': settlements,
            'total_pending': sum([s['pending_amount'] for s in settlements])
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/settlements/<int:driver_id>/process', methods=['POST'])
def process_settlement(driver_id):
    """Process driver settlement"""
    try:
        driver = next((d for d in mock_drivers if d['id'] == driver_id), None)
        if not driver:
            return jsonify({'success': False, 'error': 'السائق غير موجود'}), 404
        
        amount = driver['pending_settlement']
        driver['pending_settlement'] = 0
        
        return jsonify({
            'success': True,
            'message': f'تم تسوية مبلغ {amount} جنيه للسائق {driver["name"]}'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/shipping', methods=['GET'])
def get_shipping_requests():
    """Get all shipping requests"""
    try:
        status_filter = request.args.get('status', 'all')
        type_filter = request.args.get('type', 'all')
        
        filtered_requests = mock_shipping_requests
        
        # Apply status filter
        if status_filter != 'all':
            filtered_requests = [s for s in filtered_requests if s['status'] == status_filter]
        
        # Apply type filter
        if type_filter != 'all':
            filtered_requests = [s for s in filtered_requests if s['type'] == type_filter]
        
        return jsonify({
            'success': True,
            'shipping_requests': filtered_requests,
            'total_count': len(filtered_requests)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/shipping/<int:request_id>/assign', methods=['POST'])
def assign_shipping_request(request_id):
    """Assign shipping request to a shipping company"""
    try:
        data = request.get_json()
        company_name = data.get('company_name')
        
        shipping_request = next((s for s in mock_shipping_requests if s['id'] == request_id), None)
        if not shipping_request:
            return jsonify({'success': False, 'error': 'طلب الشحن غير موجود'}), 404
        
        shipping_request['status'] = 'assigned'
        shipping_request['assigned_company'] = company_name
        
        return jsonify({
            'success': True,
            'message': f'تم تعيين الطلب لشركة {company_name}'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/rides', methods=['GET'])
def get_rides():
    """Get all rides with filtering"""
    try:
        status_filter = request.args.get('status', 'all')
        date_filter = request.args.get('date', 'all')
        
        filtered_rides = mock_rides
        
        # Apply status filter
        if status_filter != 'all':
            filtered_rides = [r for r in filtered_rides if r['status'] == status_filter]
        
        # Apply date filter (simplified)
        if date_filter == 'today':
            today = datetime.now().strftime('%Y-%m-%d')
            filtered_rides = [r for r in filtered_rides if r['created_at'].startswith(today)]
        
        return jsonify({
            'success': True,
            'rides': filtered_rides,
            'total_count': len(filtered_rides)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/analytics', methods=['GET'])
def get_analytics():
    """Get analytics data"""
    try:
        # Mock analytics data
        daily_rides = [
            {'date': '2024-09-01', 'rides': 45, 'revenue': 3200},
            {'date': '2024-09-02', 'rides': 52, 'revenue': 3750},
            {'date': '2024-09-03', 'rides': 38, 'revenue': 2890},
            {'date': '2024-09-04', 'rides': 61, 'revenue': 4320},
            {'date': '2024-09-05', 'rides': 47, 'revenue': 3450},
            {'date': '2024-09-06', 'rides': 29, 'revenue': 2100}
        ]
        
        vehicle_distribution = [
            {'type': 'سيدان', 'count': 45, 'percentage': 52.3},
            {'type': 'SUV', 'count': 23, 'percentage': 26.7},
            {'type': 'سوزوكي', 'count': 12, 'percentage': 14.0},
            {'type': 'تويوتا هاي ايس', 'count': 4, 'percentage': 4.7},
            {'type': 'ميكروباص', 'count': 2, 'percentage': 2.3}
        ]
        
        return jsonify({
            'success': True,
            'analytics': {
                'daily_performance': daily_rides,
                'vehicle_distribution': vehicle_distribution,
                'top_routes': [
                    {'route': 'القاهرة - الجيزة', 'count': 156},
                    {'route': 'مدينة نصر - التجمع', 'count': 89},
                    {'route': 'المعادي - المنيل', 'count': 67}
                ]
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

