from flask import jsonify
from flask_jwt_extended import create_access_token, create_refresh_token
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from app.models import User

def register_user(username, email, password):
    """Register a new user"""
    if User.query.filter_by(username=username).first():
        return {'error': 'Username already exists'}, 400
    
    if User.query.filter_by(email=email).first():
        return {'error': 'Email already exists'}, 400
    
    user = User(
        username=username,
        email=email,
        password_hash=generate_password_hash(password)
    )
    
    db.session.add(user)
    db.session.commit()
    
    return {
        'message': 'User registered successfully',
        'user': user.to_dict()
    }, 201

def login_user(username, password):
    """Login user and return JWT tokens"""
    user = User.query.filter_by(username=username).first()
    
    if not user or not check_password_hash(user.password_hash, password):
        return {'error': 'Invalid credentials'}, 401
    
    if not user.is_active:
        return {'error': 'User account is inactive'}, 403
    
    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)
    
    return {
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    }, 200

def verify_token(token):
    """Verify JWT token"""
    try:
        from flask_jwt_extended import decode_token
        decoded = decode_token(token)
        return decoded['sub']
    except:
        return None
