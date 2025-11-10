import os
import sys
import argparse
import logging
import random
import socket
from pathlib import Path
from flask import Flask, jsonify, send_from_directory, request, Blueprint, current_app
from werkzeug.exceptions import HTTPException

# Load environment variables from .env if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)
logger = logging.getLogger(__name__)

def find_free_port():
    """Find a free port on localhost."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        return s.getsockname()[1]

def create_app():
    app = Flask(__name__)

    # Security: Load secret keys from environment variables
    app.config['OPENAI_API_KEY'] = os.getenv('OPENAI_API_KEY')
    if not app.config['OPENAI_API_KEY']:
        logger.warning("OPENAI_API_KEY environment variable is not set. Some features may not work.")

    # Register blueprints for modular route handling
    # Blueprints would be imported from their respective modules
    # For demonstration, we define minimal blueprints inline

    # Landing page blueprint
    landing_bp = Blueprint('landing', __name__)

    @landing_bp.route('/')
    def landing_page():
        # Serve the smoke-test HTML file from the current directory
        base_dir = Path(__file__).resolve().parent
        try:
            return send_from_directory(base_dir, 'test_index.html')
        except Exception as e:
            logger.error(f"Failed to serve landing page: {e}")
            return "Landing page not found", 404

    app.register_blueprint(landing_bp)

    # Dashboard blueprint
    dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

    @dashboard_bp.route('/')
    def dashboard_home():
        # Placeholder for dashboard home logic
        return jsonify({"message": "Dashboard home - user-specific data would be here."})

    app.register_blueprint(dashboard_bp)

    # Ride details blueprint
    ride_bp = Blueprint('ride', __name__, url_prefix='/ride')

    @ride_bp.route('/<ride_id>')
    def ride_details(ride_id):
        # Representative business logic: fetch ride details by ride_id
        # Here we simulate a ride lookup
        # In production, this would query a database
        sample_ride = {
            "ride_id": ride_id,
            "origin": "City A",
            "destination": "City B",
            "date": "2024-07-01",
            "time": "09:00",
            "available_seats": 3,
            "price": 15.0,
            "driver": {
                "name": "Alice",
                "vehicle": "Toyota Prius"
            }
        }
        return jsonify(sample_ride)

    app.register_blueprint(ride_bp)

    # Settings blueprint
    settings_bp = Blueprint('settings', __name__, url_prefix='/settings')

    @settings_bp.route('/profile', methods=['GET', 'POST'])
    def user_profile():
        # Simulate user profile retrieval and update
        if request.method == 'GET':
            # Return a sample user profile
            profile = {
                "name": "John Doe",
                "email": "john.doe@example.com",
                "photo_url": None,
                "contact_number": "+1234567890",
                "vehicle_details": {
                    "make": "Honda",
                    "model": "Civic",
                    "year": 2018
                }
            }
            return jsonify(profile)
        elif request.method == 'POST':
            # Accept JSON payload to update profile
            data = request.get_json(silent=True)
            if not data:
                return jsonify({"error": "Invalid JSON payload"}), 400
            # Here, validate and update profile in DB (simulated)
            # Return updated profile as confirmation
            updated_profile = data
            return jsonify({"message": "Profile updated successfully", "profile": updated_profile})

    app.register_blueprint(settings_bp)

    # Core backend routes

    # Authentication blueprint
    auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

    @auth_bp.route('/register', methods=['POST'])
    def register():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "Missing JSON payload"}), 400
        email = data.get('email')
        password = data.get('password')
        if not email or not password:
            return jsonify({"error": "Email and password are required"}), 400
        # Simulate user registration logic
        # In production, hash password, store user in DB, handle duplicates
        logger.info(f"Registering user: {email}")
        return jsonify({"message": "User registered successfully"}), 201

    @auth_bp.route('/login', methods=['POST'])
    def login():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "Missing JSON payload"}), 400
        email = data.get('email')
        password = data.get('password')
        if not email or not password:
            return jsonify({"error": "Email and password are required"}), 400
        # Simulate authentication logic
        # In production, verify password hash, generate session/token
        logger.info(f"User login attempt: {email}")
        # For demonstration, accept any credentials
        return jsonify({"message": "Login successful", "token": "fake-jwt-token"}), 200

    app.register_blueprint(auth_bp)

    # Ride management blueprint
    rides_mgmt_bp = Blueprint('rides_mgmt', __name__, url_prefix='/api/rides')

    @rides_mgmt_bp.route('/create', methods=['POST'])
    def create_ride():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "Missing JSON payload"}), 400
        required_fields = ['origin', 'destination', 'date', 'time', 'available_seats']
        missing = [f for f in required_fields if f not in data]
        if missing:
            return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400
        # Simulate ride creation logic
        ride_id = str(random.randint(1000, 9999))
        logger.info(f"Created ride {ride_id} from {data['origin']} to {data['destination']}")
        return jsonify({"message": "Ride created successfully", "ride_id": ride_id}), 201

    @rides_mgmt_bp.route('/search', methods=['GET'])
    def search_rides():
        origin = request.args.get('origin')
        destination = request.args.get('destination')
        date = request.args.get('date')
        # Simulate search logic with dummy data
        sample_rides = [
            {
                "ride_id": "1234",
                "origin": origin or "City A",
                "destination": destination or "City B",
                "date": date or "2024-07-01",
                "time": "09:00",
                "available_seats": 2,
                "price": 10.0,
                "driver": {"name": "Bob"}
            }
        ]
        return jsonify({"rides": sample_rides})

    app.register_blueprint(rides_mgmt_bp)

    # Admin panel blueprint
    admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

    @admin_bp.route('/dashboard')
    def admin_dashboard():
        # Simulate admin dashboard data
        data = {
            "total_users": 1500,
            "active_rides": 120,
            "reports": 5
        }
        return jsonify(data)

    app.register_blueprint(admin_bp)

    # Health check endpoint
    @app.route('/api/health')
    def health_check():
        return jsonify({"status": "ok"})

    # Global error handler for HTTP exceptions
    @app.errorhandler(HTTPException)
    def handle_http_exception(e):
        response = e.get_response()
        response.data = jsonify({
            "error": e.name,
            "description": e.description,
            "code": e.code
        }).data
        response.content_type = "application/json"
        return response

    # Global error handler for uncaught exceptions
    @app.errorhandler(Exception)
    def handle_exception(e):
        logger.error(f"Unhandled exception: {e}", exc_info=True)
        return jsonify({"error": "Internal Server Error"}), 500

    # Configure JSON responses to ensure consistent formatting
    app.config['JSON_SORT_KEYS'] = False
    app.config['JSONIFY_PRETTYPRINT_REGULAR'] = False

    return app


app = create_app()


def parse_cli_args():
    parser = argparse.ArgumentParser(description="Run the carpool Flask server.")
    parser.add_argument('--host', type=str, default='0.0.0.0', help='Host to listen on (default: 0.0.0.0)')
    parser.add_argument('--port', type=int, help='Port to listen on (default: env PREVIEW_SERVER_PORT or PORT or random)')
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_cli_args()

    host = args.host

    # Determine port precedence: CLI arg > PREVIEW_SERVER_PORT > PORT > random free port
    port_env_vars = ['PREVIEW_SERVER_PORT', 'PORT']
    port = args.port
    if port is None:
        for env_var in port_env_vars:
            val = os.getenv(env_var)
            if val and val.isdigit():
                port = int(val)
                break
    if port is None:
        port = find_free_port()

    logger.info(f"Starting Flask app on {host}:{port} (debug=False)")
    # Critical: debug=False to avoid multiprocessing semaphore leaks
    app.run(host=host, port=port, debug=False)