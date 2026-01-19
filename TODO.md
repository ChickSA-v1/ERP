# DataWeave ERP - Project Roadmap

## Overview

This document outlines the phased development plan for DataWeave ERP. Tasks are organized into Epics, Stories, and Subtasks with priority indicators.

**Priority Legend:**
- `P0` - Critical / Blocker
- `P1` - High priority
- `P2` - Medium priority
- `P3` - Nice to have

**Cost-Optimization Notes:**
- Using free/open-source tools wherever possible
- SQLite option for very small deployments
- Local LLM (Ollama) option to avoid API costs
- Self-hosted MinIO instead of cloud storage for development

---

## Phase 1: MVP (Weeks 1-4)

**Goal:** Core expense tracking with document upload, extraction, and basic dashboard.

### Epic 1.1: Project Setup & Infrastructure [P0]

#### Story 1.1.1: Repository Setup
- [x] Initialize repository structure
- [x] Create CLAUDE.md documentation
- [x] Create TODO.md (this file)
- [x] Create TESTING.md
- [ ] Create .gitignore
- [ ] Create .env.example
- [ ] Set up pre-commit hooks (ruff, prettier)

#### Story 1.1.2: Docker Development Environment
- [ ] Create backend Dockerfile (Python 3.11-slim for smaller image)
- [ ] Create frontend Dockerfile (Node 20-alpine)
- [ ] Create docker-compose.yml with:
  - [ ] PostgreSQL 15 (or SQLite for ultra-low-cost option)
  - [ ] Redis (or in-memory queue for single-server)
  - [ ] MinIO (local S3)
  - [ ] Backend (FastAPI)
  - [ ] Frontend (Next.js)
  - [ ] Celery worker
- [ ] Create Makefile with common commands
- [ ] Document local setup in CLAUDE.md

#### Story 1.1.3: Database Schema
- [ ] Set up SQLAlchemy 2.0 with async support
- [ ] Configure Alembic migrations
- [ ] Create initial migration with core tables:
  - [ ] users (id, email, hashed_password, role, is_active, created_at, updated_at)
  - [ ] documents (id, filename, original_filename, mime_type, file_size, storage_path, status, uploaded_by, created_at)
  - [ ] extractions (id, document_id, raw_json, confidence_score, model_version, status, reviewed_by, reviewed_at, created_at)
  - [ ] expenses (id, extraction_id, vendor_id, amount, currency, date, vat_amount, category_id, cost_center_id, description, status, created_at, updated_at)
  - [ ] vendors (id, name, normalized_name, created_at)
  - [ ] categories (id, name, parent_id, is_system, created_at)
  - [ ] cost_centers (id, name, code, is_active, created_at)
  - [ ] audit_logs (id, user_id, action, resource_type, resource_id, changes_json, ip_address, created_at)
- [ ] Create seed script with default categories and admin user

### Epic 1.2: Authentication & Authorization [P0]

#### Story 1.2.1: Backend Auth
- [ ] Implement password hashing (passlib + bcrypt)
- [ ] Implement JWT token generation/validation
- [ ] Create auth endpoints:
  - [ ] POST /v1/auth/login
  - [ ] POST /v1/auth/logout
  - [ ] POST /v1/auth/refresh
  - [ ] GET /v1/auth/me
- [ ] Implement auth middleware
- [ ] Create RBAC decorator for role checking

#### Story 1.2.2: Frontend Auth
- [ ] Create login page
- [ ] Implement auth context/provider
- [ ] Add protected route wrapper
- [ ] Handle token refresh
- [ ] Add logout functionality

### Epic 1.3: Document Upload & Storage [P0]

#### Story 1.3.1: Backend Upload
- [ ] Configure MinIO client
- [ ] Implement file upload endpoint:
  - [ ] POST /v1/documents/upload (multipart)
  - [ ] Validate file type (PDF, Excel, images)
  - [ ] Validate file size (max 50MB)
  - [ ] Generate UUID filename
  - [ ] Store in MinIO
  - [ ] Create document record
  - [ ] Queue extraction task
- [ ] Implement document listing (GET /v1/documents)
- [ ] Implement document download (presigned URLs)
- [ ] Implement document deletion (soft delete)

#### Story 1.3.2: Frontend Upload UI
- [ ] Create drag-and-drop upload zone component
- [ ] Add upload progress indicator
- [ ] Show upload success/error feedback
- [ ] Create document list view with:
  - [ ] Filename, upload date, status
  - [ ] Thumbnail preview (for images/PDFs)
  - [ ] Download link
  - [ ] Delete button

### Epic 1.4: Data Extraction Pipeline [P0]

#### Story 1.4.1: OCR Setup
- [ ] Install Tesseract in Docker image
- [ ] Install pdf2image + poppler
- [ ] Create OCR utility function
- [ ] Add language support (English + Arabic)

#### Story 1.4.2: Extraction Service
- [ ] Create extraction pipeline:
  - [ ] PDF: Extract text (PyPDF2), fall back to OCR if needed
  - [ ] Excel: Parse with openpyxl/pandas
  - [ ] Images: Direct OCR
- [ ] Implement LLM extraction (cost-optimized):
  - [ ] Primary: Local Ollama with llama3 or mistral (FREE)
  - [ ] Fallback: OpenAI GPT-3.5-turbo (cheap, ~$0.002/extraction)
  - [ ] Optional: Claude API for high-value documents
- [ ] Create extraction prompt template:
  ```
  Extract: vendor, date, amount, VAT, category, payment_method
  Return JSON with confidence scores per field
  ```
- [ ] Implement confidence scoring (0-1 per field)
- [ ] Flag low-confidence extractions for review

#### Story 1.4.3: Celery Task Integration
- [ ] Set up Celery with Redis broker
- [ ] Create extraction task:
  - [ ] Download document from MinIO
  - [ ] Run OCR if needed
  - [ ] Call extraction service
  - [ ] Save extraction record
  - [ ] Create expense record (if confidence > threshold)
  - [ ] Update document status
- [ ] Add retry logic with exponential backoff
- [ ] Implement dead letter queue for failures

#### Story 1.4.4: Duplicate Detection
- [ ] Implement fuzzy matching for:
  - [ ] Same vendor + same amount + date within 3 days
  - [ ] File hash comparison (exact duplicates)
- [ ] Flag potential duplicates in extraction
- [ ] Show warnings in review queue

### Epic 1.5: Review Workflow [P1]

#### Story 1.5.1: Review Queue Backend
- [ ] GET /v1/review/queue - List pending extractions
- [ ] GET /v1/review/{id} - Get extraction details
- [ ] PUT /v1/review/{id} - Update extracted fields
- [ ] POST /v1/review/{id}/approve - Approve and finalize expense
- [ ] POST /v1/review/{id}/reject - Reject extraction
- [ ] Track reviewer and timestamp in audit log

#### Story 1.5.2: Review Queue Frontend
- [ ] Create review queue page
- [ ] Show document preview alongside extraction
- [ ] Editable form for extracted fields:
  - [ ] Vendor (autocomplete from existing)
  - [ ] Amount + Currency
  - [ ] Date
  - [ ] VAT amount
  - [ ] Category (dropdown)
  - [ ] Cost center (dropdown)
  - [ ] Notes
- [ ] Highlight low-confidence fields
- [ ] Approve/Reject buttons
- [ ] Keyboard shortcuts for fast review

### Epic 1.6: Basic Dashboard [P1]

#### Story 1.6.1: Dashboard Backend
- [ ] GET /v1/dashboard/summary - KPIs:
  - [ ] MTD spend
  - [ ] Last month spend
  - [ ] Pending review count
  - [ ] Documents processed today
- [ ] GET /v1/dashboard/spend-over-time - Time series data
- [ ] GET /v1/dashboard/category-breakdown - Pie chart data
- [ ] GET /v1/dashboard/top-vendors - Top 10 by spend

#### Story 1.6.2: Dashboard Frontend
- [ ] Create dashboard layout with:
  - [ ] KPI cards (spend, pending, trends)
  - [ ] Spend over time chart (line/bar)
  - [ ] Category breakdown (donut chart)
  - [ ] Top vendors list
- [ ] Add date range picker (MTD, last month, custom)
- [ ] Responsive design for mobile

### Epic 1.7: Export [P1]

#### Story 1.7.1: CSV Export
- [ ] GET /v1/reports/expenses/export?format=csv
- [ ] Apply same filters as list view
- [ ] Include all expense fields
- [ ] Handle large exports (streaming)

#### Story 1.7.2: Export UI
- [ ] Add export button to expenses list
- [ ] Show download progress for large exports

---

## Phase 2: Version 1.0 (Weeks 5-8)

**Goal:** Full dashboard with forecasting, alerts, and email ingestion.

### Epic 2.1: Advanced Dashboard [P1]

#### Story 2.1.1: Forecasting Engine
- [ ] Implement simple forecasting:
  - [ ] Linear regression on historical spend
  - [ ] Seasonality detection (monthly patterns)
  - [ ] Confidence intervals (90%)
- [ ] GET /v1/dashboard/forecast:
  - [ ] Next 4-12 weeks projection
  - [ ] Base/Conservative/Aggressive scenarios
- [ ] Add cash runway calculation (if bank balance provided)

#### Story 2.1.2: Alerts System
- [ ] Define alert types:
  - [ ] Spend spike (>50% vs previous period)
  - [ ] Missing receipt (expense without document)
  - [ ] Duplicate detected
  - [ ] Budget threshold (if budgets exist)
  - [ ] Upcoming recurring expense
- [ ] Create alerts table
- [ ] Background task to generate alerts daily
- [ ] GET /v1/alerts - List active alerts
- [ ] PUT /v1/alerts/{id}/dismiss - Dismiss alert

#### Story 2.1.3: Dashboard Enhancements
- [ ] Forecast chart with scenario toggles
- [ ] Alerts panel
- [ ] Vendor drill-down
- [ ] Category drill-down
- [ ] Budget vs Actual (placeholder for budgets)

### Epic 2.2: Email Ingestion [P2]

#### Story 2.2.1: Email Polling Service
- [ ] Configure IMAP connection
- [ ] Create email polling task (run every 5 minutes)
- [ ] Parse email for:
  - [ ] Attachments (PDF, images, Excel)
  - [ ] Inline expense details
- [ ] Create document records from attachments
- [ ] Queue extraction tasks
- [ ] Mark email as processed

#### Story 2.2.2: Email Management UI
- [ ] Show email-sourced documents with email context
- [ ] Link back to original email thread
- [ ] Allow re-processing of emails

### Epic 2.3: HR Module (Basic) [P2]

#### Story 2.3.1: Employee Directory
- [ ] Create employees table:
  - [ ] id, name, email, department, cost_center_id, hire_date, salary_estimate, is_active
- [ ] CRUD endpoints for employees
- [ ] Link expenses to employees (optional)

#### Story 2.3.2: HR Dashboard
- [ ] Headcount by department
- [ ] Payroll estimate (sum of salaries)
- [ ] Employee cost trends
- [ ] New hires / departures

### Epic 2.4: Reporting [P2]

#### Story 2.4.1: Report Builder
- [ ] Monthly expense summary report
- [ ] Vendor analysis report
- [ ] Category trends report
- [ ] PDF export with charts

#### Story 2.4.2: Scheduled Reports
- [ ] Define report schedules
- [ ] Email delivery of reports
- [ ] Report history

---

## Phase 3: vNext (Future)

### Epic 3.1: Advanced Integrations [P3]

#### Story 3.1.1: Gmail API Integration
- [ ] OAuth 2.0 setup
- [ ] Read-only inbox access
- [ ] Better email threading
- [ ] Expense-related email detection

#### Story 3.1.2: Bank Integration
- [ ] Plaid/Lean integration for bank feeds
- [ ] Auto-reconciliation
- [ ] Real-time cash position

#### Story 3.1.3: Accounting System Sync
- [ ] QuickBooks integration
- [ ] Xero integration
- [ ] Journal entry generation

### Epic 3.2: Advanced Analytics [P3]

#### Story 3.2.1: ML-based Forecasting
- [ ] Prophet or neural network forecasting
- [ ] Anomaly detection
- [ ] Category prediction improvement

#### Story 3.2.2: Custom Dashboards
- [ ] Drag-and-drop dashboard builder
- [ ] Custom metrics
- [ ] Saved views per user

### Epic 3.3: Mobile App [P3]

#### Story 3.3.1: Receipt Capture
- [ ] React Native or PWA
- [ ] Camera capture
- [ ] Quick expense entry
- [ ] Approval workflow

### Epic 3.4: Multi-tenancy [P3]

#### Story 3.4.1: Organization Support
- [ ] Multiple organizations
- [ ] Organization-level settings
- [ ] Cross-org reporting (parent company)

### Epic 3.5: Compliance [P3]

#### Story 3.5.1: ZATCA Integration
- [ ] Saudi e-invoicing compliance
- [ ] QR code generation
- [ ] Reporting requirements

---

## Technical Debt & Improvements

### Infrastructure
- [ ] Add Kubernetes manifests for production scaling
- [ ] Implement blue-green deployments
- [ ] Set up CI/CD pipeline (GitHub Actions)
- [ ] Add Terraform for GCP infrastructure

### Performance
- [ ] Implement Redis caching for dashboard
- [ ] Add database query optimization
- [ ] Implement connection pooling tuning
- [ ] Add CDN for static assets

### Security
- [ ] Add rate limiting
- [ ] Implement CSRF protection
- [ ] Add security headers
- [ ] Schedule penetration testing
- [ ] Add 2FA support

### Observability
- [ ] Set up Prometheus metrics
- [ ] Configure Grafana dashboards
- [ ] Add distributed tracing (OpenTelemetry)
- [ ] Implement alerting rules

---

## Cost Optimization Strategies

### Development Phase
| Resource | Low-Cost Option | Notes |
|----------|----------------|-------|
| LLM Extraction | Ollama (local, free) | Use llama3 or mistral |
| Database | SQLite | For single-user testing |
| Storage | Local filesystem | Mount volume |
| Queue | In-memory | For development only |

### Production (Small Scale)
| Resource | Low-Cost Option | Monthly Cost |
|----------|----------------|--------------|
| Compute | Single VM (e2-medium) | ~$25/month |
| Database | Cloud SQL (db-f1-micro) | ~$10/month |
| Storage | GCS (10GB) | ~$0.50/month |
| LLM | GPT-3.5-turbo (~1000 docs) | ~$2/month |
| **Total** | | **~$40/month** |

### Production (Medium Scale)
| Resource | Option | Monthly Cost |
|----------|--------|--------------|
| Compute | 2x e2-medium (auto-scale) | ~$50/month |
| Database | Cloud SQL (db-g1-small) | ~$25/month |
| Storage | GCS (100GB) | ~$2/month |
| Redis | Memorystore (1GB) | ~$30/month |
| LLM | GPT-3.5-turbo (~5000 docs) | ~$10/month |
| **Total** | | **~$120/month** |

---

## Sprint Planning

### Sprint 1 (Week 1-2): Foundation
- [ ] Complete Epic 1.1 (Project Setup)
- [ ] Complete Epic 1.2 (Authentication)
- [ ] Start Epic 1.3 (Document Upload)

### Sprint 2 (Week 2-3): Core Pipeline
- [ ] Complete Epic 1.3 (Document Upload)
- [ ] Complete Epic 1.4 (Extraction Pipeline)
- [ ] Start Epic 1.5 (Review Workflow)

### Sprint 3 (Week 3-4): MVP Completion
- [ ] Complete Epic 1.5 (Review Workflow)
- [ ] Complete Epic 1.6 (Basic Dashboard)
- [ ] Complete Epic 1.7 (Export)
- [ ] MVP testing and bug fixes

### Sprint 4-6 (Week 5-8): v1.0
- [ ] Complete Epic 2.1 (Advanced Dashboard)
- [ ] Complete Epic 2.2 (Email Ingestion)
- [ ] Start Epic 2.3 (HR Module)
- [ ] v1.0 testing and documentation

---

## Definition of Done

A task is considered "Done" when:
1. Code is written and follows coding conventions
2. Unit tests are written and passing
3. Integration tests are passing (if applicable)
4. Code is reviewed and approved
5. Documentation is updated
6. No new linting errors
7. Feature is deployed to staging and verified
8. Product owner accepts the feature

---

## Notes

- This roadmap is a living document; update as priorities change
- Focus on MVP first; resist scope creep
- Prioritize user feedback over feature completeness
- Keep cost optimization in mind at every decision
