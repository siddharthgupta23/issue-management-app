from app import db
from datetime import datetime
from sqlalchemy.dialects.postgresql import JSON
from enum import Enum

class User(db.Model):
    """User model"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='user')  # 'admin', 'user'
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    issues_created = db.relationship('Issue', backref='creator', foreign_keys='Issue.creator_id', lazy='select')
    issues_assigned = db.relationship('Issue', backref='assignee', foreign_keys='Issue.assignee_id', lazy='select')
    comments = db.relationship('Comment', backref='author', lazy='select')
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role
        }
  


class IssueStatus(str, Enum):
    """Issue status enumeration"""
    OPEN = 'open'
    IN_PROGRESS = 'in_progress'
    RESOLVED = 'resolved'
    CLOSED = 'closed'


class IssuePriority(str, Enum):
    """Issue priority enumeration"""
    LOW = 'low'
    MEDIUM = 'medium'
    HIGH = 'high'
    CRITICAL = 'critical'


class Issue(db.Model):
    """Issue model with versioning for optimistic concurrency control"""
    __tablename__ = 'issues'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default=IssueStatus.OPEN, nullable=False)
    priority = db.Column(db.String(20), default=IssuePriority.MEDIUM)
    version = db.Column(db.Integer, default=1)  # For optimistic concurrency control
    
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    assignee_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, index=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, index=True)
    resolved_at = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    comments = db.relationship('Comment', backref='issue', lazy='select', cascade='all, delete-orphan')
    labels = db.relationship('Label', secondary='issue_labels', backref='issues', lazy='select')
    history = db.relationship('IssueHistory', backref='issue', lazy='select', cascade='all, delete-orphan')
    
    __table_args__ = (
        db.Index('idx_creator_status', 'creator_id', 'status'),
        db.Index('idx_assignee_status', 'assignee_id', 'status'),
        db.Index('idx_created_at', 'created_at'),
    )
    
    def to_dict(self, include_comments=False, include_history=False):
        data = {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'version': self.version,
            'creator': self.creator.to_dict() if self.creator else None,
            'assignee': self.assignee.to_dict() if self.assignee else None,
            'labels': [{'id': l.id, 'name': l.name} for l in self.labels],
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
        }
        
        if include_comments:
            data['comments'] = [c.to_dict() for c in self.comments]
        
        if include_history:
            data['history'] = [h.to_dict() for h in sorted(self.history, key=lambda x: x.created_at)]
        
        return data


class Comment(db.Model):
    """Comment model"""
    __tablename__ = 'comments'
    
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.Text, nullable=False)
    
    issue_id = db.Column(db.Integer, db.ForeignKey('issues.id'), nullable=False, index=True)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_issue_created', 'issue_id', 'created_at'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'body': self.body,
            'author': self.author.to_dict() if self.author else None,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }


class Label(db.Model):
    """Label model"""
    __tablename__ = 'labels'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False, index=True)
    color = db.Column(db.String(7), default='#808080')  # Hex color
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'color': self.color,
        }


class IssueLabel(db.Model):
    """Association table for issues and labels"""
    __tablename__ = 'issue_labels'
    
    id = db.Column(db.Integer, primary_key=True)
    issue_id = db.Column(db.Integer, db.ForeignKey('issues.id'), nullable=False)
    label_id = db.Column(db.Integer, db.ForeignKey('labels.id'), nullable=False)
    
    __table_args__ = (
        db.UniqueConstraint('issue_id', 'label_id', name='uq_issue_label'),
        db.Index('idx_label_issues', 'label_id'),
    )


class IssueHistory(db.Model):
    """Issue history for timeline tracking"""
    __tablename__ = 'issue_history'
    
    id = db.Column(db.Integer, primary_key=True)
    issue_id = db.Column(db.Integer, db.ForeignKey('issues.id'), nullable=False, index=True)
    
    action = db.Column(db.String(50), nullable=False)  # 'created', 'status_changed', 'assigned', 'commented', 'label_added', 'label_removed'
    change_data = db.Column(JSON)  # {'old_value': ..., 'new_value': ...}
    
    changed_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    changed_by = db.relationship('User', foreign_keys=[changed_by_id])
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'action': self.action,
            'change_data': self.change_data,
            'changed_by': self.changed_by.to_dict() if self.changed_by else None,
            'created_at': self.created_at.isoformat(),
        }
