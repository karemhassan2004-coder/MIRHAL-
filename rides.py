from flask import Blueprint, jsonify, request, session
from src.models.user import User, Driver, RideRequest, RideStatus, VehicleType, db
from datetime import datetime
from sqlalchemy import and_, or_

rides_bp = Blueprint('rides', __name__)

def calculate_distance_price(pickup_lat, pickup_lng, dest_lat, dest_lng):
    """
    Calculate estimated price based on distance
    This is a simplified calculation - in production, use a proper routing service
    """
    import math
    
    # Haversine formula for distance calculation
    R = 6371  # Earth's radius in kilometers
    
    lat1, lon1, lat2, lon2 = map(math.radians, [pickup_lat, pickup_lng, dest_lat, dest_lng])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    distance = R * c
    
    # Base price calculation (adjust rates as needed)
    base_price = 20  # Minimum price in EGP
    price_per_km = 3  # EGP per kilometer
    
    estimated_price = base_price + (distance * price_per_km)
    return max(base_price, round(estimated_price, 2))

@rides_bp.route('/request-ride', methods=['POST'])
def request_ride():
    """Create a new ride request"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        data = request.json
        
        # Validate required fields
        required_fields = [
            'vehicle_type', 'pickup_address', 'pickup_latitude', 'pickup_longitude',
            'destination_address', 'destination_latitude', 'destination_longitude'
        ]
        
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        # Validate vehicle type
        try:
            vehicle_type = VehicleType(data['vehicle_type'])
        except ValueError:
            return jsonify({'error': 'Invalid vehicle type'}), 400
        
        # Calculate suggested price
        suggested_price = calculate_distance_price(
            data['pickup_latitude'], data['pickup_longitude'],
            data['destination_latitude'], data['destination_longitude']
        )
        
        # Allow user to adjust price if provided
        if 'suggested_price' in data:
            user_price = float(data['suggested_price'])
            # Ensure minimum price
            suggested_price = max(20, user_price)
        
        # Create ride request
        ride_request = RideRequest(
            passenger_id=session['user_id'],
            vehicle_type=vehicle_type,
            pickup_address=data['pickup_address'],
            pickup_latitude=data['pickup_latitude'],
            pickup_longitude=data['pickup_longitude'],
            destination_address=data['destination_address'],
            destination_latitude=data['destination_latitude'],
            destination_longitude=data['destination_longitude'],
            suggested_price=suggested_price
        )
        
        db.session.add(ride_request)
        db.session.commit()
        
        # TODO: Send real-time notification to available drivers
        
        return jsonify({
            'message': 'Ride request created successfully',
            'ride_request': ride_request.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@rides_bp.route('/available-rides', methods=['GET'])
def get_available_rides():
    """Get available ride requests for drivers"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    # Check if user is a driver
    driver = Driver.query.filter_by(user_id=session['user_id']).first()
    if not driver:
        return jsonify({'error': 'Driver profile not found'}), 404
    
    if not driver.is_approved or not driver.is_active:
        return jsonify({'error': 'Driver not approved or not active'}), 403
    
    # Get pending ride requests for this driver's vehicle type
    rides = RideRequest.query.filter_by(
        vehicle_type=driver.vehicle_type,
        status=RideStatus.PENDING
    ).order_by(RideRequest.requested_at.desc()).all()
    
    return jsonify([ride.to_dict() for ride in rides]), 200

@rides_bp.route('/accept-ride/<int:ride_id>', methods=['POST'])
def accept_ride(ride_id):
    """Driver accepts a ride request"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        # Check if user is a driver
        driver = Driver.query.filter_by(user_id=session['user_id']).first()
        if not driver:
            return jsonify({'error': 'Driver profile not found'}), 404
        
        if not driver.is_approved or not driver.is_active:
            return jsonify({'error': 'Driver not approved or not active'}), 403
        
        # Get ride request
        ride = RideRequest.query.get_or_404(ride_id)
        
        if ride.status != RideStatus.PENDING:
            return jsonify({'error': 'Ride is no longer available'}), 400
        
        if ride.vehicle_type != driver.vehicle_type:
            return jsonify({'error': 'Vehicle type mismatch'}), 400
        
        # Accept the ride
        ride.driver_id = driver.id
        ride.status = RideStatus.ACCEPTED
        ride.accepted_at = datetime.utcnow()
        
        # Set final price (driver can negotiate)
        data = request.json
        if data and 'final_price' in data:
            final_price = float(data['final_price'])
            ride.final_price = max(20, final_price)  # Ensure minimum price
        else:
            ride.final_price = ride.suggested_price
        
        db.session.commit()
        
        # TODO: Send notification to passenger
        
        return jsonify({
            'message': 'Ride accepted successfully',
            'ride': ride.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@rides_bp.route('/start-ride/<int:ride_id>', methods=['POST'])
def start_ride(ride_id):
    """Driver starts the ride"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        driver = Driver.query.filter_by(user_id=session['user_id']).first()
        if not driver:
            return jsonify({'error': 'Driver profile not found'}), 404
        
        ride = RideRequest.query.get_or_404(ride_id)
        
        if ride.driver_id != driver.id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        if ride.status != RideStatus.ACCEPTED:
            return jsonify({'error': 'Ride cannot be started'}), 400
        
        ride.status = RideStatus.IN_PROGRESS
        ride.started_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({
            'message': 'Ride started successfully',
            'ride': ride.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@rides_bp.route('/complete-ride/<int:ride_id>', methods=['POST'])
def complete_ride(ride_id):
    """Complete a ride and handle payment"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        driver = Driver.query.filter_by(user_id=session['user_id']).first()
        if not driver:
            return jsonify({'error': 'Driver profile not found'}), 404
        
        ride = RideRequest.query.get_or_404(ride_id)
        
        if ride.driver_id != driver.id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        if ride.status != RideStatus.IN_PROGRESS:
            return jsonify({'error': 'Ride is not in progress'}), 400
        
        # Complete the ride
        ride.status = RideStatus.COMPLETED
        ride.completed_at = datetime.utcnow()
        
        # Calculate commission (15% total: 10% profit, 2.5% insurance, 2.5% bonus)
        commission_rate = 0.15
        commission = ride.final_price * commission_rate
        driver_earnings = ride.final_price - commission
        
        # Update driver stats
        driver.total_rides += 1
        driver.pending_settlement += driver_earnings
        driver.points += 10  # Base points for completing a ride
        
        db.session.commit()
        
        return jsonify({
            'message': 'Ride completed successfully',
            'ride': ride.to_dict(),
            'earnings': driver_earnings,
            'commission': commission
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@rides_bp.route('/rate-ride/<int:ride_id>', methods=['POST'])
def rate_ride(ride_id):
    """Rate a completed ride"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        data = request.json
        rating = data.get('rating')
        comment = data.get('comment', '')
        
        if not rating or rating < 1 or rating > 5:
            return jsonify({'error': 'Rating must be between 1 and 5'}), 400
        
        ride = RideRequest.query.get_or_404(ride_id)
        
        if ride.status != RideStatus.COMPLETED:
            return jsonify({'error': 'Ride is not completed'}), 400
        
        user_id = session['user_id']
        
        # Check if user is passenger or driver
        if ride.passenger_id == user_id:
            # Passenger rating driver
            if ride.passenger_rating is not None:
                return jsonify({'error': 'You have already rated this ride'}), 400
            
            ride.passenger_rating = rating
            ride.passenger_comment = comment
            
            # Update driver's overall rating
            driver = Driver.query.get(ride.driver_id)
            if driver:
                # Calculate new average rating
                all_ratings = db.session.query(RideRequest.passenger_rating).filter(
                    and_(RideRequest.driver_id == driver.id, 
                         RideRequest.passenger_rating.isnot(None))
                ).all()
                
                total_ratings = len(all_ratings)
                if total_ratings > 0:
                    avg_rating = sum(r[0] for r in all_ratings) / total_ratings
                    driver.rating = round(avg_rating, 2)
                    
                    # Award/deduct points based on rating
                    if rating >= 3:
                        driver.points += 5  # Bonus points for good rating
                    else:
                        driver.points = max(0, driver.points - 10)  # Penalty for bad rating
        
        elif ride.driver_id:
            # Driver rating passenger
            driver = Driver.query.filter_by(user_id=user_id).first()
            if not driver or driver.id != ride.driver_id:
                return jsonify({'error': 'Unauthorized'}), 403
            
            if ride.driver_rating is not None:
                return jsonify({'error': 'You have already rated this ride'}), 400
            
            ride.driver_rating = rating
            ride.driver_comment = comment
        
        else:
            return jsonify({'error': 'Unauthorized'}), 403
        
        db.session.commit()
        
        return jsonify({
            'message': 'Rating submitted successfully',
            'ride': ride.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@rides_bp.route('/my-rides', methods=['GET'])
def get_my_rides():
    """Get user's ride history"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    user_id = session['user_id']
    
    # Check if user is a driver
    driver = Driver.query.filter_by(user_id=user_id).first()
    
    if driver:
        # Get rides as driver
        rides = RideRequest.query.filter_by(driver_id=driver.id).order_by(
            RideRequest.requested_at.desc()
        ).all()
    else:
        # Get rides as passenger
        rides = RideRequest.query.filter_by(passenger_id=user_id).order_by(
            RideRequest.requested_at.desc()
        ).all()
    
    return jsonify([ride.to_dict() for ride in rides]), 200

@rides_bp.route('/cancel-ride/<int:ride_id>', methods=['POST'])
def cancel_ride(ride_id):
    """Cancel a ride request"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        ride = RideRequest.query.get_or_404(ride_id)
        user_id = session['user_id']
        
        # Check authorization
        driver = Driver.query.filter_by(user_id=user_id).first()
        is_passenger = ride.passenger_id == user_id
        is_driver = driver and ride.driver_id == driver.id
        
        if not (is_passenger or is_driver):
            return jsonify({'error': 'Unauthorized'}), 403
        
        if ride.status in [RideStatus.COMPLETED, RideStatus.CANCELLED]:
            return jsonify({'error': 'Ride cannot be cancelled'}), 400
        
        ride.status = RideStatus.CANCELLED
        
        # Penalty for driver cancellation
        if is_driver and driver:
            driver.points = max(0, driver.points - 15)  # Penalty for cancellation
        
        db.session.commit()
        
        return jsonify({
            'message': 'Ride cancelled successfully',
            'ride': ride.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

