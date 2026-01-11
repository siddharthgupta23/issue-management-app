from flask import Blueprint

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')
issues_bp = Blueprint('issues', __name__, url_prefix='/issues')
comments_bp = Blueprint('comments', __name__, url_prefix='/issues')
labels_bp = Blueprint('labels', __name__, url_prefix='/labels')
reports_bp = Blueprint('reports', __name__, url_prefix='/reports')

from app.routes import auth, issues, comments, labels, reports
