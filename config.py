# Database configuration
DATABASE_URL = 'postgresql://ttsnew_user:nUyGeUiwnKKzSrV07yhQEEgg5BVqTNwy@dpg-d38spebe5dus73ael5fg-a.oregon-postgres.render.com/ttsnew'
SECRET_KEY = 'dev-pronunciation-app-secret-key-2025'

# Flask configuration
FLASK_APP = 'webapp.py'
FLASK_ENV = 'development'

# SQLAlchemy configuration
SQLALCHEMY_DATABASE_URI = DATABASE_URL
SQLALCHEMY_TRACK_MODIFICATIONS = False

# Security
WTF_CSRF_SECRET_KEY = 'wtf-csrf-secret-key-change-in-production'
