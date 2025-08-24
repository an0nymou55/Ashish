"""
Main Flask backend for dementia-friendly places app.

- Stores locations and reviews in Turso DB using SQLAlchemy ORM
- Supports image upload, anonymous posting (pending moderation),
  admin review endpoints, translation JSON serving and TTS generation.
"""

import os
import nest_asyncio
nest_asyncio.apply()

from flask import Flask, request, jsonify, send_from_directory, session
from flask_cors import CORS
from werkzeug.utils import secure_filename
from gtts import gTTS
import requests
import datetime

from config import Config

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.exc import NoResultFound

# Import your SQLAlchemy models here
from models import Base, User, Location, Review

# -------------------------
# App setup & folders
# -------------------------
app = Flask(__name__, static_folder=None)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY
CORS(app, supports_credentials=True)

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['TRANSLATIONS_FOLDER'], exist_ok=True)
os.makedirs(app.config['TTS_FOLDER'], exist_ok=True)

ALLOWED_IMAGE_EXT = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMAGE_EXT

# -------------------------
# Turso DB & SQLAlchemy setup
# -------------------------
from libsql_client import create_client
db_client = create_client(
    url=Config.TURSO_DATABASE_URL,
    auth_token=Config.TURSO_AUTH_TOKEN
)

# Create SQLAlchemy engine using libsql_client session adapter
from sqlalchemy import event
from sqlalchemy.engine import Engine

# Create a custom connection function that uses libsql_client connection
def get_connection():
    # libsql_client connections are synchronous and autocommit by default
    # We return the connection directly to SQLAlchemy
    return db_client.connection()

# Create engine with a creator function that returns libsql_client connections
engine = create_engine(
    "sqlite://",  # Dummy URL, won't be used but required by SQLAlchemy
    creator=get_connection,
    pool_pre_ping=True,
    future=True,
)

# Create all tables if they do not exist (run once at startup)
Base.metadata.create_all(bind=engine)

# Create session factory
SessionFactory = sessionmaker(bind=engine)
Session = scoped_session(SessionFactory)

# -------------------------
# Helper functions
# -------------------------

def is_admin_session():
    user = session.get('user')
    if not user:
        return False
    db_sess = Session()
    try:
        admin = db_sess.query(User).filter(User.UserID == user['id']).join('admins').one_or_none()
        return admin is not None
    except Exception:
        return False
    finally:
        db_sess.close()

# -------------------------
# Routes
# -------------------------

@app.route('/api/locations', methods=['GET'])
def api_get_locations():
    db_sess = Session()
    try:
        locations = db_sess.query(Location).order_by(Location.CreatedAt.desc()).all()
        result = []
        for loc in locations:
            # Compute approved reviews count and avg rating
            stats = db_sess.query(
                Review
            ).filter(
                Review.LocationID == loc.LocationID,
                Review.Approved == True
            ).all()
            count = len(stats)
            avg_rating = round(sum([r.Rating for r in stats if r.Rating is not None]) / count, 2) if count > 0 else None
            
            result.append({
                'id': loc.LocationID,
                'name': loc.LocationName,
                'image': None,  # You might want to add image handling here
                'latitude': loc.Latitude,
                'longitude': loc.Longitude,
                'reviews_count': count,
                'avg_rating': avg_rating
            })
        return jsonify(result)
    finally:
        db_sess.close()

@app.route('/api/locations', methods=['POST'])
def api_add_location():
    db_sess = Session()
    try:
        name = request.form.get('name')
        rating = request.form.get('rating')
        comment = request.form.get('comment')
        latitude = request.form.get('latitude')
        longitude = request.form.get('longitude')
        anon_flag = request.form.get('anonymous', 'false').lower() == 'true'

        if not name:
            return jsonify({'error': 'Name required'}), 400

        image_filename = None
        if 'image' in request.files:
            file = request.files['image']
            if file and allowed_file(file.filename):
                image_filename = secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))

        location = Location(
            LocationName=name,
            Latitude=float(latitude) if latitude else None,
            Longitude=float(longitude) if longitude else None,
            CreatedAt=datetime.datetime.utcnow()
        )
        db_sess.add(location)
        db_sess.commit()

        user = session.get('user')
        user_id = user['id'] if user else None

        status = False if anon_flag and user_id is None else True  # Approved is boolean here

        try:
            r_val = float(rating) if rating else None
        except:
            r_val = None

        if r_val is not None or comment:
            review = Review(
                LocationID=location.LocationID,
                UserID=user_id,
                Rating=r_val,
                Comment=comment,
                Approved=status,
                CreatedAt=datetime.datetime.utcnow()
            )
            db_sess.add(review)
            db_sess.commit()

        if not status:
            return jsonify({'message': 'Your anonymous post is queued for review. Log in to publish immediately.'}), 201
        return jsonify({'message': 'Location and review added successfully'}), 201
    finally:
        db_sess.close()

@app.route('/api/locations/<int:location_id>/reviews', methods=['GET'])
def api_get_reviews(location_id):
    db_sess = Session()
    try:
        reviews = db_sess.query(Review).filter(
            Review.LocationID == location_id,
            Review.Approved == True
        ).order_by(Review.CreatedAt.desc()).all()
        result = []
        for r in reviews:
            user_name = None
            if r.UserID:
                user = db_sess.query(User).filter(User.UserID == r.UserID).one_or_none()
                user_name = user.Username if user else None
            result.append({
                'id': r.ReviewID,
                'location_id': r.LocationID,
                'user_id': r.UserID,
                'user_name': user_name,
                'rating': r.Rating,
                'comment': r.Comment,
                'created_at': r.CreatedAt.isoformat() if r.CreatedAt else None
            })
        return jsonify(result)
    finally:
        db_sess.close()

@app.route('/api/locations/<int:location_id>/reviews', methods=['POST'])
def api_add_review(location_id):
    db_sess = Session()
    try:
        comment = request.form.get('comment')
        rating = request.form.get('rating')
        anon_flag = request.form.get('anonymous', 'false').lower() == 'true'

        user = session.get('user')
        user_id = user['id'] if user else None

        status = False if anon_flag and user_id is None else True

        try:
            r_val = float(rating) if rating else None
        except:
            r_val = None

        loc = db_sess.query(Location).filter(Location.LocationID == location_id).one_or_none()
        if not loc:
            return jsonify({'error': 'Location not found'}), 404

        review = Review(
            LocationID=location_id,
            UserID=user_id,
            Rating=r_val,
            Comment=comment,
            Approved=status,
            CreatedAt=datetime.datetime.utcnow()
        )
        db_sess.add(review)
        db_sess.commit()

        if not status:
            return jsonify({'message': 'Anonymous comment queued for review.'}), 201
        return jsonify({'message': 'Review submitted.'}), 201
    finally:
        db_sess.close()

@app.route('/api/admin/reviews/pending', methods=['GET'])
def admin_get_pending_reviews():
    if not is_admin_session():
        return jsonify({'error': 'Unauthorized'}), 403
    db_sess = Session()
    try:
        pending_reviews = db_sess.query(Review).filter(Review.Approved == False).order_by(Review.CreatedAt.desc()).all()
        result = []
        for r in pending_reviews:
            location = db_sess.query(Location).filter(Location.LocationID == r.LocationID).one_or_none()
            result.append({
                'id': r.ReviewID,
                'location_id': r.LocationID,
                'location_name': location.LocationName if location else None,
                'user_id': r.UserID,
                'rating': r.Rating,
                'comment': r.Comment,
                'created_at': r.CreatedAt.isoformat() if r.CreatedAt else None
            })
        return jsonify(result)
    finally:
        db_sess.close()

@app.route('/api/admin/reviews/<int:review_id>/approve', methods=['POST'])
def admin_approve_review(review_id):
    if not is_admin_session():
        return jsonify({'error': 'Unauthorized'}), 403
    db_sess = Session()
    try:
        review = db_sess.query(Review).filter(Review.ReviewID == review_id).one_or_none()
        if not review:
            return jsonify({'error': 'Review not found'}), 404
        review.Approved = True
        db_sess.commit()
        return jsonify({'message': 'Approved'})
    finally:
        db_sess.close()

@app.route('/api/admin/reviews/<int:review_id>/reject', methods=['POST'])
def admin_reject_review(review_id):
    if not is_admin_session():
        return jsonify({'error': 'Unauthorized'}), 403
    db_sess = Session()
    try:
        review = db_sess.query(Review).filter(Review.ReviewID == review_id).one_or_none()
        if not review:
            return jsonify({'error': 'Review not found'}), 404
        # Instead of deleting, mark as rejected by removing approval and maybe adding a rejected flag if you want
        db_sess.delete(review)
        db_sess.commit()
        return jsonify({'message': 'Rejected'})
    finally:
        db_sess.close()

@app.route('/api/admin/stats')
def admin_stats():
    if not is_admin_session():
        return jsonify({'error': 'Unauthorized'}), 403
    db_sess = Session()
    try:
        total_locations = db_sess.query(Location).count()
        total_reviews = db_sess.query(Review).filter(Review.Approved == True).count()
        pending_reviews = db_sess.query(Review).filter(Review.Approved == False).count()
        reviewers = db_sess.query(Review.UserID).filter(Review.UserID.isnot(None)).distinct().count()

        return jsonify({
            'total_locations': total_locations,
            'total_reviews': total_reviews,
            'pending_reviews': pending_reviews,
            'reviewers': reviewers
        })
    finally:
        db_sess.close()

# Serve uploaded images
@app.route('/uploads/<path:filename>')
def serve_upload(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# Serve translations JSON files
@app.route('/api/translations/<lang_code>')
def serve_translation(lang_code):
    path = os.path.join(app.config['TRANSLATIONS_FOLDER'], f'{lang_code}.json')
    if not os.path.exists(path):
        return jsonify({'error': 'Translation not found'}), 404
    return send_from_directory(app.config['TRANSLATIONS_FOLDER'], f'{lang_code}.json')

# Text-to-speech generation route
@app.route('/api/tts', methods=['POST'])
def api_tts():
    data = request.get_json() or {}
    text = data.get('text', '')
    lang = data.get('lang', 'en')

    if not text:
        return jsonify({'error': 'Text is required'}), 400
    if len(text) > app.config.get('TTS_MAX_LENGTH', 5000):
        return jsonify({'error': 'Text too long'}), 400

    fname = f"{lang}_{abs(hash(text))}.mp3"
    out_path = os.path.join(app.config['TTS_FOLDER'], fname)
    tts = gTTS(text=text, lang=lang)
    tts.save(out_path)
    return jsonify({'audio_url': f'/api/tts_audio/{fname}'})

@app.route('/api/tts_audio/<path:filename>')
def serve_tts_audio(filename):
    return send_from_directory(app.config['TTS_FOLDER'], filename)

# Nearby locations route (latitude/longitude bounding box)
@app.route('/api/locations/nearby')
def api_locations_nearby():
    try:
        lat = float(request.args.get('lat'))
        lng = float(request.args.get('lng'))
        radius = float(request.args.get('radius', 0.01))
    except (TypeError, ValueError):
        return jsonify({'error': 'Invalid parameters'}), 400

    min_lat = lat - radius
    max_lat = lat + radius
    min_lng = lng - radius
    max_lng = lng + radius

    db_sess = Session()
    try:
        locations = db_sess.query(Location).filter(
            Location.Latitude.between(min_lat, max_lat),
            Location.Longitude.between(min_lng, max_lng)
        ).all()
        result = []
        for loc in locations:
            result.append({
                'id': loc.LocationID,
                'name': loc.LocationName,
                'latitude': loc.Latitude,
                'longitude': loc.Longitude
            })
        return jsonify(result)
    finally:
        db_sess.close()

# Reverse geocode via external API
@app.route('/api/reverse-geocode')
def reverse_geocode():
    lat = request.args.get('lat')
    lng = request.args.get('lng')
    if not lat or not lng:
        return jsonify({'error': 'lat and lng required'}), 400

    url = 'https://nominatim.openstreetmap.org/reverse'
    params = {
        'lat': lat,
        'lon': lng,
        'format': 'json',
        'addressdetails': 1,
        'extratags': 1,
        'namedetails': 1,
    }
    try:
        r = requests.get(url, params=params, headers={'User-Agent': 'dementia-friendly-places-app'})
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        return jsonify({'error': 'Failed to reverse geocode', 'details': str(e)}), 500

    place = {
        'display_name': data.get('display_name', ''),
        'name': data.get('name') or data.get('namedetails', {}).get('name') or data.get('address', {}).get('road') or 'Unknown place',
        'address': data.get('address', {}),
        'lat': lat,
        'lng': lng
    }
    return jsonify(place)

# -------------------------
# Run the server
# -------------------------
if __name__ == '__main__':
    app.run(debug=True)
