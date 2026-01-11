from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.routes import labels_bp
from app import db
from app.models import Label, Issue, IssueLabel, IssueHistory

@labels_bp.route('', methods=['GET'])
@jwt_required()
def list_labels():
    """List all labels"""
    try:
        labels = Label.query.all()
        return {'labels': [l.to_dict() for l in labels]}, 200
    except Exception as e:
        return {'error': str(e)}, 500

@labels_bp.route('', methods=['POST'])
@jwt_required()
def create_label():
    """Create a new label"""
    data = request.get_json()
    
    if not data or 'name' not in data:
        return {'error': 'Label name is required'}, 400
    
    name = data['name'].strip()
    if not name:
        return {'error': 'Label name cannot be empty'}, 400
    
    try:
        if Label.query.filter_by(name=name).first():
            return {'error': 'Label already exists'}, 400
        
        label = Label(
            name=name,
            color=data.get('color', '#808080')
        )
        
        db.session.add(label)
        db.session.commit()
        
        return label.to_dict(), 201
    except Exception as e:
        db.session.rollback()
        return {'error': str(e)}, 500

@labels_bp.route('/<int:label_id>', methods=['DELETE'])
@jwt_required()
def delete_label(label_id):
    """Delete a label"""
    try:
        label = Label.query.get(label_id)
        if not label:
            return {'error': 'Label not found'}, 404
        
        db.session.delete(label)
        db.session.commit()
        
        return {'message': 'Label deleted'}, 200
    except Exception as e:
        db.session.rollback()
        return {'error': str(e)}, 500

@labels_bp.route('', methods=['POST'], endpoint='replace_issue_labels')
@jwt_required()
def replace_issue_labels():
    """Replace labels for an issue (atomic operation)"""
    pass  
@jwt_required()
def update_issue_labels(issue_id):
    """Replace labels for an issue atomically"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if 'label_ids' not in data:
        return {'error': 'label_ids is required'}, 400
    
    try:
        issue = Issue.query.get(issue_id)
        if not issue:
            return {'error': 'Issue not found'}, 404
        
        label_ids = data['label_ids']
        
        
        labels = Label.query.filter(Label.id.in_(label_ids)).all()
        if len(labels) != len(label_ids):
            return {'error': 'One or more labels do not exist'}, 400
        
        
        old_labels = [{'id': l.id, 'name': l.name} for l in issue.labels]
        
    
        IssueLabel.query.filter_by(issue_id=issue_id).delete()
        
        for label_id in label_ids:
            issue_label = IssueLabel(issue_id=issue_id, label_id=label_id)
            db.session.add(issue_label)
        
        
        history = IssueHistory(
            issue_id=issue_id,
            action='labels_updated',
            changed_by_id=user_id,
            change_data={'old_labels': old_labels, 'new_labels': [l.to_dict() for l in labels]}
        )
        db.session.add(history)
        
        issue.version += 1
        issue.updated_at = db.func.now()
        
        db.session.commit()
        
        return issue.to_dict(), 200
    except Exception as e:
        db.session.rollback()
        return {'error': str(e)}, 500
