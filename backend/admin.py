from flask import Blueprint, jsonify, request, session
from models import get_db_connection

admin_bp = Blueprint('admin', __name__)

def admin_required(func):
    from functools import wraps
    @wraps(func)
    def wrapper(*args, **kwargs):
        user = session.get('user')
        if not user:
            return jsonify({'error': 'Unauthorized'}), 401
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM admins WHERE user_id=?", (user['id'],))
        is_admin = cur.fetchone()
        conn.close()
        if not is_admin:
            return jsonify({'error': 'Forbidden'}), 403
        return func(*args, **kwargs)
    return wrapper

@admin_bp.route('/api/admin/stats', methods=['GET'])
@admin_required
def get_stats():
    conn = get_db_connection()
    cur = conn.cursor()

    total_locations = cur.execute('SELECT COUNT(*) FROM locations').fetchone()[0]
    pending_reviews = cur.execute("SELECT COUNT(*) FROM reviews WHERE status='pending'").fetchone()[0]
    total_reviews = cur.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
    reviewers = cur.execute("SELECT COUNT(DISTINCT user_id) FROM reviews WHERE user_id IS NOT NULL").fetchone()[0]

    conn.close()

    return jsonify({
        'total_locations': total_locations,
        'pending_reviews': pending_reviews,
        'total_reviews': total_reviews,
        'reviewers': reviewers
    })

@admin_bp.route('/api/admin/reviews/pending', methods=['GET'])
@admin_required
def pending_reviews():
    conn = get_db_connection()
    reviews = conn.execute("SELECT * FROM reviews WHERE status='pending'").fetchall()
    conn.close()
    return jsonify([dict(row) for row in reviews])

@admin_bp.route('/api/admin/reviews/<int:review_id>/approve', methods=['POST'])
@admin_required
def approve_review(review_id):
    conn = get_db_connection()
    conn.execute("UPDATE reviews SET status='approved' WHERE id=?", (review_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Review approved'})

@admin_bp.route('/api/admin/reviews/<int:review_id>/reject', methods=['POST'])
@admin_required
def reject_review(review_id):
    conn = get_db_connection()
    conn.execute("UPDATE reviews SET status='rejected' WHERE id=?", (review_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Review rejected'})
