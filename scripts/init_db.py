"""
Database initialization script.
Run: python -m scripts.init_db
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models import User, Issue, Comment, Label, IssueLabel, IssueHistory
from werkzeug.security import generate_password_hash

def init_database():
    """Initialize database with tables and sample data"""
    app = create_app('development')
    
    with app.app_context():
        # Create all tables
        db.create_all()
        print('✓ Database tables created')
        
        # Create sample users
        users_data = [
            ('alice', 'alice@example.com', 'password123'),
            ('bob', 'bob@example.com', 'password123'),
            ('charlie', 'charlie@example.com', 'password123'),
        ]
        
        for username, email, password in users_data:
            if not User.query.filter_by(username=username).first():
                user = User(
                    username=username,
                    email=email,
                    password_hash=generate_password_hash(password),
                    role='user'
                )
                db.session.add(user)
        
        db.session.commit()
        print('✓ Sample users created')
        
        # Create sample labels
        labels_data = [
            ('bug', '#d32f2f'),
            ('feature', '#388e3c'),
            ('documentation', '#1976d2'),
            ('ui', '#f57c00'),
            ('backend', '#512da8'),
        ]
        
        for name, color in labels_data:
            if not Label.query.filter_by(name=name).first():
                label = Label(name=name, color=color)
                db.session.add(label)
        
        db.session.commit()
        print('✓ Sample labels created')
        
        print('\n✓ Database initialization complete!')

if __name__ == '__main__':
    init_database()
