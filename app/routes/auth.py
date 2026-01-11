from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from flask_jwt_extended import create_access_token
from werkzeug.security import check_password_hash
from app.routes import auth_bp

from app.auth import register_user, login_user
from app.models import User
from app import db

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    data = request.get_json()
    
    if not data or not all(k in data for k in ['username', 'email', 'password']):
        return {'error': 'Missing required fields'}, 400
    
    return register_user(data['username'], data['email'], data['password'])

@auth_bp.route('/login', methods=['POST'])
# def login():
#     """Login user"""
#     data = request.get_json()
    
#     if not data or not all(k in data for k in ['username', 'password']):
#         return {'error': 'Missing credentials'}, 400

    
#     return login_user(data['username'], data['password'])
def login():
    data = request.get_json()
    
    # Validate input
    if not data or 'username' not in data or 'password' not in data:
        return {'error': 'Username and password required'}, 400

    user = User.query.filter_by(username=data['username']).first()
    if not user or not check_password_hash(user.password_hash, data['password']):
        return {'error': 'Invalid credentials'}, 401

    # ✅ Create JWT token here (convert user.id to string)
    access_token = create_access_token(identity=str(user.id))

    return jsonify(access_token=access_token), 200

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def profile():
    """Get current user profile"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return {'error': 'User not found'}, 404
    
    return user.to_dict(), 200
