import os
import sys
# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, send_from_directory
from flask_cors import CORS
from src.models.user import db
from src.routes.auth import auth_bp
from src.routes.rides import rides_bp
from src.routes.drivers import drivers_bp
from src.routes.shipping import shipping_bp
from src.routes.driver_dashboard import driver_dashboard_bp
from src.routes.admin import admin_bp

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
app.config['SECRET_KEY'] = 'mirhal_go_secret_key_2024'

# Enable CORS for all routes
CORS(app, supports_credentials=True)

# Register blueprints
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(rides_bp, url_prefix='/api/rides')
app.register_blueprint(drivers_bp, url_prefix='/api/drivers')
app.register_blueprint(shipping_bp, url_prefix='/api/shipping')
app.register_blueprint(driver_dashboard_bp)
app.register_blueprint(admin_bp, url_prefix='/api/admin')

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(os.path.dirname(__file__), 'database', 'app.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# Create database tables
with app.app_context():
    db.create_all()

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    static_folder_path = app.static_folder
    if static_folder_path is None:
        return "Static folder not configured", 404

    if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
        return send_from_directory(static_folder_path, path)
    else:
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return {'status': 'healthy', 'message': 'Mirhal Go API is running'}, 200

@app.route('/api/vehicle-types', methods=['GET'])
def get_vehicle_types():
    """Get available vehicle types"""
    from src.models.user import VehicleType
    return {
        'vehicle_types': [
            {'value': 'sedan', 'label_ar': 'سيارة ملاكي', 'label_en': 'Sedan'},
            {'value': 'microbus', 'label_ar': 'ميكروباص', 'label_en': 'Microbus'},
            {'value': 'high_roof', 'label_ar': 'سقف عالي', 'label_en': 'High Roof'},
            {'value': 'suzuki', 'label_ar': 'سوزوكي', 'label_en': 'Suzuki'},
            {'value': 'toyota_hiace', 'label_ar': 'تويوتا هاي ايس', 'label_en': 'Toyota Hiace'},
            {'value': 'taxi', 'label_ar': 'تاكسي', 'label_en': 'Taxi'},
            {'value': 'scooter', 'label_ar': 'سكوتر', 'label_en': 'Scooter'}
        ]
    }, 200

@app.route('/api/governorates', methods=['GET'])
def get_governorates():
    """Get list of Egyptian governorates"""
    governorates = [
        'القاهرة', 'الجيزة', 'الإسكندرية', 'الدقهلية', 'البحر الأحمر', 'البحيرة',
        'الفيوم', 'الغربية', 'الإسماعيلية', 'المنوفية', 'المنيا', 'القليوبية',
        'الوادي الجديد', 'السويس', 'أسوان', 'أسيوط', 'بني سويف', 'بورسعيد',
        'دمياط', 'الشرقية', 'جنوب سيناء', 'كفر الشيخ', 'مطروح', 'الأقصر',
        'قنا', 'شمال سيناء', 'سوهاج'
    ]
    return {'governorates': governorates}, 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

