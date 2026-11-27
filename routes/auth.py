# routes/auth.py
from flask import Blueprint, render_template, request, jsonify, session, redirect, current_app
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from database import signup_user, login_user, get_user_by_id

auth_bp = Blueprint('auth', __name__)
TOKEN_MAX_AGE_SECONDS = 7 * 24 * 60 * 60


def generate_auth_token(user_id: int) -> str:
    """Create a signed, time-limited token for cookie-less iframe environments."""
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='neurascan-auth')
    return serializer.dumps({'user_id': user_id})


def verify_auth_token(token: str) -> dict | None:
    """Verify a signed auth token and return the corresponding user record."""
    if not token:
        return None
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='neurascan-auth')
    try:
        payload = serializer.loads(token, max_age=TOKEN_MAX_AGE_SECONDS)
    except (BadSignature, SignatureExpired):
        return None
    user_id = payload.get('user_id')
    if not user_id:
        return None
    return get_user_by_id(user_id)


def _set_user_session(user: dict):
    """Persist authenticated user details in the Flask session."""
    session.permanent = True
    session['user_id'] = user['id']
    session['user_email'] = user['email']
    session['user_name'] = f"{user['first_name']} {user['last_name']}"

@auth_bp.route('/')
def landing():
    return render_template('landing.html')

@auth_bp.route('/signup', methods=['GET'])
def signup_page():
    return render_template('signup.html')

@auth_bp.route('/api/signup', methods=['POST'])
def api_signup():
    """API endpoint for signup"""
    data = request.get_json(silent=True) or request.form or {}
    result = signup_user(
        first_name=data.get('first_name'),
        last_name=data.get('last_name'),
        email=data.get('email'),
        password=data.get('password'),
        role=data.get('role', 'other')
    )
    return jsonify(result)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login_page():
    if 'user_id' in session:
        return redirect('/dashboard')

    if request.method == 'POST':
        data = request.get_json(silent=True) or request.form or {}
        result = login_user(
            email=data.get('email'),
            password=data.get('password')
        )
        if result['success']:
            _set_user_session(result['user'])
            token = generate_auth_token(result['user']['id'])
            return redirect(f'/dashboard?auth_token={token}')
        return render_template('login.html', error=result['message'])

    return render_template('login.html')

@auth_bp.route('/api/login', methods=['POST'])
def api_login():
    """API endpoint for login"""
    data = request.get_json(silent=True) or request.form or {}
    result = login_user(
        email=data.get('email'),
        password=data.get('password')
    )
    
    if result['success']:
        _set_user_session(result['user'])
        token = generate_auth_token(result['user']['id'])
        return jsonify({
            'success': True,
            'user': result['user'],
            'token': token,
            'redirect': '/dashboard'
        })
    return jsonify({'success': False, 'message': result['message']})

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect('/login')