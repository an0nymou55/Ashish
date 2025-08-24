from flask import Blueprint, redirect, url_for, session, request, jsonify
from workos import WorkOS
from config import Config
from libsql_client import create_client

auth_bp = Blueprint('auth', __name__)
workos = WorkOS(api_key=Config.WORKOS_CLIENT_SECRET)

# Turso client
db = create_client(
    url=Config.TURSO_DATABASE_URL,
    auth_token=Config.TURSO_AUTH_TOKEN
)

@auth_bp.route('/login')
def login():
    authorization_url = workos.sso.get_authorization_url(
        client_id=Config.WORKOS_CLIENT_ID,
        redirect_uri=Config.WORKOS_REDIRECT_URI,
        state='state',  # use a secure random state in production
    )
    return redirect(authorization_url)

@auth_bp.route('/callback')
def callback():
    code = request.args.get('code')
    if not code:
        return jsonify({'error': 'Missing code parameter'}), 400

    try:
        profile = workos.sso.get_profile_and_token(
            code=code,
            client_id=Config.WORKOS_CLIENT_ID,
            redirect_uri=Config.WORKOS_REDIRECT_URI
        )
    except Exception as e:
        return jsonify({'error': 'Failed to fetch profile', 'details': str(e)}), 400

    # Extract profile info
    workos_id = profile.id
    email = profile.email
    name = f"{profile.first_name} {profile.last_name}"

    # Store user in Turso DB if not exists
    user = db.execute("SELECT * FROM users WHERE workos_id=?", (workos_id,))
    if not user:
        db.execute("INSERT INTO users (workos_id, email, name) VALUES (?, ?, ?)",
                   (workos_id, email, name))
        user = db.execute("SELECT * FROM users WHERE workos_id=?", (workos_id,))

    user = user[0]
    session['user'] = {'id': user['id'], 'email': user['email'], 'name': user['name']}
    return redirect(url_for('frontend'))  # or wherever you want to send logged-in users

@auth_bp.route('/logout')
def logout():
    session.pop('user', None)
    return jsonify({'message': 'Logged out successfully'})
