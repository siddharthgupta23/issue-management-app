# Issue Management Backend Service

It is a  Flask + PostgreSQL backend service for managing issues, comments, labels, and reports with advanced features like optimistic concurrency control, transactional bulk operations, and CSV imports.

## Features

### Core Functionality
- **Issue Management**: Full CRUD operations with optimistic concurrency control (versioning)
- **Comments**: Add comments to issues with author validation
- **Labels**: Manage unique labels and assign them to issues atomically
- **Bulk Operations**: Transactional bulk status updates with rollback support
- **CSV Import**: Validate and import issues from CSV files with detailed error reporting
- **Reports**: Advanced analytics including top assignees and resolution time metrics
- **Timeline**: Complete issue history tracking with change data

### Technical Highlights
- **Optimistic Concurrency Control**: Version-based conflict detection prevents lost updates
- **Transactional Integrity**: Bulk operations rollback on validation failures
- **JWT Authentication**: Secure token-based authentication with role support
- **Database Performance**: Strategic indexes on frequently queried columns
- **Input Validation**: Server-side validation on all endpoints
- **Error Handling**: Comprehensive error responses with meaningful messages


## Database Schema

### Tables
- **users**: User accounts with password hashes and roles
- **issues**: Core issue records with versioning for concurrency control
- **comments**: Issue comments with author tracking
- **labels**: Unique labels for categorization
- **issue_labels**: Many-to-many relationship between issues and labels
- **issue_history**: Complete audit trail of all issue changes

### Key Constraints
- Foreign keys enforce referential integrity
- Unique constraints on usernames, emails, and label names
- Unique compound constraint on issue_labels (prevent duplicates)
- Indexes on commonly filtered columns (status, priority, created_at)

## Setup and Installation

### Prerequisites
- Python 3.8+
- PostgreSQL 12+
- pip (Python package manager)

### Installation Steps

1. **Clone and setup virtual environment**
```bash
git clone <repo-url>
cd issue-management
python -m venv venv
source venv/bin/activate 
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure database**
Create a `.env` file in the root directory:
```
DATABASE_URL=postgresql://user:password@localhost:5435/issue_management
JWT_SECRET_KEY=your-secret-key-here-change-in-production
FLASK_ENV=development
```

4. **Initialize database**
```bash
python scripts/init_db.py
```

5. **Run the application**
```bash
python run.py
```

The API will be available at `http://localhost:5000`

## API Endpoints

### Authentication Endpoints

#### POST /auth/register
Register a new user.
```json
{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "secure_password"
}
```
Response: `201 Created`
```json
{
  "message": "User registered successfully",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "role": "user"
  }
}
```

#### POST /auth/login
Login and receive JWT tokens.
```json
{
  "username": "john_doe",
  "password": "secure_password"
}
```
Response: `200 OK`
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "role": "user"
  }
}
```

#### GET /auth/profile
Get current user profile (requires JWT token).
Response: `200 OK`
```json
{
  "id": 1,
  "username": "john_doe",
  "email": "john@example.com",
  "role": "user"
}
```

### Issue Endpoints

#### POST /issues
Create a new issue.
```json
{
  "title": "Fix login bug",
  "description": "Users cannot login with special characters",
  "priority": "high",
  "assignee_id": 2
}
```
Response: `201 Created`
```json
{
  "id": 1,
  "title": "Fix login bug",
  "description": "Users cannot login with special characters",
  "status": "open",
  "priority": "high",
  "version": 1,
  "creator": { "id": 1, "username": "alice", "email": "alice@example.com" },
  "assignee": { "id": 2, "username": "bob", "email": "bob@example.com" },
  "labels": [],
  "created_at": "2024-01-15T10:30:00",
  "updated_at": "2024-01-15T10:30:00",
  "resolved_at": null
}
```

#### GET /issues
List issues with filtering and pagination.

Query Parameters:
- `page` (default: 1): Page number
- `per_page` (default: 20): Items per page
- `status` (optional): Filter by status (open, in_progress, resolved, closed)
- `priority` (optional): Filter by priority (low, medium, high, critical)
- `assignee_id` (optional): Filter by assignee
- `creator_id` (optional): Filter by creator
- `search` (optional): Search in title and description
- `sort_by` (default: created_at): Sort field
- `sort_order` (default: desc): Sort direction (asc/desc)

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:5000/issues?status=open&priority=high&page=1"
```

Response: `200 OK`
```json
{
  "issues": [
    {
      "id": 1,
      "title": "Fix login bug",
      "description": "Users cannot login with special characters",
      "status": "open",
      "priority": "high",
      "version": 1,
      "creator": { "id": 1, "username": "alice", "email": "alice@example.com" },
      "assignee": { "id": 2, "username": "bob", "email": "bob@example.com" },
      "labels": [],
      "created_at": "2024-01-15T10:30:00",
      "updated_at": "2024-01-15T10:30:00",
      "resolved_at": null
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 45,
    "pages": 3
  }
}
```

#### GET /issues/{id}
Get a single issue with comments and labels.

Response: `200 OK`
```json
{
  "id": 1,
  "title": "Fix login bug",
  "description": "Users cannot login with special characters",
  "status": "open",
  "priority": "high",
  "version": 1,
  "creator": { "id": 1, "username": "alice", "email": "alice@example.com" },
  "assignee": { "id": 2, "username": "bob", "email": "bob@example.com" },
  "labels": [
    { "id": 1, "name": "bug", "color": "#d32f2f" }
  ],
  "comments": [
    {
      "id": 1,
      "body": "This is blocking production",
      "author": { "id": 1, "username": "alice", "email": "alice@example.com" },
      "created_at": "2024-01-15T10:35:00",
      "updated_at": "2024-01-15T10:35:00"
    }
  ],
  "created_at": "2024-01-15T10:30:00",
  "updated_at": "2024-01-15T10:30:00",
  "resolved_at": null
}
```

#### PATCH /issues/{id}
Update an issue with optimistic concurrency control.

**Important**: Include the `version` field to enable conflict detection. If the issue was modified by another request, you'll receive a 409 Conflict error.

```json
{
  "version": 1,
  "title": "Fix login bug with special chars",
  "status": "in_progress",
  "assignee_id": 3
}
```

Response: `200 OK` (same structure as GET)

Response on conflict: `409 Conflict`
```json
{
  "error": "Version conflict: issue has been modified"
}
```

#### GET /issues/{id}/timeline
Get complete issue history/timeline.

Response: `200 OK`
```json
{
  "issue_id": 1,
  "timeline": [
    {
      "id": 1,
      "action": "created",
      "change_data": { "title": "Fix login bug" },
      "changed_by": { "id": 1, "username": "alice", "email": "alice@example.com" },
      "created_at": "2024-01-15T10:30:00"
    },
    {
      "id": 2,
      "action": "status_changed",
      "change_data": { "old_status": "open", "new_status": "in_progress" },
      "changed_by": { "id": 1, "username": "alice", "email": "alice@example.com" },
      "created_at": "2024-01-15T10:35:00"
    }
  ]
}
```

#### POST /issues/bulk-status
Bulk update status for multiple issues with transaction support.

```json
{
  "issue_ids": [1, 2, 3, 4, 5],
  "status": "resolved"
}
```

Response: `200 OK`
```json
{
  "message": "Bulk status update completed",
  "updated_count": 5
}
```

#### POST /issues/import
Import issues from CSV file.

**CSV Format** (with headers):
```
title,description,priority,assignee_username
Critical bug in search,Search returns wrong results,critical,bob
Add dark mode,Implement dark mode UI,high,alice
Update docs,Update API documentation,low,charlie
```

**Request**:
```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -F "file=@issues.csv" \
  http://localhost:5000/issues/import
```

**Response**: `200 OK`
```json
{
  "message": "CSV import completed",
  "success_count": 3,
  "error_count": 1,
  "errors": [
    {
      "row": 5,
      "error": "Invalid priority: urgent",
      "data": {
        "title": "Invalid priority test",
        "priority": "urgent"
      }
    }
  ]
}
```

### Comment Endpoints

#### POST /issues/{id}/comments
Add a comment to an issue.

```json
{
  "body": "I can reproduce this on Firefox. It works on Chrome."
}
```

Response: `201 Created`
```json
{
  "id": 5,
  "body": "I can reproduce this on Firefox. It works on Chrome.",
  "author": { "id": 1, "username": "alice", "email": "alice@example.com" },
  "created_at": "2024-01-15T10:45:00",
  "updated_at": "2024-01-15T10:45:00"
}
```

#### GET /issues/{id}/comments
Get all comments for an issue.

Response: `200 OK`
```json
{
  "issue_id": 1,
  "comments": [
    {
      "id": 1,
      "body": "This is blocking production",
      "author": { "id": 1, "username": "alice", "email": "alice@example.com" },
      "created_at": "2024-01-15T10:35:00",
      "updated_at": "2024-01-15T10:35:00"
    }
  ]
}
```

### Label Endpoints

#### GET /labels
List all labels.

Response: `200 OK`
```json
{
  "labels": [
    { "id": 1, "name": "bug", "color": "#d32f2f" },
    { "id": 2, "name": "feature", "color": "#388e3c" },
    { "id": 3, "name": "documentation", "color": "#1976d2" }
  ]
}
```

#### POST /labels
Create a new label.

```json
{
  "name": "critical",
  "color": "#ff0000"
}
```

Response: `201 Created`
```json
{
  "id": 6,
  "name": "critical",
  "color": "#ff0000"
}
```

#### DELETE /labels/{id}
Delete a label.

Response: `200 OK`
```json
{
  "message": "Label deleted"
}
```

### Report Endpoints

#### GET /reports/top-assignees
Get top assignees by issue count and average resolution time.

Query Parameters:
- `limit` (default: 10): Number of top assignees to return
- `status` (optional): Filter by issue status

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:5000/reports/top-assignees?limit=5&status=resolved"
```

Response: `200 OK`
```json
{
  "top_assignees": [
    {
      "user_id": 2,
      "username": "bob",
      "email": "bob@example.com",
      "issue_count": 24,
      "avg_resolution_hours": 15.5
    },
    {
      "user_id": 3,
      "username": "charlie",
      "email": "charlie@example.com",
      "issue_count": 18,
      "avg_resolution_hours": 22.3
    }
  ]
}
```

#### GET /reports/latency
Get average issue resolution time.

Query Parameters:
- `status` (default: resolved): Filter by issue status
- `priority` (optional): Filter by priority

Response: `200 OK`
```json
{
  "latency": {
    "avg_resolution_hours": 18.5,
    "min_resolution_hours": 2.0,
    "max_resolution_hours": 120.0,
    "total_resolved": 42
  }
}
```

#### GET /reports/status-distribution
Get distribution of issues by status.

Response: `200 OK`
```json
{
  "distribution": {
    "open": 12,
    "in_progress": 8,
    "resolved": 42,
    "closed": 3
  }
}
```

## Advanced Features Explained

### Optimistic Concurrency Control

Issues include a `version` field for detecting conflicts when multiple users edit simultaneously:

1. User A fetches issue (version=1)
2. User B fetches issue (version=1)
3. User B updates issue → version becomes 2
4. User A tries to update with version=1 → **409 Conflict Error**
5. User A fetches fresh data and retries with correct version

This prevents lost updates without locking.

### Transactional Bulk Operations

Bulk status updates are fully transactional:
- All issues are updated together
- If any issue fails validation, the entire operation rolls back
- No partial updates occur

Example: Bulk close resolved issues
```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"issue_ids": [1,2,3], "status": "closed"}' \
  http://localhost:5000/issues/bulk-status
```

### CSV Import with Validation

Import supports:
- Batch creation of issues
- Validation of each row
- Detailed error reporting for failed rows
- Automatic user lookup by username

**Supported columns**: `title`, `description`, `priority`, `assignee_username`

### Complete Issue Timeline

The `/timeline` endpoint shows:
- Issue creation events
- Status changes with old/new values
- Assignments
- Comments
- Label additions/removals
- All changes timestamped and attributed to users

## Performance Considerations

### Indexes
Strategic indexes optimize common queries:
- `idx_creator_status`: Issues by creator and status
- `idx_assignee_status`: Issues by assignee and status
- `idx_created_at`: Issues ordered by creation
- `idx_issue_created`: Comments ordered by issue
- `idx_label_issues`: Labels across issues

### Pagination
Always paginate large result sets:
```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:5000/issues?page=2&per_page=50"
```

### Connection Pooling
The application uses SQLAlchemy's connection pooling. Configure in production:
```python
SQLALCHEMY_ENGINE_OPTIONS = {
    'poolclass': QueuePool,
    'pool_size': 20,
    'max_overflow': 40,
}
```

## Error Handling

The API returns consistent error responses:

```json
{
  "error": "Issue not found"
}
```

**HTTP Status Codes**:
- `200 OK`: Successful GET/PATCH
- `201 Created`: Successful POST
- `400 Bad Request`: Invalid input
- `401 Unauthorized`: Missing/invalid JWT
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `409 Conflict`: Optimistic concurrency conflict
- `500 Internal Server Error`: Server error

## Testing

### Manual Testing with cURL

1. **Register user**:
```bash
curl -X POST http://localhost:5000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"test","email":"test@example.com","password":"pass"}'
```

2. **Login and get token**:
```bash
curl -X POST http://localhost:5000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"pass"}'
```

3. **Create issue** (replace TOKEN):
```bash
TOKEN="your_jwt_token_here"
curl -X POST http://localhost:5000/issues \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Test issue","priority":"high"}'
```

### Using Postman

Import the API collection for easy testing:
1. Download Postman
2. Create new requests for each endpoint
3. Store JWT tokens in environment variables
4. Test the full workflow

## Deployment

### Production Checklist

1. **Change JWT_SECRET_KEY** in `.env`
2. **Use strong PostgreSQL password**
3. **Enable SSL/TLS** for all connections
4. **Set FLASK_ENV=production**
5. **Use production WSGI server** (Gunicorn, uWSGI)
6. **Enable request logging** and monitoring
7. **Set up database backups**
8. **Configure CORS** if needed

### Deploying with Gunicorn

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 run:app
```

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "run:app"]
```

Build and run:
```bash
docker build -t issue-management .
docker run -p 5000:5000 -e DATABASE_URL=... issue-management
```

## Troubleshooting

### Database Connection Error
- Check PostgreSQL is running
- Verify DATABASE_URL in `.env`
- Check username/password credentials

### JWT Token Expired
- Get a new token using `/auth/login`
- Token expires after 1 hour (configured in `config.py`)

### CSV Import Fails
- Verify CSV headers match expected columns
- Check for special characters requiring escaping
- Review error report for specific row failures

### Bulk Update Rolls Back
- Check all issues exist
- Verify new status is valid
- Review error message for specific constraint violation










