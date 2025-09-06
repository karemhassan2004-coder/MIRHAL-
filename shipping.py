from flask import Blueprint, jsonify, request, session
from src.models.user import User, ShippingRequest, ShippingCompany, ShippingType, ShippingStatus, db
from datetime import datetime, timedelta

shipping_bp = Blueprint('shipping', __name__)

@shipping_bp.route('/request-local-shipping', methods=['POST'])
def request_local_shipping():
    """Create a local shipping request"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        data = request.json
        
        # Validate required fields for local shipping
        required_fields = [
            'client_phone', 'cargo_type', 'cargo_description', 'number_of_pieces',
            'total_weight', 'pickup_address', 'pickup_date', 'delivery_address', 'delivery_date'
        ]
        
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        # Parse dates
        try:
            pickup_date = datetime.strptime(data['pickup_date'], '%Y-%m-%d %H:%M')
            delivery_date = datetime.strptime(data['delivery_date'], '%Y-%m-%d %H:%M')
        except ValueError:
            return jsonify({'error': 'Invalid date format (YYYY-MM-DD HH:MM)'}), 400
        
        # Create shipping request
        shipping_request = ShippingRequest(
            client_id=session['user_id'],
            shipping_type=ShippingType.LOCAL,
            client_phone=data['client_phone'],
            client_whatsapp=data.get('client_whatsapp'),
            cargo_type=data['cargo_type'],
            cargo_description=data['cargo_description'],
            number_of_pieces=int(data['number_of_pieces']),
            total_weight=float(data['total_weight']),
            dimensions=data.get('dimensions'),
            is_fragile=data.get('is_fragile', False),
            cargo_value=float(data['cargo_value']) if data.get('cargo_value') else None,
            pickup_address=data['pickup_address'],
            pickup_date=pickup_date,
            needs_loading_workers=data.get('needs_loading_workers', False),
            delivery_address=data['delivery_address'],
            delivery_date=delivery_date,
            needs_unloading_workers=data.get('needs_unloading_workers', False),
            transport_method=data.get('transport_method'),
            is_urgent=data.get('is_urgent', False),
            special_notes=data.get('special_notes'),
            # Set deadline for quotes (24 hours from now)
            deadline=datetime.utcnow() + timedelta(hours=24)
        )
        
        db.session.add(shipping_request)
        db.session.commit()
        
        # TODO: Send email notifications to shipping companies
        
        return jsonify({
            'message': 'Local shipping request submitted successfully. You will receive quotes within 24 hours.',
            'request_id': shipping_request.id,
            'status': 'pending'
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@shipping_bp.route('/request-international-shipping', methods=['POST'])
def request_international_shipping():
    """Create an international shipping request"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        data = request.json
        
        # Validate required fields for international shipping
        required_fields = [
            'client_phone', 'cargo_type', 'cargo_description', 'number_of_pieces',
            'total_weight', 'pickup_address', 'pickup_date', 'delivery_address', 'delivery_date',
            'origin_country', 'destination_country', 'shipping_method', 'service_type'
        ]
        
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        # Validate shipping method
        if data['shipping_method'] not in ['sea', 'air', 'land']:
            return jsonify({'error': 'Invalid shipping method'}), 400
        
        # Validate service type
        valid_service_types = ['door_to_door', 'port_to_port', 'port_to_door', 'door_to_port']
        if data['service_type'] not in valid_service_types:
            return jsonify({'error': 'Invalid service type'}), 400
        
        # Parse dates
        try:
            pickup_date = datetime.strptime(data['pickup_date'], '%Y-%m-%d %H:%M')
            delivery_date = datetime.strptime(data['delivery_date'], '%Y-%m-%d %H:%M')
        except ValueError:
            return jsonify({'error': 'Invalid date format (YYYY-MM-DD HH:MM)'}), 400
        
        # Create international shipping request
        shipping_request = ShippingRequest(
            client_id=session['user_id'],
            shipping_type=ShippingType.INTERNATIONAL,
            client_phone=data['client_phone'],
            client_whatsapp=data.get('client_whatsapp'),
            cargo_type=data['cargo_type'],
            cargo_description=data['cargo_description'],
            number_of_pieces=int(data['number_of_pieces']),
            total_weight=float(data['total_weight']),
            dimensions=data.get('dimensions'),
            is_fragile=data.get('is_fragile', False),
            cargo_value=float(data['cargo_value']) if data.get('cargo_value') else None,
            pickup_address=data['pickup_address'],
            pickup_date=pickup_date,
            needs_loading_workers=data.get('needs_loading_workers', False),
            delivery_address=data['delivery_address'],
            delivery_date=delivery_date,
            needs_unloading_workers=data.get('needs_unloading_workers', False),
            transport_method=data.get('transport_method'),
            is_urgent=data.get('is_urgent', False),
            special_notes=data.get('special_notes'),
            # International specific fields
            hs_code=data.get('hs_code'),
            is_dangerous=data.get('is_dangerous', False),
            origin_country=data['origin_country'],
            destination_country=data['destination_country'],
            shipping_method=data['shipping_method'],
            service_type=data['service_type'],
            needs_customs_clearance=data.get('needs_customs_clearance', False),
            preferred_shipping_line=data.get('preferred_shipping_line'),
            # Set deadline for quotes (24 hours from now)
            deadline=datetime.utcnow() + timedelta(hours=24)
        )
        
        db.session.add(shipping_request)
        db.session.commit()
        
        # TODO: Send email notifications to international shipping companies
        
        return jsonify({
            'message': 'International shipping request submitted successfully. You will receive quotes within 24 hours.',
            'request_id': shipping_request.id,
            'status': 'pending'
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@shipping_bp.route('/my-shipping-requests', methods=['GET'])
def get_my_shipping_requests():
    """Get user's shipping request history"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    requests = ShippingRequest.query.filter_by(
        client_id=session['user_id']
    ).order_by(ShippingRequest.created_at.desc()).all()
    
    return jsonify([request.to_dict() for request in requests]), 200

@shipping_bp.route('/shipping-request/<int:request_id>', methods=['GET'])
def get_shipping_request(request_id):
    """Get detailed shipping request information"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    shipping_request = ShippingRequest.query.get_or_404(request_id)
    
    # Check if user owns this request
    if shipping_request.client_id != session['user_id']:
        return jsonify({'error': 'Unauthorized'}), 403
    
    return jsonify(shipping_request.to_dict()), 200

@shipping_bp.route('/cancel-shipping-request/<int:request_id>', methods=['POST'])
def cancel_shipping_request(request_id):
    """Cancel a shipping request"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        shipping_request = ShippingRequest.query.get_or_404(request_id)
        
        # Check if user owns this request
        if shipping_request.client_id != session['user_id']:
            return jsonify({'error': 'Unauthorized'}), 403
        
        if shipping_request.status not in [ShippingStatus.PENDING, ShippingStatus.QUOTED]:
            return jsonify({'error': 'Request cannot be cancelled at this stage'}), 400
        
        shipping_request.status = ShippingStatus.CANCELLED
        db.session.commit()
        
        return jsonify({
            'message': 'Shipping request cancelled successfully',
            'request_id': request_id
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# Admin routes for shipping management
@shipping_bp.route('/admin/pending-shipping-requests', methods=['GET'])
def get_pending_shipping_requests():
    """Get pending shipping requests (Admin only)"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    # Check if user is admin
    user = User.query.get(session['user_id'])
    if not user or user.user_type.value != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    
    # Get requests by type
    shipping_type = request.args.get('type', 'all')
    
    query = ShippingRequest.query.filter_by(status=ShippingStatus.PENDING)
    
    if shipping_type == 'local':
        query = query.filter_by(shipping_type=ShippingType.LOCAL)
    elif shipping_type == 'international':
        query = query.filter_by(shipping_type=ShippingType.INTERNATIONAL)
    
    requests = query.order_by(ShippingRequest.created_at.desc()).all()
    
    return jsonify([{
        'id': req.id,
        'client_name': req.client.full_name,
        'client_phone': req.client_phone,
        'shipping_type': req.shipping_type.value,
        'cargo_type': req.cargo_type,
        'cargo_description': req.cargo_description,
        'total_weight': req.total_weight,
        'pickup_address': req.pickup_address,
        'delivery_address': req.delivery_address,
        'created_at': req.created_at.isoformat(),
        'deadline': req.deadline.isoformat() if req.deadline else None
    } for req in requests]), 200

@shipping_bp.route('/admin/shipping-companies', methods=['GET'])
def get_shipping_companies():
    """Get list of shipping companies (Admin only)"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    # Check if user is admin
    user = User.query.get(session['user_id'])
    if not user or user.user_type.value != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    
    company_type = request.args.get('type', 'all')
    
    query = ShippingCompany.query.filter_by(is_active=True)
    
    if company_type == 'local':
        query = query.filter_by(company_type=ShippingType.LOCAL)
    elif company_type == 'international':
        query = query.filter_by(company_type=ShippingType.INTERNATIONAL)
    
    companies = query.all()
    
    return jsonify([{
        'id': company.id,
        'name': company.name,
        'contact_email': company.contact_email,
        'contact_phone': company.contact_phone,
        'company_type': company.company_type.value,
        'completed_shipments': company.completed_shipments,
        'rating': company.rating,
        'monthly_target': company.monthly_target
    } for company in companies]), 200

@shipping_bp.route('/admin/add-shipping-company', methods=['POST'])
def add_shipping_company():
    """Add a new shipping company (Admin only)"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    # Check if user is admin
    user = User.query.get(session['user_id'])
    if not user or user.user_type.value != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    
    try:
        data = request.json
        
        required_fields = ['name', 'contact_email', 'contact_phone', 'company_type']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        # Validate company type
        try:
            company_type = ShippingType(data['company_type'])
        except ValueError:
            return jsonify({'error': 'Invalid company type'}), 400
        
        company = ShippingCompany(
            name=data['name'],
            contact_email=data['contact_email'],
            contact_phone=data['contact_phone'],
            company_type=company_type,
            monthly_target=int(data.get('monthly_target', 0)),
            monthly_revenue_target=float(data.get('monthly_revenue_target', 0))
        )
        
        db.session.add(company)
        db.session.commit()
        
        return jsonify({
            'message': 'Shipping company added successfully',
            'company_id': company.id
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@shipping_bp.route('/admin/update-request-status/<int:request_id>', methods=['POST'])
def update_request_status(request_id):
    """Update shipping request status (Admin only)"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    # Check if user is admin
    user = User.query.get(session['user_id'])
    if not user or user.user_type.value != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    
    try:
        shipping_request = ShippingRequest.query.get_or_404(request_id)
        data = request.json
        
        status = data.get('status')
        if not status:
            return jsonify({'error': 'Status is required'}), 400
        
        try:
            new_status = ShippingStatus(status)
        except ValueError:
            return jsonify({'error': 'Invalid status'}), 400
        
        shipping_request.status = new_status
        
        # Update pricing if provided
        if 'quoted_price' in data:
            shipping_request.quoted_price = float(data['quoted_price'])
        
        if 'final_price' in data:
            shipping_request.final_price = float(data['final_price'])
        
        shipping_request.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Request status updated successfully',
            'request_id': request_id,
            'new_status': status
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@shipping_bp.route('/admin/set-request-deadline/<int:request_id>', methods=['POST'])
def set_request_deadline(request_id):
    """Set deadline for shipping request quotes (Admin only)"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    # Check if user is admin
    user = User.query.get(session['user_id'])
    if not user or user.user_type.value != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    
    try:
        shipping_request = ShippingRequest.query.get_or_404(request_id)
        data = request.json
        
        deadline_hours = int(data.get('deadline_hours', 24))
        if deadline_hours < 1 or deadline_hours > 168:  # Max 1 week
            return jsonify({'error': 'Deadline must be between 1 and 168 hours'}), 400
        
        shipping_request.deadline = datetime.utcnow() + timedelta(hours=deadline_hours)
        db.session.commit()
        
        return jsonify({
            'message': f'Deadline set to {deadline_hours} hours from now',
            'deadline': shipping_request.deadline.isoformat()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

