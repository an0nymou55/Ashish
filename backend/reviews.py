from flask import Blueprint, request, jsonify, session
from models import get_db_connection
import os
from werkzeug.utils import secure_filename
from config import Config

reviews_bp = Blueprint('reviews', __name__)

def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    return '.' in filename and filename.rsplit('.',1)[1].lower() in ALLOWED_EXTENSIONS

@reviews_bp.route('/api/locations', methods=['GET'])
def get_locations():
    conn = get_db_connection()
    locations = conn.execute('SELECT * FROM locations').fetchall()
    conn.close()
    return jsonify([dict(row) for row in locations])

@reviews_bp.route('/api/locations', methods=['POST'])
def add_location():
    user = session.get('user')
    is_anonymous = request.form.get('anonymous', 'false').lower() == 'true'

    # Image upload
    if 'image' in request.files:
        image = request.files['image']
        if image and allowed_file(image.filename):
            filename = secure_filename(image.filename)
            image.save(os.path.join(Config.UPLOAD_FOLDER, filename))
        else:
            filename = None
    else:
        filename = None

    # Location data
    name = request.form.get('name')
    rating = request.form.get('rating')
    comments = request.form.get('comments')
    latitude = request.form.get('latitude')
    longitude = request.form.get('longitude')

    if not name or rating is None:
        return jsonify({'error': 'Name and rating are required'}), 400

    # Insert location (simple: no duplicate check)
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('INSERT INTO locations (name, rating, comments, image, latitude, longitude) VALUES (?, ?, ?, ?, ?, ?)',
                (name, rating, comments, filename, latitude, longitude))
    location_id = cur.lastrowid

    # Insert review if user or anonymous
    if is_anonymous:
        status = 'pending'
        user_id = None
    else:
        status = 'approved'
        user_id = user['id'] if user else None

    cur.execute('INSERT INTO reviews (location_id, user_id, comment, rating, status) VALUES (?, ?, ?, ?, ?)',
                (location_id, user_id, comments, rating, status))

    conn.commit()
    conn.close()

    if is_anonymous:
        return jsonify({'message': 'Anonymous posts are reviewed before publishing. Please log in for immediate posting.'}), 201
    else:
        return jsonify({'message': 'Location and review added successfully'}), 201
