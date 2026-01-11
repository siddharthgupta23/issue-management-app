from flask import request
from flask_jwt_extended import jwt_required
from sqlalchemy import func
from app.routes import reports_bp
from app import db
from app.models import Issue, User, IssueStatus
from datetime import datetime

@reports_bp.route('/top-assignees', methods=['GET'])
@jwt_required()
def get_top_assignees():
    """Get top assignees by issue count"""
    limit = request.args.get('limit', 10, type=int)
    status_filter = request.args.get('status')
    
    try:
        query = db.session.query(
            User.id,
            User.username,
            User.email,
            func.count(Issue.id).label('issue_count'),
            func.avg(
                func.extract('epoch', Issue.resolved_at - Issue.created_at) / 3600
            ).label('avg_resolution_hours')
        ).outerjoin(Issue, Issue.assignee_id == User.id)
        
        if status_filter:
            query = query.filter(Issue.status == status_filter)
        
        query = query.group_by(User.id, User.username, User.email).order_by(
            db.desc('issue_count')
        ).limit(limit)
        
        results = query.all()
        
        assignees = []
        for row in results:
            assignees.append({
                'user_id': row[0],
                'username': row[1],
                'email': row[2],
                'issue_count': row[3] or 0,
                'avg_resolution_hours': float(row[4]) if row[4] else None
            })
        
        return {'top_assignees': assignees}, 200
    except Exception as e:
        return {'error': str(e)}, 500

@reports_bp.route('/latency', methods=['GET'])
@jwt_required()
def get_average_latency():
    """Get average time to resolve issues"""
    status_filter = request.args.get('status', IssueStatus.RESOLVED)
    priority_filter = request.args.get('priority')
    
    try:
        query = db.session.query(
            func.avg(
                func.extract('epoch', Issue.resolved_at - Issue.created_at) / 3600
            ).label('avg_hours'),
            func.min(
                func.extract('epoch', Issue.resolved_at - Issue.created_at) / 3600
            ).label('min_hours'),
            func.max(
                func.extract('epoch', Issue.resolved_at - Issue.created_at) / 3600
            ).label('max_hours'),
            func.count(Issue.id).label('total_resolved')
        ).filter(Issue.resolved_at.isnot(None))
        
        if status_filter:
            query = query.filter(Issue.status == status_filter)
        
        if priority_filter:
            query = query.filter(Issue.priority == priority_filter)
        
        result = query.first()
        
        return {
            'latency': {
                'avg_resolution_hours': float(result[0]) if result[0] else None,
                'min_resolution_hours': float(result[1]) if result[1] else None,
                'max_resolution_hours': float(result[2]) if result[2] else None,
                'total_resolved': result[3] or 0
            }
        }, 200
    except Exception as e:
        return {'error': str(e)}, 500

@reports_bp.route('/status-distribution', methods=['GET'])
@jwt_required()
def get_status_distribution():
    """Get distribution of issues by status"""
    try:
        results = db.session.query(
            Issue.status,
            func.count(Issue.id).label('count')
        ).group_by(Issue.status).all()
        
        distribution = {row[0]: row[1] for row in results}
        
        return {'distribution': distribution}, 200
    except Exception as e:
        return {'error': str(e)}, 500
