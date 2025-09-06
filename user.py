from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from enum import Enum as PyEnum

db = SQLAlchemy()

class UserType(PyEnum):
    PASSENGER = "passenger"
    DRIVER = "driver"
    ADMIN = "admin"

class VehicleType(PyEnum):
    SEDAN = "sedan"
    MICROBUS = "microbus"
    HIGH_ROOF = "high_roof"
    SUZUKI = "suzuki"
    TOYOTA_HIACE = "toyota_hiace"
    TAXI = "taxi"
    SCOOTER = "scooter"

class RideStatus(PyEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class ShippingType(PyEnum):
    LOCAL = "local"
    INTERNATIONAL = "international"

class ShippingStatus(PyEnum):
    PENDING = "pending"
    QUOTED = "quoted"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(200), nullable=False)
    phone_number = db.Column(db.String(20), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    user_type = db.Column(db.Enum(UserType), nullable=False, default=UserType.PASSENGER)
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    driver_profile = db.relationship('Driver', backref='user', uselist=False, cascade='all, delete-orphan')
    ride_requests = db.relationship('RideRequest', backref='passenger', lazy=True, cascade='all, delete-orphan')
    shipping_requests = db.relationship('ShippingRequest', backref='client', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<User {self.full_name}>'

    def to_dict(self):
        return {
            'id': self.id,
            'full_name': self.full_name,
            'phone_number': self.phone_number,
            'user_type': self.user_type.value,
            'is_verified': self.is_verified,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

class Driver(db.Model):
    __tablename__ = 'drivers'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    vehicle_type = db.Column(db.Enum(VehicleType), nullable=False)
    governorate = db.Column(db.String(100), nullable=False)
    national_id = db.Column(db.String(20), unique=True, nullable=False)
    license_number = db.Column(db.String(50), nullable=False)
    license_expiry = db.Column(db.Date, nullable=False)
    vehicle_license = db.Column(db.String(50), nullable=False)
    vehicle_plate_number = db.Column(db.String(20), nullable=False)
    
    # Emergency contact
    emergency_contact_name = db.Column(db.String(200), nullable=False)
    emergency_contact_phone = db.Column(db.String(20), nullable=False)
    emergency_contact_address = db.Column(db.Text, nullable=False)
    emergency_contact_national_id = db.Column(db.String(20), nullable=False)
    
    # Driver status and ratings
    is_approved = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=False)
    rating = db.Column(db.Float, default=0.0)
    total_rides = db.Column(db.Integer, default=0)
    points = db.Column(db.Integer, default=0)
    insurance_level = db.Column(db.String(20), default='bronze')  # bronze, silver, gold
    
    # Financial
    wallet_balance = db.Column(db.Float, default=0.0)
    pending_settlement = db.Column(db.Float, default=0.0)
    last_settlement_date = db.Column(db.DateTime)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    accepted_rides = db.relationship('RideRequest', backref='driver', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'vehicle_type': self.vehicle_type.value,
            'governorate': self.governorate,
            'is_approved': self.is_approved,
            'is_active': self.is_active,
            'rating': self.rating,
            'total_rides': self.total_rides,
            'points': self.points,
            'insurance_level': self.insurance_level,
            'wallet_balance': self.wallet_balance,
            'pending_settlement': self.pending_settlement
        }

class RideRequest(db.Model):
    __tablename__ = 'ride_requests'
    
    id = db.Column(db.Integer, primary_key=True)
    passenger_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey('drivers.id'), nullable=True)
    vehicle_type = db.Column(db.Enum(VehicleType), nullable=False)
    
    # Location details
    pickup_address = db.Column(db.Text, nullable=False)
    pickup_latitude = db.Column(db.Float, nullable=False)
    pickup_longitude = db.Column(db.Float, nullable=False)
    destination_address = db.Column(db.Text, nullable=False)
    destination_latitude = db.Column(db.Float, nullable=False)
    destination_longitude = db.Column(db.Float, nullable=False)
    
    # Pricing
    suggested_price = db.Column(db.Float, nullable=False)
    final_price = db.Column(db.Float, nullable=True)
    
    # Status and timing
    status = db.Column(db.Enum(RideStatus), default=RideStatus.PENDING)
    requested_at = db.Column(db.DateTime, default=datetime.utcnow)
    accepted_at = db.Column(db.DateTime, nullable=True)
    started_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    
    # Rating and feedback
    passenger_rating = db.Column(db.Integer, nullable=True)  # 1-5 stars
    driver_rating = db.Column(db.Integer, nullable=True)     # 1-5 stars
    passenger_comment = db.Column(db.Text, nullable=True)
    driver_comment = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'passenger_id': self.passenger_id,
            'driver_id': self.driver_id,
            'vehicle_type': self.vehicle_type.value,
            'pickup_address': self.pickup_address,
            'pickup_latitude': self.pickup_latitude,
            'pickup_longitude': self.pickup_longitude,
            'destination_address': self.destination_address,
            'destination_latitude': self.destination_latitude,
            'destination_longitude': self.destination_longitude,
            'suggested_price': self.suggested_price,
            'final_price': self.final_price,
            'status': self.status.value,
            'requested_at': self.requested_at.isoformat(),
            'accepted_at': self.accepted_at.isoformat() if self.accepted_at else None,
            'passenger_rating': self.passenger_rating,
            'driver_rating': self.driver_rating
        }

class ShippingRequest(db.Model):
    __tablename__ = 'shipping_requests'
    
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    shipping_type = db.Column(db.Enum(ShippingType), nullable=False)
    
    # Client contact info
    client_phone = db.Column(db.String(20), nullable=False)
    client_whatsapp = db.Column(db.String(20), nullable=True)
    
    # Shipment details
    cargo_type = db.Column(db.String(100), nullable=False)
    cargo_description = db.Column(db.Text, nullable=False)
    number_of_pieces = db.Column(db.Integer, nullable=False)
    total_weight = db.Column(db.Float, nullable=False)
    dimensions = db.Column(db.String(100), nullable=True)  # Length x Width x Height
    is_fragile = db.Column(db.Boolean, default=False)
    cargo_value = db.Column(db.Float, nullable=True)
    
    # Pickup details
    pickup_address = db.Column(db.Text, nullable=False)
    pickup_date = db.Column(db.DateTime, nullable=False)
    needs_loading_workers = db.Column(db.Boolean, default=False)
    
    # Delivery details
    delivery_address = db.Column(db.Text, nullable=False)
    delivery_date = db.Column(db.DateTime, nullable=False)
    needs_unloading_workers = db.Column(db.Boolean, default=False)
    
    # Special requirements
    transport_method = db.Column(db.String(50), nullable=True)  # closed, open, refrigerated, etc.
    is_urgent = db.Column(db.Boolean, default=False)
    special_notes = db.Column(db.Text, nullable=True)
    
    # International shipping specific fields
    hs_code = db.Column(db.String(20), nullable=True)
    is_dangerous = db.Column(db.Boolean, default=False)
    origin_country = db.Column(db.String(100), nullable=True)
    destination_country = db.Column(db.String(100), nullable=True)
    shipping_method = db.Column(db.String(20), nullable=True)  # sea, air, land
    service_type = db.Column(db.String(50), nullable=True)  # door-to-door, port-to-port, etc.
    needs_customs_clearance = db.Column(db.Boolean, default=False)
    preferred_shipping_line = db.Column(db.String(100), nullable=True)
    
    # Status and pricing
    status = db.Column(db.Enum(ShippingStatus), default=ShippingStatus.PENDING)
    quoted_price = db.Column(db.Float, nullable=True)
    final_price = db.Column(db.Float, nullable=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deadline = db.Column(db.DateTime, nullable=True)  # Admin-set deadline for quotes

    def to_dict(self):
        return {
            'id': self.id,
            'client_id': self.client_id,
            'shipping_type': self.shipping_type.value,
            'cargo_type': self.cargo_type,
            'cargo_description': self.cargo_description,
            'number_of_pieces': self.number_of_pieces,
            'total_weight': self.total_weight,
            'pickup_address': self.pickup_address,
            'delivery_address': self.delivery_address,
            'status': self.status.value,
            'quoted_price': self.quoted_price,
            'final_price': self.final_price,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

class ShippingCompany(db.Model):
    __tablename__ = 'shipping_companies'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    contact_email = db.Column(db.String(120), nullable=False)
    contact_phone = db.Column(db.String(20), nullable=False)
    company_type = db.Column(db.Enum(ShippingType), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    
    # Performance metrics
    completed_shipments = db.Column(db.Integer, default=0)
    rating = db.Column(db.Float, default=0.0)
    monthly_target = db.Column(db.Integer, default=0)
    monthly_revenue_target = db.Column(db.Float, default=0.0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class OTPVerification(db.Model):
    __tablename__ = 'otp_verifications'
    
    id = db.Column(db.Integer, primary_key=True)
    phone_number = db.Column(db.String(20), nullable=False)
    otp_code = db.Column(db.String(6), nullable=False)
    is_used = db.Column(db.Boolean, default=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Settlement(db.Model):
    __tablename__ = 'settlements'
    
    id = db.Column(db.Integer, primary_key=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('drivers.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), nullable=False)  # instapay, bank_transfer
    payment_screenshot = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    processed_at = db.Column(db.DateTime, nullable=True)
    
    driver = db.relationship('Driver', backref='settlements')

