from flask import Blueprint

# Create blueprint
auth_bp = Blueprint('auth', __name__, template_folder='templates')

# Import routes so the blueprint knows about them
from . import routes
