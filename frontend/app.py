from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
import requests
import os
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'change-me')

BACKEND_BASE_URL = os.environ.get('BACKEND_URL', 'http://127.0.0.1:8000')

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_token' not in session:
            flash('Please login to access this page.', 'error')
            return redirect(url_for('home', _anchor='login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_role' not in session or session['user_role'] != 'ADMIN':
            flash('Access denied. Admin privileges required.', 'error')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function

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
    # Pass username to template
    return render_template('vault.html', username=session.get('username'))

@app.route('/api/credentials', methods=['GET', 'POST'])
def manage_credentials():
    # Proxy for frontend JS to call
    headers = {'Authorization': f"Token {session.get('access_token')}"}
    
    if request.method == 'POST':
        data = request.json
        try:
            response = requests.post(f'{BACKEND_BASE_URL}/api/credentials/', json=data, headers=headers)
            return jsonify(response.json()), response.status_code
        except requests.RequestException as e:
            return jsonify({"error": str(e)}), 500
    else:
        try:
            response = requests.get(f'{BACKEND_BASE_URL}/api/credentials/', headers=headers)
            return jsonify(response.json()), response.status_code
        except requests.RequestException as e:
            return jsonify({"error": str(e)}), 500

@app.route('/api/pin', methods=['POST'])
def manage_pin():
    # Proxy for PIN verification/setting
    data = request.json
    headers = {'Authorization': f"Token {session.get('access_token')}"}
    
    try:
        response = requests.post(f'{BACKEND_BASE_URL}/api/auth/pin/', json=data, headers=headers)
        return jsonify(response.json()), response.status_code
    except requests.RequestException as e:
        return jsonify({"error": str(e)}), 500

@app.route('/auth/login', methods=['POST'])
def login():
    payload = {
        'email': request.form.get('email'),
        'password': request.form.get('password')
    }
    try:
        response = requests.post(f'{BACKEND_BASE_URL}/api/auth/login/', json=payload, timeout=10)
        if response.ok:
            data = response.json()
            user_data = data.get('user', {})
            session['user_token'] = 'demo-token' # Keep for legacy check if any
            session['access_token'] = data.get('token') # Store the actual token
            session['user_role'] = user_data.get('role', 'USER')
            session['username'] = user_data.get('username')
            
            flash(f'Welcome back, {session["username"]}.', 'success')
            
            if session['user_role'] == 'ADMIN':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('vault'))
        else:
            error_msg = response.json().get('error', 'Login failed.')
            print(f"Login failed: {response.status_code} - {response.text}")
            flash(f"Login failed: {error_msg}", 'error')
    except requests.RequestException as exc:
        print(f"Backend connection error: {exc}")
        flash(f'Backend unreachable: {exc}', 'error')
    return redirect(url_for('home'))

@app.route('/auth/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('home'))

@app.route('/auth/signup', methods=['POST'])
def signup():
    payload = {
        'username': request.form.get('username'),
        'email': request.form.get('email'),
        'password': request.form.get('password')
    }
    return _forward_auth_request('/api/auth/signup/', payload, success_msg='Account created successfully. Please login.')

@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    # Fetch audit logs
    try:
        headers = {'Authorization': f"Token {session.get('access_token')}"}
        response = requests.get(f'{BACKEND_BASE_URL}/api/audit-logs/', headers=headers)
        if response.ok:
            logs = response.json()
        else:
            logs = []
    except:
        logs = []
    return render_template('admin.html', logs=logs, username=session.get('username'))

def _forward_auth_request(endpoint, payload, success_msg):
    try:
        response = requests.post(f'{BACKEND_BASE_URL}{endpoint}', json=payload, timeout=10)
        if response.ok:
            flash(success_msg, 'success')
        else:
            flash(response.json().get('detail', 'Request failed.'), 'error')
    except requests.RequestException as exc:
        flash(f'Backend unreachable: {exc}', 'error')
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)