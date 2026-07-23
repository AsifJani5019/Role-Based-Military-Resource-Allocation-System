import os
import logging
from flask import Flask
from flask_login import LoginManager
from werkzeug.middleware.proxy_fix import ProxyFix

logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
# --- CONFIGURATION ---
session_secret = os.environ.get('SESSION_SECRET')
if not session_secret:
    # Use a fallback for local development if not set
    app.secret_key = 'super_secret_fallback_key' 
else:
    app.secret_key = session_secret

app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

app.config['UPLOAD_FOLDER'] = 'uploads/encrypted'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'info'

from database import get_user_by_id, get_unread_notification_count
from flask_login import current_user

@login_manager.user_loader
def load_user(user_id):
    return get_user_by_id(user_id)

@app.context_processor
def inject_notification_count():
    if current_user.is_authenticated:
        return {'notification_count': get_unread_notification_count(current_user.id)}
    return {'notification_count': 0}
