from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.routes import comments_bp
from app import db
from app.models import Issue, Comment, IssueHistory,User
from datetime import datetime

# @comments_bp.route('/<int:issue_id>/comments', methods=['POST'])
# @jwt_required()
# def add_comment(issue_id):
#     """Add a comment to an issue"""
#     user_id = get_jwt_identity()
#     data = request.get_json()
    
#     if not data or 'body' not in data:
#         return {'error': 'Comment body is required'}, 400
    
#     body = data['body'].strip()
#     if not body:
#         return {'error': 'Comment body cannot be empty'}, 400
    
#     try:
#         issue = Issue.query.get(issue_id)
#         if not issue:
#             return {'error': 'Issue not found'}, 404
        
#         comment = Comment(
#             body=body,
#             issue_id=issue_id,
#             author_id=user_id
#         )
        
    
#         history = IssueHistory(
#             issue_id=issue_id,
#             action='commented',
#             changed_by_id=user_id,
#             change_data={'author_username': db.session.query(db.func.coalesce(
#                 db.func.nullif(db.text("users.username"), ''), 'Unknown'
#             )).filter(db.text("users.id = :user_id")).params(user_id=user_id).scalar() or 'Unknown'}
#         )
        
#         db.session.add(comment)
#         db.session.add(history)
#         db.session.commit()
        
#         return comment.to_dict(), 201
#     except Exception as e:
#         db.session.rollback()
#         return {'error': str(e)}, 500
    

@comments_bp.route('/<int:issue_id>/comments', methods=['POST'])
@jwt_required()
def add_comment(issue_id):
    """Add a comment to an issue"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data or 'body' not in data:
        return {'error': 'Comment body is required'}, 400
    
    body = data['body'].strip()
    if not body:
        return {'error': 'Comment body cannot be empty'}, 400
    
    try:
        issue = Issue.query.get(issue_id)
        if not issue:
            return {'error': 'Issue not found'}, 404
        
        comment = Comment(
            body=body,
            issue_id=issue_id,
            author_id=user_id
        )
        
        # Get the username safely
        user = User.query.get(user_id)
        username = user.username if user and user.username else 'Unknown'
        
        history = IssueHistory(
            issue_id=issue_id,
            action='commented',
            changed_by_id=user_id,
            change_data={'author_username': username}
        )
        
        db.session.add(comment)
        db.session.add(history)
        db.session.commit()
        
        return comment.to_dict(), 201
    except Exception as e:
        db.session.rollback()
        return {'error': str(e)}, 500

@comments_bp.route('/<int:issue_id>/comments', methods=['GET'])
@jwt_required()
def get_comments(issue_id):
    """Get all comments for an issue"""
    try:
        issue = Issue.query.get(issue_id)
        if not issue:
            return {'error': 'Issue not found'}, 404
        
        comments = Comment.query.filter_by(issue_id=issue_id).order_by(Comment.created_at).all()
        
        return {
            'issue_id': issue_id,
            'comments': [c.to_dict() for c in comments]
        }, 200
    except Exception as e:
        return {'error': str(e)}, 500
