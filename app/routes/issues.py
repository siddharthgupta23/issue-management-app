from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import and_, or_
from app.routes import issues_bp
from app import db
from app.models import Issue, User, IssueStatus, IssueHistory, Label, IssueLabel, Comment
from app.services.issue_service import (
    create_issue, get_issue, update_issue, list_issues,
    bulk_update_status, import_issues_from_csv
)


from datetime import datetime
from werkzeug.utils import secure_filename
import io
import csv


@issues_bp.route('', methods=['POST'])
@jwt_required()
def create_new_issue():
    """Create a new issue"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data or 'title' not in data:
        return {'error': 'Title is required'}, 400
    
    try:
        issue = create_issue(
            title=data['title'],
            description=data.get('description', ''),
            priority=data.get('priority', 'medium'),
            creator_id=user_id,
            assignee_id=data.get('assignee_id')
        )
        
        return issue.to_dict(), 201
    except ValueError as e:
        return {'error': str(e)}, 400
    except Exception as e:
        db.session.rollback()
        return {'error': str(e)}, 500

@issues_bp.route('', methods=['GET'])
@jwt_required()
def list_all_issues():
    """List issues with filtering and pagination"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    priority = request.args.get('priority')
    assignee_id = request.args.get('assignee_id', type=int)
    creator_id = request.args.get('creator_id', type=int)
    search = request.args.get('search')
    sort_by = request.args.get('sort_by', 'created_at')
    sort_order = request.args.get('sort_order', 'desc')
    
    try:
        issues, total, pages = list_issues(
            page=page,
            per_page=per_page,
            status=status,
            priority=priority,
            assignee_id=assignee_id,
            creator_id=creator_id,
            search=search,
            sort_by=sort_by,
            sort_order=sort_order
        )
        
        return {
            'issues': [i.to_dict() for i in issues],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': pages
            }
        }, 200
    except ValueError as e:
        return {'error': str(e)}, 400

@issues_bp.route('/<int:issue_id>', methods=['GET'])
@jwt_required()
def get_single_issue(issue_id):
    """Get a single issue with comments and labels"""
    try:
        issue = get_issue(issue_id)
        if not issue:
            return {'error': 'Issue not found'}, 404
        
        return issue.to_dict(include_comments=True), 200
    except Exception as e:
        return {'error': str(e)}, 500

@issues_bp.route('/<int:issue_id>', methods=['PATCH'])
@jwt_required()
def update_single_issue(issue_id):
    """Update an issue with version check for optimistic concurrency control"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    try:
        issue = update_issue(
            issue_id=issue_id,
            version=data.get('version'),
            title=data.get('title'),
            description=data.get('description'),
            status=data.get('status'),
            priority=data.get('priority'),
            assignee_id=data.get('assignee_id'),
            changed_by_id=user_id
        )
        
        if issue is None:
            return {'error': 'Issue not found'}, 404
        
        if isinstance(issue, tuple):  # Version conflict
            return {'error': issue[0]}, 409
        
        return issue.to_dict(), 200
    except ValueError as e:
        return {'error': str(e)}, 400
    except Exception as e:
        db.session.rollback()
        return {'error': str(e)}, 500

@issues_bp.route('/<int:issue_id>/timeline', methods=['GET'])
@jwt_required()
def get_issue_timeline(issue_id):
    """Get issue timeline/history"""
    try:
        issue = get_issue(issue_id)
        if not issue:
            return {'error': 'Issue not found'}, 404
        
        history = sorted(issue.history, key=lambda x: x.created_at)
        
        return {
            'issue_id': issue_id,
            'timeline': [h.to_dict() for h in history]
        }, 200
    except Exception as e:
        return {'error': str(e)}, 500

@issues_bp.route('/bulk-status', methods=['POST'])
@jwt_required()
def bulk_update_issue_status():
    """Bulk update issue status with transaction support"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data or 'issue_ids' not in data or 'status' not in data:
        return {'error': 'Missing issue_ids or status'}, 400
    
    try:
        result = bulk_update_status(
            issue_ids=data['issue_ids'],
            new_status=data['status'],
            changed_by_id=user_id
        )
        
        return result, 200
    except ValueError as e:
        return {'error': str(e)}, 400
    except Exception as e:
        db.session.rollback()
        return {'error': str(e)}, 500

@issues_bp.route('/import', methods=['POST'])
@jwt_required()
def import_csv():
    """Import issues from CSV"""
    user_id = get_jwt_identity()
    
    if 'file' not in request.files:
        return {'error': 'No file provided'}, 400
    
    file = request.files['file']
    
    if file.filename == '':
        return {'error': 'No file selected'}, 400
    
    if not file.filename.endswith('.csv'):
        return {'error': 'Only CSV files are allowed'}, 400
    
    try:
        stream = io.StringIO(file.stream.read().decode('utf8'), newline=None)
        result = import_issues_from_csv(stream, creator_id=user_id)
        
        return result, 200
    except Exception as e:
        db.session.rollback()
        return {'error': str(e)}, 500
    



