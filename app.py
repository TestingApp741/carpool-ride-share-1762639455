from flask import Flask, jsonify, send_from_directory, request
from pathlib import Path
import os
import sys
import argparse
import random
import socket
import logging

# Load environment variables from .env if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Import blueprints for modular route organization
from landing import landing_bp
from user_dashboard import user_dashboard_bp
from ride_details import ride_details_bp
from settings import settings_bp
from admin_dashboard import admin_dashboard_bp

# Import authentication middleware
from auth.middleware import auth_middleware

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Register blueprints
app.register_blueprint(landing_bp)
app.register_blueprint(user_dashboard_bp, url_prefix='/dashboard')
app.register_blueprint(ride_details_bp, url_prefix='/rides')
app.register_blueprint(settings_bp, url_prefix='/settings')
app.register_blueprint(admin_dashboard_bp, url_prefix='/admin')

# Apply authentication middleware globally except for landing and health endpoints
@app.before_request
def before_request():
    # Allow unauthenticated access to landing page and health check
    if request.endpoint in ('landing.index', 'health_status'):
        return
    # Run authentication middleware
    auth_response = auth_middleware(request)
    if auth_response is not None:
        return auth_response  # Middleware returns a response if auth fails

# Serve the generated smoke-test HTML at root
@app.route('/')
def root():
    base_dir = Path(__file__).resolve().parent
    try:
        return send_from_directory(base_dir, 'test_index.html')
    except Exception as e:
        logger.error(f"Failed to serve test_index.html: {e}")
        return "Landing page not found", 404

# Health/status endpoint for automated checks
@app.route('/api/health')
def health_status():
    return jsonify({"status": "ok"})

# Configure JSON responses to ensure consistent content type and charset
@app.after_request
def after_request(response):
    if response.content_type == 'application/json':
        response.headers['Content-Type'] = 'application/json; charset=utf-8'
    return response

def find_free_port():
    """Find a free port on localhost."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        return s.getsockname()[1]

def parse_cli_args():
    parser = argparse.ArgumentParser(description="Run the carpool Flask server.")
    parser.add_argument('--host', type=str, default='0.0.0.0', help='Host to bind the server to')
    parser.add_argument('--port', type=int, help='Port to bind the server to')
    args = parser.parse_args()
    return args.host, args.port

if __name__ == "__main__":
    host, port = parse_cli_args()

    # Environment variable overrides
    env_port = os.getenv('PREVIEW_SERVER_PORT') or os.getenv('PORT')
    if port is None:
        if env_port and env_port.isdigit():
            port = int(env_port)
        else:
            port = find_free_port()

    logger.info(f"Starting server on {host}:{port}")
    # Run with debug=False to avoid multiprocessing semaphore leaks
    app.run(host=host, port=port, debug=False)