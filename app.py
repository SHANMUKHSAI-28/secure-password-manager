"""
Secure Password Manager - Unified Flask + MongoDB Application
No Docker or Django required. Just run: python app.py
"""

import os
import base64
import secrets
import hashlib
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from pymongo import MongoClient
from bson import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend

# ─── Load Environment Variables ──────────────────────────────────────────────
load_dotenv()

# ─── Flask App Setup ────────────────────────────────────────────────────────
app = Flask(
    __name__,
    template_folder='frontend/templates',
    static_folder='frontend/static'
)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'change-this-secret-key-in-production')

# ─── MongoDB Connection ─────────────────────────────────────────────────────
MONGODB_URL = os.environ.get('MONGODB_URL', '')

# Validate the URL is set properly (not a placeholder)
if not MONGODB_URL or '<username>' in MONGODB_URL or '<password>' in MONGODB_URL or '<cluster>' in MONGODB_URL:
    print("\n" + "=" * 60)
    print("  WARNING: MONGODB_URL not configured in .env file!")
    print("  Please add your MongoDB Atlas connection string to .env")
    print("  Example: MONGODB_URL=mongodb+srv://user:pass@cluster.mongodb.net/")
    print("=" * 60 + "\n")
    MONGODB_URL = None

try:
    if MONGODB_URL:
        client = MongoClient(MONGODB_URL, serverSelectionTimeoutMS=5000)
        db = client.get_database('password_manager')
    else:
        client = None
        db = None
except Exception as e:
    print(f"\n  ERROR connecting to MongoDB: {e}\n")
    client = None
    db = None

# Collections (will be None if DB not connected)
if db is not None:
    users_col = db['users']
    credentials_col = db['credentials']
    audit_logs_col = db['audit_logs']
    auth_tokens_col = db['auth_tokens']

    # Create indexes for performance
    users_col.create_index('email', unique=True)
    users_col.create_index('username', unique=True)
    auth_tokens_col.create_index('key', unique=True)
    credentials_col.create_index('user_id')
    audit_logs_col.create_index([('timestamp', -1)])
else:
    users_col = credentials_col = audit_logs_col = auth_tokens_col = None


# ─── Encryption Utilities (AES-256-GCM) ─────────────────────────────────────
ENCRYPTION_KEY = os.environ.get('ENCRYPTION_KEY', app.config['SECRET_KEY'])


def _get_encryption_key():
    key = ENCRYPTION_KEY
    if isinstance(key, str):
        key = key.encode()
    if len(key) < 32:
        return key.ljust(32, b'0')
    return key[:32]


def encrypt_password(plaintext):
    """Encrypts a plaintext password using AES-256 GCM."""
    if not plaintext:
        return ""
    key = _get_encryption_key()
    iv = os.urandom(12)
    encryptor = Cipher(algorithms.AES(key), modes.GCM(iv), backend=default_backend()).encryptor()
    ciphertext = encryptor.update(plaintext.encode()) + encryptor.finalize()
    encrypted_data = iv + encryptor.tag + ciphertext
    return base64.b64encode(encrypted_data).decode('utf-8')


def decrypt_password(encrypted_data):
    """Decrypts a base64-encoded AES-256 GCM string back to plaintext."""
    if not encrypted_data:
        return ""
    try:
        data = base64.b64decode(encrypted_data)
        iv, tag, ciphertext = data[:12], data[12:28], data[28:]
        key = _get_encryption_key()
        decryptor = Cipher(algorithms.AES(key), modes.GCM(iv, tag), backend=default_backend()).decryptor()
        return (decryptor.update(ciphertext) + decryptor.finalize()).decode('utf-8')
    except Exception:
        return "[Decryption Error]"


# ─── Auth Helpers ────────────────────────────────────────────────────────────
def _generate_token():
    return secrets.token_hex(20)


def _get_user_from_token(token):
    token_doc = auth_tokens_col.find_one({'key': token})
    if token_doc:
        return users_col.find_one({'_id': token_doc['user_id']})
    return None


def _log_audit(user_doc, action, resource, details='', ip_address=None):
    audit_logs_col.insert_one({
        'user_id': user_doc['_id'] if user_doc else None,
        'username': user_doc['username'] if user_doc else 'unknown',
        'action': action,
        'resource': resource,
        'details': details,
        'ip_address': ip_address,
        'timestamp': datetime.utcnow()
    })


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_token' not in session:
            flash('Please login to access this page.', 'error')
            return redirect(url_for('home', _anchor='login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('user_role') != 'ADMIN':
            flash('Access denied. Admin privileges required.', 'error')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated


# ─── Page Routes ─────────────────────────────────────────────────────────────
@app.route('/')
def home():
    if 'user_token' in session:
        if session.get('user_role') == 'ADMIN':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('vault'))
    return render_template('dashboard.html')


@app.route('/vault')
@login_required
def vault():
    return render_template('vault.html', username=session.get('username'))


@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    # Fetch audit logs from MongoDB
    logs_cursor = audit_logs_col.find().sort('timestamp', -1).limit(100)
    logs = []
    for log in logs_cursor:
        logs.append({
            'timestamp': log.get('timestamp', '').strftime('%Y-%m-%d %H:%M:%S') if isinstance(log.get('timestamp'), datetime) else str(log.get('timestamp', '')),
            'username': log.get('username', 'unknown'),
            'action': log.get('action', ''),
            'resource': log.get('resource', ''),
            'ip_address': log.get('ip_address', ''),
        })

    # Get real stats
    total_users = users_col.count_documents({})
    total_credentials = credentials_col.count_documents({})

    return render_template('admin.html',
                           logs=logs,
                           username=session.get('username'),
                           total_users=total_users,
                           total_credentials=total_credentials)


# ─── Auth Routes ─────────────────────────────────────────────────────────────
@app.route('/auth/signup', methods=['POST'])
def signup():
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')

    if not username or not email or not password:
        flash('All fields are required.', 'error')
        return redirect(url_for('home'))

    # Check if user already exists
    if users_col.find_one({'$or': [{'email': email}, {'username': username}]}):
        flash('A user with that email or username already exists.', 'error')
        return redirect(url_for('home'))

    # Create user
    user_doc = {
        'username': username,
        'email': email,
        'password_hash': generate_password_hash(password),
        'role': 'USER',
        'security_pin': None,
        'created_at': datetime.utcnow()
    }
    users_col.insert_one(user_doc)

    flash('Account created successfully. Please login.', 'success')
    return redirect(url_for('home'))


@app.route('/auth/login', methods=['POST'])
def login():
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')

    if not email or not password:
        flash('Email and password are required.', 'error')
        return redirect(url_for('home'))

    user = users_col.find_one({'email': email})
    if not user or not check_password_hash(user['password_hash'], password):
        flash('Invalid email or password.', 'error')
        return redirect(url_for('home'))

    # Generate auth token
    token = _generate_token()
    auth_tokens_col.update_one(
        {'user_id': user['_id']},
        {'$set': {'key': token, 'user_id': user['_id']}},
        upsert=True
    )

    # Set session
    session['user_token'] = token
    session['access_token'] = token
    session['user_role'] = user.get('role', 'USER')
    session['username'] = user['username']
    session['user_id'] = str(user['_id'])

    _log_audit(user, 'LOGIN', 'System', 'User logged in successfully', request.remote_addr)

    flash(f'Welcome back, {user["username"]}.', 'success')
    if user.get('role') == 'ADMIN':
        return redirect(url_for('admin_dashboard'))
    return redirect(url_for('vault'))


@app.route('/auth/logout')
def logout():
    # Remove token from DB
    token = session.get('access_token')
    if token:
        auth_tokens_col.delete_one({'key': token})
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('home'))


# ─── API Routes (called by frontend JavaScript) ─────────────────────────────
@app.route('/api/credentials', methods=['GET'])
@login_required
def get_credentials():
    user_id = ObjectId(session['user_id'])
    creds = credentials_col.find({'user_id': user_id}).sort('created_at', -1)

    result = []
    for c in creds:
        result.append({
            'id': str(c['_id']),
            'service_name': c.get('service_name', ''),
            'username': c.get('username', ''),
            'password': decrypt_password(c.get('password', '')),
            'url': c.get('url', ''),
            'notes': c.get('notes', ''),
            'category': c.get('category', 'General'),
            'created_at': c.get('created_at', '').isoformat() if isinstance(c.get('created_at'), datetime) else '',
        })
    return jsonify(result)


@app.route('/api/credentials', methods=['POST'])
@login_required
def create_credential():
    data = request.json
    user_id = ObjectId(session['user_id'])

    if not data.get('service_name') or not data.get('username') or not data.get('password'):
        return jsonify({'error': 'Service name, username, and password are required'}), 400

    cred_doc = {
        'user_id': user_id,
        'service_name': data['service_name'],
        'username': data['username'],
        'password': encrypt_password(data['password']),
        'url': data.get('url', ''),
        'notes': data.get('notes', ''),
        'category': data.get('category', 'General'),
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    }
    result = credentials_col.insert_one(cred_doc)

    user = users_col.find_one({'_id': user_id})
    _log_audit(user, 'CREATE', f"Credential: {data['service_name']}",
               f"Added credential for {data['service_name']}", request.remote_addr)

    return jsonify({'id': str(result.inserted_id), 'message': 'Credential saved successfully'}), 201


@app.route('/api/credentials/<cred_id>', methods=['PUT'])
@login_required
def update_credential(cred_id):
    data = request.json
    user_id = ObjectId(session['user_id'])

    cred = credentials_col.find_one({'_id': ObjectId(cred_id), 'user_id': user_id})
    if not cred:
        return jsonify({'error': 'Credential not found'}), 404

    update_fields = {'updated_at': datetime.utcnow()}
    if 'service_name' in data:
        update_fields['service_name'] = data['service_name']
    if 'username' in data:
        update_fields['username'] = data['username']
    if 'password' in data:
        update_fields['password'] = encrypt_password(data['password'])
    if 'url' in data:
        update_fields['url'] = data['url']
    if 'notes' in data:
        update_fields['notes'] = data['notes']
    if 'category' in data:
        update_fields['category'] = data['category']

    credentials_col.update_one({'_id': ObjectId(cred_id)}, {'$set': update_fields})

    user = users_col.find_one({'_id': user_id})
    _log_audit(user, 'UPDATE', f"Credential: {data.get('service_name', cred.get('service_name', ''))}",
               f"Updated credential", request.remote_addr)

    return jsonify({'message': 'Credential updated successfully'})


@app.route('/api/credentials/<cred_id>', methods=['DELETE'])
@login_required
def delete_credential(cred_id):
    user_id = ObjectId(session['user_id'])

    cred = credentials_col.find_one({'_id': ObjectId(cred_id), 'user_id': user_id})
    if not cred:
        return jsonify({'error': 'Credential not found'}), 404

    credentials_col.delete_one({'_id': ObjectId(cred_id)})

    user = users_col.find_one({'_id': user_id})
    _log_audit(user, 'DELETE', f"Credential: {cred.get('service_name', '')}",
               f"Deleted credential", request.remote_addr)

    return jsonify({'message': 'Credential deleted successfully'})


@app.route('/api/pin', methods=['POST'])
@login_required
def manage_pin():
    data = request.json
    action = data.get('action')
    pin = data.get('pin')

    if not pin:
        return jsonify({'error': 'PIN is required'}), 400

    user_id = ObjectId(session['user_id'])
    user = users_col.find_one({'_id': user_id})

    if action == 'set':
        hashed_pin = generate_password_hash(pin)
        users_col.update_one({'_id': user_id}, {'$set': {'security_pin': hashed_pin}})
        return jsonify({'message': 'PIN set successfully'})

    elif action == 'verify':
        stored_pin = user.get('security_pin')
        if not stored_pin:
            return jsonify({'error': 'PIN not set'}), 400
        if check_password_hash(stored_pin, pin):
            return jsonify({'message': 'PIN verified'})
        else:
            return jsonify({'error': 'Invalid PIN'}), 400

    return jsonify({'error': 'Invalid action'}), 400


@app.route('/api/stats', methods=['GET'])
@login_required
def get_stats():
    """Return dashboard stats for the current user."""
    user_id = ObjectId(session['user_id'])
    total = credentials_col.count_documents({'user_id': user_id})

    # Get recent audit logs for this user
    recent_logs = list(audit_logs_col.find({'user_id': user_id}).sort('timestamp', -1).limit(5))
    activity = []
    for log in recent_logs:
        ts = log.get('timestamp', datetime.utcnow())
        activity.append({
            'action': log.get('action', ''),
            'resource': log.get('resource', ''),
            'timestamp': ts.strftime('%Y-%m-%d %H:%M') if isinstance(ts, datetime) else str(ts)
        })

    return jsonify({
        'total_items': total,
        'recent_activity': activity
    })


# ─── Admin: Create Default Admin ────────────────────────────────────────────
def init_admin():
    """Create default admin user if it doesn't exist."""
    admin_email = 'admin@gmail.com'
    if not users_col.find_one({'email': admin_email}):
        users_col.insert_one({
            'username': 'admin',
            'email': admin_email,
            'password_hash': generate_password_hash('admin@123'),
            'role': 'ADMIN',
            'security_pin': None,
            'created_at': datetime.utcnow()
        })
        print("[OK] Default admin created: admin@gmail.com / admin@123")
    else:
        print("[OK] Admin user already exists.")


# ─── Main ────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    init_admin()
    print("\n" + "=" * 60)
    print("  Secure Password Manager is running!")
    print("  Open: http://127.0.0.1:5000")
    print("=" * 60 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)
