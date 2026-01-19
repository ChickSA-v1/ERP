# DataWeave ERP - Internal Finance & HR Platform

## Project Overview

DataWeave ERP is an internal web application for managing HR, Finance, and Accounting insights. It consolidates financial and HR data from multiple sources (PDFs, Excel files, emails) into a unified platform with CEO-level dashboards, audit trails, and forecasting capabilities.

### Core Capabilities
- **Document Ingestion:** Upload and process PDFs (invoices, receipts, bank statements), Excel files (expenses, payroll, budgets), and emails
- **Intelligent Extraction:** OCR + LLM-powered data extraction with confidence scoring
- **Human Review Workflow:** Queue-based review for low-confidence extractions
- **CEO Dashboard:** Real-time financial visibility with forecasting and alerts
- **HR Visibility:** Headcount, payroll estimates, employee costs
- **Full Auditability:** Every number traces back to source documents

---

## Architecture

### System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Load Balancer (nginx)                          │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                    ┌─────────────────┴─────────────────┐
                    ▼                                   ▼
┌──────────────────────────────┐       ┌──────────────────────────────┐
│     Frontend (Next.js)       │       │     Backend API (FastAPI)    │
│   - Dashboard UI             │       │   - REST API                 │
│   - Document Upload          │       │   - WebSocket (notifications)│
│   - Review Workflow          │       │   - Auth middleware          │
└──────────────────────────────┘       └──────────────────────────────┘
                                                  │
                    ┌─────────────────────────────┼─────────────────────────────┐
                    │                             │                             │
                    ▼                             ▼                             ▼
┌──────────────────────────┐   ┌──────────────────────────┐   ┌──────────────────────────┐
│    PostgreSQL 15         │   │    Redis                 │   │    MinIO (S3)            │
│  - Normalized data       │   │  - Task queue            │   │  - Document storage      │
│  - JSONB for extractions │   │  - Cache                 │   │  - Audit attachments     │
│  - Audit logs            │   │  - Session store         │   │                          │
└──────────────────────────┘   └──────────────────────────┘   └──────────────────────────┘
                                          │
                                          ▼
                              ┌──────────────────────────┐
                              │    Celery Workers        │
                              │  - OCR processing        │
                              │  - LLM extraction        │
                              │  - Email polling         │
                              │  - Report generation     │
                              └──────────────────────────┘
```

### Data Flow

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Upload    │───▶│   Queue     │───▶│   Extract   │───▶│   Review    │
│  Document   │    │  (Celery)   │    │  (OCR+LLM)  │    │  Workflow   │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
                                                                │
                                                                ▼
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  Dashboard  │◀───│  Analytics  │◀───│   Store     │◀───│   Approve   │
│   Display   │    │   Engine    │    │  (Postgres) │    │  & Persist  │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
```

---

## Tech Stack

### Backend
| Component | Technology | Rationale |
|-----------|------------|-----------|
| Framework | FastAPI 0.109+ | Async support, auto OpenAPI docs, Pydantic validation |
| Database | PostgreSQL 15 | JSONB for flexible data, strong ACID, audit capabilities |
| ORM | SQLAlchemy 2.0 + Alembic | Async support, mature migrations |
| Queue | Celery 5.3 + Redis | Battle-tested, easy scaling, task chaining |
| Storage | MinIO | S3-compatible, self-hosted dev, GCS/S3 prod |
| OCR | Tesseract + pdf2image | Free, accurate for printed docs |
| LLM Extraction | OpenAI/Claude API | Structured extraction, configurable |
| Auth | python-jose + passlib | JWT tokens, bcrypt hashing |

### Frontend
| Component | Technology | Rationale |
|-----------|------------|-----------|
| Framework | Next.js 14 | App router, RSC, API routes |
| Language | TypeScript | Type safety, better DX |
| Styling | Tailwind CSS | Utility-first, rapid development |
| Components | shadcn/ui | Accessible, customizable |
| Charts | Recharts | Composable, responsive |
| State | TanStack Query | Server state management |
| Forms | React Hook Form + Zod | Validation, performance |

### Infrastructure
| Component | Technology | Rationale |
|-----------|------------|-----------|
| Container | Docker + Compose | Consistent environments |
| Reverse Proxy | nginx | SSL termination, static files |
| Secrets | Docker secrets / GCP Secret Manager | Secure credential management |
| Monitoring | Prometheus + Grafana (optional) | Metrics and alerting |
| Logging | structlog | JSON structured logs |

---

## Folder Structure

```
/
├── CLAUDE.md                    # This file
├── TODO.md                      # Project roadmap and tasks
├── TESTING.md                   # Testing strategy
├── docker-compose.yml           # Local development environment
├── docker-compose.prod.yml      # Production configuration
├── .env.example                 # Environment template
├── .gitignore
├── Makefile                     # Common commands
│
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml           # Poetry dependencies
│   ├── poetry.lock
│   ├── alembic.ini
│   ├── alembic/
│   │   └── versions/            # Database migrations
│   │
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI application entry
│   │   ├── config.py            # Settings management
│   │   │
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── deps.py          # Dependency injection
│   │   │   ├── v1/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── router.py    # API router aggregation
│   │   │   │   ├── auth.py
│   │   │   │   ├── documents.py
│   │   │   │   ├── expenses.py
│   │   │   │   ├── dashboard.py
│   │   │   │   ├── review.py
│   │   │   │   ├── categories.py
│   │   │   │   ├── vendors.py
│   │   │   │   ├── users.py
│   │   │   │   └── reports.py
│   │   │   └── websocket.py     # Real-time notifications
│   │   │
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── security.py      # JWT, password hashing
│   │   │   ├── exceptions.py    # Custom exceptions
│   │   │   └── logging.py       # Structured logging setup
│   │   │
│   │   ├── db/
│   │   │   ├── __init__.py
│   │   │   ├── session.py       # Database connection
│   │   │   ├── base.py          # SQLAlchemy base
│   │   │   └── seed.py          # Seed data
│   │   │
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── expense.py
│   │   │   ├── vendor.py
│   │   │   ├── document.py
│   │   │   ├── extraction.py
│   │   │   ├── category.py
│   │   │   ├── cost_center.py
│   │   │   ├── employee.py
│   │   │   └── audit_log.py
│   │   │
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── expense.py
│   │   │   ├── document.py
│   │   │   ├── dashboard.py
│   │   │   └── common.py        # Pagination, filters
│   │   │
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── document_service.py
│   │   │   ├── extraction_service.py
│   │   │   ├── expense_service.py
│   │   │   ├── analytics_service.py
│   │   │   ├── forecast_service.py
│   │   │   └── email_service.py
│   │   │
│   │   ├── workers/
│   │   │   ├── __init__.py
│   │   │   ├── celery_app.py
│   │   │   ├── tasks/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── ocr_task.py
│   │   │   │   ├── extraction_task.py
│   │   │   │   ├── email_task.py
│   │   │   │   └── report_task.py
│   │   │   └── pipelines/
│   │   │       ├── __init__.py
│   │   │       ├── pdf_pipeline.py
│   │   │       ├── excel_pipeline.py
│   │   │       └── email_pipeline.py
│   │   │
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── currency.py
│   │       ├── dates.py
│   │       └── validators.py
│   │
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py
│       ├── unit/
│       ├── integration/
│       └── fixtures/
│
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.ts
│   ├── next.config.js
│   │
│   ├── public/
│   │   └── assets/
│   │
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx
│   │   │   ├── (auth)/
│   │   │   │   ├── login/
│   │   │   │   └── layout.tsx
│   │   │   ├── (dashboard)/
│   │   │   │   ├── layout.tsx
│   │   │   │   ├── page.tsx           # Main dashboard
│   │   │   │   ├── expenses/
│   │   │   │   ├── documents/
│   │   │   │   ├── review/
│   │   │   │   ├── reports/
│   │   │   │   ├── settings/
│   │   │   │   └── hr/
│   │   │   └── api/
│   │   │       └── auth/
│   │   │
│   │   ├── components/
│   │   │   ├── ui/                    # shadcn components
│   │   │   ├── layout/
│   │   │   │   ├── Sidebar.tsx
│   │   │   │   ├── Header.tsx
│   │   │   │   └── Footer.tsx
│   │   │   ├── dashboard/
│   │   │   │   ├── KPICard.tsx
│   │   │   │   ├── SpendChart.tsx
│   │   │   │   ├── CategoryBreakdown.tsx
│   │   │   │   ├── ForecastChart.tsx
│   │   │   │   └── AlertsPanel.tsx
│   │   │   ├── documents/
│   │   │   │   ├── UploadZone.tsx
│   │   │   │   └── DocumentList.tsx
│   │   │   ├── review/
│   │   │   │   ├── ReviewQueue.tsx
│   │   │   │   └── ExtractionEditor.tsx
│   │   │   └── common/
│   │   │       ├── DataTable.tsx
│   │   │       ├── DateRangePicker.tsx
│   │   │       └── ExportButton.tsx
│   │   │
│   │   ├── lib/
│   │   │   ├── api.ts               # API client
│   │   │   ├── auth.ts              # Auth utilities
│   │   │   ├── utils.ts
│   │   │   └── constants.ts
│   │   │
│   │   ├── hooks/
│   │   │   ├── useExpenses.ts
│   │   │   ├── useDashboard.ts
│   │   │   └── useDocuments.ts
│   │   │
│   │   └── types/
│   │       ├── api.ts
│   │       ├── expense.ts
│   │       └── dashboard.ts
│   │
│   └── tests/
│       ├── unit/
│       └── e2e/
│
├── docs/
│   ├── api/                         # API documentation
│   ├── deployment/                  # Deployment guides
│   └── architecture/                # Architecture decision records
│
├── scripts/
│   ├── setup.sh                     # Initial setup
│   ├── seed.py                      # Database seeding
│   └── backup.sh                    # Backup utilities
│
└── infra/
    ├── terraform/                   # GCP infrastructure (optional)
    └── k8s/                         # Kubernetes manifests (future)
```

---

## Local Development Setup

### Prerequisites
- Docker Desktop 4.x+
- Node.js 20+ (for frontend development outside container)
- Python 3.11+ (for backend development outside container)
- Make (optional but recommended)

### Quick Start

```bash
# 1. Clone and enter the repository
cd /path/to/ERP

# 2. Copy environment template
cp .env.example .env

# 3. Start all services
make up
# or: docker-compose up -d

# 4. Run database migrations
make migrate
# or: docker-compose exec backend alembic upgrade head

# 5. Seed initial data (categories, admin user)
make seed
# or: docker-compose exec backend python -m app.db.seed

# 6. Access the application
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
# MinIO Console: http://localhost:9001 (admin/adminpassword)
```

### Available Make Commands

```bash
make up              # Start all services
make down            # Stop all services
make restart         # Restart all services
make logs            # View logs (all services)
make logs-api        # View backend logs
make logs-worker     # View Celery worker logs

make migrate         # Run database migrations
make migrate-create  # Create new migration (NAME=migration_name)
make seed            # Seed database with initial data
make reset-db        # Reset database (WARNING: destroys data)

make test            # Run all tests
make test-unit       # Run unit tests
make test-int        # Run integration tests
make test-cov        # Run tests with coverage

make lint            # Run linters
make format          # Auto-format code

make shell-api       # Open shell in backend container
make shell-db        # Open psql shell

make build           # Rebuild containers
make clean           # Remove containers and volumes
```

### Environment Variables

Key environment variables (see `.env.example` for full list):

```bash
# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/dataweave

# Redis
REDIS_URL=redis://redis:6379/0

# MinIO/S3
S3_ENDPOINT=http://minio:9000
S3_ACCESS_KEY=minioadmin
S3_SECRET_KEY=minioadmin
S3_BUCKET=documents

# Security
SECRET_KEY=your-secret-key-change-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=60

# LLM Extraction (choose one)
OPENAI_API_KEY=sk-...
# or
ANTHROPIC_API_KEY=sk-ant-...

# Email Ingestion (MVP: forwarding)
EMAIL_IMAP_HOST=imap.gmail.com
EMAIL_IMAP_USER=expenses@yourdomain.com
EMAIL_IMAP_PASSWORD=app-specific-password
EMAIL_POLL_INTERVAL=300  # seconds

# Feature Flags
ENABLE_EMAIL_INGESTION=false
ENABLE_FORECASTING=true
```

---

## Coding Conventions

### Backend (Python)

**Style:**
- Follow PEP 8 with max line length of 100
- Use type hints everywhere
- Docstrings for public functions (Google style)
- Use `ruff` for linting and formatting

**Naming:**
```python
# Files: snake_case
expense_service.py

# Classes: PascalCase
class ExpenseService:

# Functions/methods: snake_case
def calculate_burn_rate():

# Constants: SCREAMING_SNAKE_CASE
MAX_UPLOAD_SIZE = 50 * 1024 * 1024

# Private: leading underscore
def _internal_helper():
```

**Async patterns:**
```python
# Prefer async for I/O operations
async def get_expense(db: AsyncSession, expense_id: UUID) -> Expense | None:
    result = await db.execute(
        select(Expense).where(Expense.id == expense_id)
    )
    return result.scalar_one_or_none()

# Use run_in_executor for blocking operations
async def process_pdf(file_path: str) -> dict:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _sync_process_pdf, file_path)
```

**Error handling:**
```python
# Use custom exceptions
from app.core.exceptions import DocumentNotFoundError, ExtractionFailedError

# Always log with context
logger.error(
    "extraction_failed",
    document_id=str(document_id),
    error=str(e),
    exc_info=True
)

# Return meaningful error responses
raise HTTPException(
    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
    detail={"code": "EXTRACTION_FAILED", "message": "Could not extract data from document"}
)
```

### Frontend (TypeScript)

**Style:**
- ESLint + Prettier for formatting
- Strict TypeScript (no `any`)
- Functional components with hooks

**Naming:**
```typescript
// Files: PascalCase for components, camelCase for utilities
SpendChart.tsx
useExpenses.ts

// Components: PascalCase
export function SpendChart({ data }: SpendChartProps) {}

// Hooks: use prefix
export function useExpenses(filters: ExpenseFilters) {}

// Types: PascalCase with descriptive names
interface ExpenseFilters {
  startDate: Date;
  endDate: Date;
  categoryId?: string;
}

// Constants: SCREAMING_SNAKE_CASE
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL;
```

**Component structure:**
```typescript
// 1. Imports (external, then internal, then types)
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';

import { Card } from '@/components/ui/card';
import { formatCurrency } from '@/lib/utils';

import type { Expense } from '@/types/expense';

// 2. Types
interface ExpenseCardProps {
  expense: Expense;
  onEdit: (id: string) => void;
}

// 3. Component
export function ExpenseCard({ expense, onEdit }: ExpenseCardProps) {
  // Hooks first
  const [isExpanded, setIsExpanded] = useState(false);

  // Derived state
  const formattedAmount = formatCurrency(expense.amount, 'SAR');

  // Event handlers
  const handleClick = () => setIsExpanded(!isExpanded);

  // Render
  return (
    <Card onClick={handleClick}>
      {/* ... */}
    </Card>
  );
}
```

---

## Git Workflow

### Branch Naming
```
feature/DW-123-add-expense-upload
bugfix/DW-456-fix-date-parsing
hotfix/DW-789-critical-auth-fix
chore/update-dependencies
docs/api-documentation
```

### Commit Messages
Follow Conventional Commits:
```
feat(expenses): add bulk upload functionality

- Support CSV and Excel file uploads
- Add progress indicator for large files
- Implement validation errors display

Closes DW-123
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation only
- `style`: Code style (formatting, semicolons)
- `refactor`: Code change that neither fixes a bug nor adds a feature
- `perf`: Performance improvement
- `test`: Adding or updating tests
- `chore`: Build process or auxiliary tool changes

### Pull Request Process
1. Create branch from `main`
2. Write code with tests
3. Ensure all tests pass locally
4. Create PR with description template
5. Request review from at least one team member
6. Address review comments
7. Squash and merge after approval

---

## Security & Data Handling

### Authentication & Authorization

**JWT-based authentication:**
- Access tokens: 60-minute expiry
- Refresh tokens: 7-day expiry (stored in httpOnly cookies)
- Token rotation on refresh

**Role-Based Access Control (RBAC):**
```
ADMIN       - Full access, user management
FINANCE     - All financial data, approve expenses
MANAGER     - View dashboard, manage team expenses
ANALYST     - View-only dashboard access
REVIEWER    - Review queue access only
```

**Permission matrix:**
| Action | Admin | Finance | Manager | Analyst | Reviewer |
|--------|-------|---------|---------|---------|----------|
| View dashboard | ✓ | ✓ | ✓ | ✓ | ✗ |
| Upload documents | ✓ | ✓ | ✓ | ✗ | ✗ |
| Review extractions | ✓ | ✓ | ✓ | ✗ | ✓ |
| Approve expenses | ✓ | ✓ | ✗ | ✗ | ✗ |
| Export data | ✓ | ✓ | ✓ | ✓ | ✗ |
| Manage users | ✓ | ✗ | ✗ | ✗ | ✗ |
| View audit logs | ✓ | ✓ | ✗ | ✗ | ✗ |

### Data Security

**Encryption:**
- Data at rest: PostgreSQL with encrypted storage
- Data in transit: TLS 1.3 for all connections
- Sensitive fields: Application-level encryption for PII

**Document handling:**
- Files stored with random UUIDs (no original filenames exposed)
- Presigned URLs for downloads (5-minute expiry)
- Virus scanning before processing (ClamAV in production)

**Secrets management:**
- Development: `.env` files (gitignored)
- Production: GCP Secret Manager or HashiCorp Vault
- No secrets in logs or error messages

### Audit Logging

Every mutation is logged:
```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "user_id": "uuid",
  "action": "expense.approve",
  "resource_type": "expense",
  "resource_id": "uuid",
  "changes": {
    "status": {"old": "pending", "new": "approved"}
  },
  "ip_address": "192.168.1.1",
  "user_agent": "Mozilla/5.0..."
}
```

### Data Retention

| Data Type | Retention | Notes |
|-----------|-----------|-------|
| Expenses | 7 years | Legal requirement |
| Documents | 7 years | With expenses |
| Audit logs | 3 years | Compliance |
| Sessions | 30 days | Auto-cleanup |
| Temp files | 24 hours | Processing artifacts |

---

## API Design

### Base URL
```
Production: https://api.dataweave.internal/v1
Development: http://localhost:8000/v1
```

### Response Format
```json
{
  "success": true,
  "data": { ... },
  "meta": {
    "page": 1,
    "per_page": 20,
    "total": 150,
    "total_pages": 8
  }
}
```

Error response:
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid date range",
    "details": [
      {"field": "start_date", "message": "Must be before end_date"}
    ]
  }
}
```

### Key Endpoints

```
# Authentication
POST   /v1/auth/login
POST   /v1/auth/refresh
POST   /v1/auth/logout

# Documents
POST   /v1/documents/upload
GET    /v1/documents
GET    /v1/documents/{id}
GET    /v1/documents/{id}/download
DELETE /v1/documents/{id}

# Expenses
GET    /v1/expenses
GET    /v1/expenses/{id}
PUT    /v1/expenses/{id}
DELETE /v1/expenses/{id}

# Review Queue
GET    /v1/review/queue
POST   /v1/review/{extraction_id}/approve
POST   /v1/review/{extraction_id}/reject

# Dashboard
GET    /v1/dashboard/summary
GET    /v1/dashboard/spend-over-time
GET    /v1/dashboard/category-breakdown
GET    /v1/dashboard/forecast
GET    /v1/dashboard/alerts

# Reports
GET    /v1/reports/expenses/export?format=csv
GET    /v1/reports/expenses/export?format=pdf
```

---

## Observability

### Logging

Structured JSON logging with correlation IDs:
```python
import structlog

logger = structlog.get_logger()

logger.info(
    "document_uploaded",
    document_id=str(document.id),
    file_size=file_size,
    mime_type=mime_type,
    user_id=str(current_user.id)
)
```

Log levels:
- `DEBUG`: Detailed diagnostic info
- `INFO`: Normal operations (uploads, approvals)
- `WARNING`: Recoverable issues (retry, degraded service)
- `ERROR`: Failures requiring attention
- `CRITICAL`: System-wide failures

### Metrics

Key metrics to track:
- `http_requests_total` (method, endpoint, status)
- `http_request_duration_seconds`
- `document_processing_duration_seconds`
- `extraction_confidence_score`
- `review_queue_size`
- `celery_task_duration_seconds`

### Health Checks

```
GET /health          # Basic liveness
GET /health/ready    # Readiness (DB, Redis, MinIO)
GET /health/detailed # Full component status (admin only)
```

---

## Deployment

### Development
```bash
docker-compose up -d
```

### Staging/Production

**Option 1: Docker Compose (simple)**
```bash
docker-compose -f docker-compose.prod.yml up -d
```

**Option 2: Kubernetes (scalable)**
See `/infra/k8s/` for manifests.

**Option 3: GCP Cloud Run (serverless)**
See `/docs/deployment/cloud-run.md` for guide.

### Environment Checklist

Before deploying:
- [ ] Generate strong `SECRET_KEY`
- [ ] Configure production database (Cloud SQL)
- [ ] Set up GCS bucket for documents
- [ ] Configure SMTP for notifications
- [ ] Enable SSL/TLS
- [ ] Set up monitoring and alerting
- [ ] Configure backup schedule
- [ ] Review and test RBAC

---

## Troubleshooting

### Common Issues

**Container won't start:**
```bash
# Check logs
docker-compose logs <service>

# Rebuild
docker-compose build --no-cache <service>
```

**Database connection issues:**
```bash
# Verify PostgreSQL is running
docker-compose exec db pg_isready

# Check connection from backend
docker-compose exec backend python -c "from app.db.session import engine; print(engine.url)"
```

**Celery tasks not processing:**
```bash
# Check worker logs
docker-compose logs worker

# Verify Redis connection
docker-compose exec worker celery -A app.workers.celery_app inspect ping
```

**Document processing fails:**
```bash
# Check Tesseract installation
docker-compose exec worker tesseract --version

# Verify MinIO connection
docker-compose exec backend python -c "from app.services.storage import storage; print(storage.health_check())"
```

---

## Contributing

1. Read this document thoroughly
2. Check `TODO.md` for current priorities
3. Pick a task and create a branch
4. Write tests alongside code
5. Update documentation as needed
6. Submit PR with clear description

Questions? Contact the tech lead or post in #dataweave-erp Slack channel.
