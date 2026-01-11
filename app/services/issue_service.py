from app import db
from app.models import Issue, User, IssueStatus, IssueHistory, Label, IssueLabel
from datetime import datetime
from sqlalchemy import and_, or_
import csv
from io import StringIO


def create_issue(title, description, priority, creator_id, assignee_id=None):
    """Create a new issue with history tracking"""
    if not title or not title.strip():
        raise ValueError('Title cannot be empty')
    
    creator = User.query.get(creator_id)
    if not creator:
        raise ValueError('Creator user not found')
    
    if assignee_id:
        assignee = User.query.get(assignee_id)
        if not assignee:
            raise ValueError('Assignee user not found')
    
    issue = Issue(
        title=title.strip(),
        description=description,
        priority=priority,
        creator_id=creator_id,
        assignee_id=assignee_id
    )
    
  
    history = IssueHistory(
        issue_id=None,  
        action='created',
        changed_by_id=creator_id,
        change_data={'title': title}
    )
    
    db.session.add(issue)
    db.session.flush()  
    
    history.issue_id = issue.id
    db.session.add(history)
    db.session.commit()
    
    return issue

def get_issue(issue_id):
    """Get a single issue"""
    return Issue.query.get(issue_id)

def update_issue(issue_id, version, title=None, description=None, 
                status=None, priority=None, assignee_id=None, changed_by_id=None):
    """
    Update an issue with optimistic concurrency control.
    Returns (issue, status_code) or ('error_message', status_code)
    """
    issue = Issue.query.get(issue_id)
    if not issue:
        return None
    
    
    if version is not None and issue.version != version:
        return ('Version conflict: issue has been modified', 409)
    
    changes = {}
    
    if title is not None:
        changes['title'] = {'old': issue.title, 'new': title}
        issue.title = title
    
    if description is not None:
        changes['description'] = {'old': issue.description, 'new': description}
        issue.description = description
    
    if status is not None:
        if status not in [s.value for s in IssueStatus]:
            raise ValueError(f'Invalid status: {status}')
        
        old_status = issue.status
        issue.status = status
        changes['status'] = {'old': old_status, 'new': status}
        
       
        if status == IssueStatus.RESOLVED and not issue.resolved_at:
            issue.resolved_at = datetime.utcnow()
    
    if priority is not None:
        changes['priority'] = {'old': issue.priority, 'new': priority}
        issue.priority = priority
    
    if assignee_id is not None:
        assignee = User.query.get(assignee_id)
        if not assignee:
            raise ValueError('Assignee user not found')
        
        changes['assignee_id'] = {'old': issue.assignee_id, 'new': assignee_id}
        issue.assignee_id = assignee_id
    
    if changes:
        issue.version += 1
        issue.updated_at = datetime.utcnow()
        
        
        history = IssueHistory(
            issue_id=issue_id,
            action='updated',
            changed_by_id=changed_by_id,
            change_data=changes
        )
        db.session.add(history)
    
    db.session.commit()
    return issue

def list_issues(page=1, per_page=20, status=None, priority=None, 
                assignee_id=None, creator_id=None, search=None, 
                sort_by='created_at', sort_order='desc'):
    """List issues with filters and pagination"""
    query = Issue.query
    
    if status:
        query = query.filter(Issue.status == status)
    
    if priority:
        query = query.filter(Issue.priority == priority)
    
    if assignee_id:
        query = query.filter(Issue.assignee_id == assignee_id)
    
    if creator_id:
        query = query.filter(Issue.creator_id == creator_id)
    
    if search:
        search_term = f'%{search}%'
        query = query.filter(
            or_(
                Issue.title.ilike(search_term),
                Issue.description.ilike(search_term)
            )
        )
    
    # Sorting
    if sort_by == 'created_at':
        sort_column = Issue.created_at
    elif sort_by == 'updated_at':
        sort_column = Issue.updated_at
    elif sort_by == 'priority':
        sort_column = Issue.priority
    else:
        sort_column = Issue.created_at
    
    if sort_order.lower() == 'asc':
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())
    

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return pagination.items, pagination.total, pagination.pages

def bulk_update_status(issue_ids, new_status, changed_by_id):
    """
    Bulk update status with transaction support.
    Rollback if any issue violates rules.
    """
    if new_status not in [s.value for s in IssueStatus]:
        raise ValueError(f'Invalid status: {new_status}')
    
    try:
       
        db.session.begin_nested()
        
        issues = Issue.query.filter(Issue.id.in_(issue_ids)).all()
        
        if len(issues) != len(issue_ids):
            raise ValueError('One or more issues not found')
        
        updated_count = 0
        for issue in issues:
            issue.status = new_status
            issue.version += 1
            issue.updated_at = datetime.utcnow()
            
            if new_status == IssueStatus.RESOLVED and not issue.resolved_at:
                issue.resolved_at = datetime.utcnow()
            
           
            history = IssueHistory(
                issue_id=issue.id,
                action='bulk_status_update',
                changed_by_id=changed_by_id,
                change_data={'new_status': new_status}
            )
            db.session.add(history)
            updated_count += 1
        
        db.session.commit()
        
        return {
            'message': 'Bulk status update completed',
            'updated_count': updated_count
        }
    
    except Exception as e:
        db.session.rollback()
        raise e

def import_issues_from_csv(csv_file, creator_id):
    """
    Import issues from CSV.
    Expected columns: title, description, priority, assignee_username
    Returns summary report.
    """
    reader = csv.DictReader(csv_file)
    
    success_count = 0
    error_count = 0
    errors = []
    
    try:
        db.session.begin_nested()
        
        for row_num, row in enumerate(reader, start=2):  # Start at 2 (after header)
            try:
                title = row.get('title', '').strip()
                description = row.get('description', '').strip()
                priority = row.get('priority', 'medium').strip().lower()
                assignee_username = row.get('assignee_username', '').strip()
                
            
                if not title:
                    raise ValueError('Title is required')
                
                if priority not in ['low', 'medium', 'high', 'critical']:
                    raise ValueError(f'Invalid priority: {priority}')
                
                assignee_id = None
                if assignee_username:
                    assignee = User.query.filter_by(username=assignee_username).first()
                    if not assignee:
                        raise ValueError(f'Assignee user not found: {assignee_username}')
                    assignee_id = assignee.id
                
                # Create issue
                issue = Issue(
                    title=title,
                    description=description,
                    priority=priority,
                    creator_id=creator_id,
                    assignee_id=assignee_id
                )
                
                db.session.add(issue)
                db.session.flush()
                
             
                history = IssueHistory(
                    issue_id=issue.id,
                    action='csv_import',
                    changed_by_id=creator_id,
                    change_data={'title': title}
                )
                db.session.add(history)
                
                success_count += 1
            
            except Exception as row_error:
                error_count += 1
                errors.append({
                    'row': row_num,
                    'error': str(row_error),
                    'data': dict(row)
                })
        
        db.session.commit()
        
        return {
            'message': 'CSV import completed',
            'success_count': success_count,
            'error_count': error_count,
            'errors': errors
        }
    
    except Exception as e:
        db.session.rollback()
        raise e
