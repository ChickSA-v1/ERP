# DataWeave ERP - Testing Strategy

## Overview

This document outlines the comprehensive testing strategy for DataWeave ERP. Testing is critical for maintaining data accuracy, security, and system reliability - especially for a financial application where errors have real business impact.

---

## Test Pyramid

```
                    ┌───────────────┐
                    │     E2E       │  ~10% of tests
                    │   (Cypress)   │  Slowest, most realistic
                    ├───────────────┤
                    │  Integration  │  ~30% of tests
                    │   (pytest)    │  API + DB + Services
                    ├───────────────┤
                    │     Unit      │  ~60% of tests
                    │   (pytest)    │  Fast, isolated
                    └───────────────┘
```

---

## 1. Unit Tests

### Backend (Python/pytest)

**Location:** `backend/tests/unit/`

#### Services to Test

**Extraction Service** (`test_extraction_service.py`)
```python
# Test cases:
- test_extract_vendor_from_text_exact_match
- test_extract_vendor_from_text_fuzzy_match
- test_extract_amount_with_currency_symbol
- test_extract_amount_without_currency
- test_extract_date_various_formats
- test_extract_vat_percentage
- test_extract_vat_absolute_amount
- test_confidence_score_calculation
- test_low_confidence_threshold_flagging
- test_arabic_text_extraction
- test_mixed_language_extraction
```

**Duplicate Detection** (`test_duplicate_detection.py`)
```python
# Test cases:
- test_exact_duplicate_same_hash
- test_fuzzy_duplicate_same_vendor_amount_date
- test_fuzzy_duplicate_date_within_threshold
- test_not_duplicate_different_vendor
- test_not_duplicate_different_amount
- test_not_duplicate_date_too_far
```

**Currency Utilities** (`test_currency.py`)
```python
# Test cases:
- test_format_sar_amount
- test_format_usd_amount
- test_parse_amount_with_commas
- test_parse_amount_with_arabic_numerals
- test_currency_conversion_sar_to_usd
- test_invalid_amount_handling
```

**Date Utilities** (`test_dates.py`)
```python
# Test cases:
- test_parse_date_iso_format
- test_parse_date_european_format
- test_parse_date_us_format
- test_parse_date_arabic_format
- test_parse_date_hijri_calendar
- test_date_range_validation
- test_fiscal_year_calculation
```

**Forecast Service** (`test_forecast_service.py`)
```python
# Test cases:
- test_linear_regression_forecast
- test_seasonality_detection_monthly
- test_forecast_with_insufficient_data
- test_confidence_interval_calculation
- test_scenario_base_calculation
- test_scenario_conservative_calculation
- test_scenario_aggressive_calculation
- test_cash_runway_calculation
```

**Analytics Service** (`test_analytics_service.py`)
```python
# Test cases:
- test_calculate_mtd_spend
- test_calculate_burn_rate
- test_category_breakdown_percentages
- test_vendor_ranking
- test_time_series_aggregation_weekly
- test_time_series_aggregation_monthly
- test_comparison_vs_previous_period
```

#### Models to Test

**Expense Model** (`test_expense_model.py`)
```python
# Test cases:
- test_expense_creation_with_required_fields
- test_expense_validation_positive_amount
- test_expense_validation_valid_date
- test_expense_soft_delete
- test_expense_audit_trail
- test_expense_relationships
```

**User Model** (`test_user_model.py`)
```python
# Test cases:
- test_user_password_hashing
- test_user_password_verification
- test_user_role_assignment
- test_user_deactivation
```

### Frontend (TypeScript/Vitest)

**Location:** `frontend/tests/unit/`

**Utility Functions** (`utils.test.ts`)
```typescript
// Test cases:
- formatCurrency: formats SAR correctly
- formatCurrency: handles negative amounts
- formatDate: handles various date formats
- formatDate: handles relative dates
- calculatePercentageChange: handles zero division
- truncateText: handles edge cases
```

**Custom Hooks** (`hooks.test.ts`)
```typescript
// Test cases:
- useExpenses: fetches and caches data
- useExpenses: handles pagination
- useDashboard: aggregates data correctly
- useDocuments: handles upload states
```

**Component Logic** (`components.test.tsx`)
```typescript
// Test cases:
- KPICard: renders value correctly
- KPICard: shows trend indicator
- SpendChart: formats axis labels
- DateRangePicker: validates date ranges
- ExportButton: generates correct query params
```

### Running Unit Tests

```bash
# Backend
make test-unit
# or
docker-compose exec backend pytest tests/unit -v

# Frontend
cd frontend && npm run test:unit

# With coverage
make test-cov
# or
docker-compose exec backend pytest tests/unit --cov=app --cov-report=html
```

---

## 2. Integration Tests

### Backend Integration Tests

**Location:** `backend/tests/integration/`

#### API Endpoint Tests

**Authentication** (`test_auth_api.py`)
```python
# Test cases:
- test_login_valid_credentials
- test_login_invalid_password
- test_login_inactive_user
- test_token_refresh_valid
- test_token_refresh_expired
- test_protected_endpoint_without_token
- test_protected_endpoint_with_expired_token
- test_role_based_access_admin_only
- test_role_based_access_finance_allowed
```

**Documents API** (`test_documents_api.py`)
```python
# Test cases:
- test_upload_pdf_success
- test_upload_excel_success
- test_upload_image_success
- test_upload_invalid_file_type
- test_upload_file_too_large
- test_document_list_pagination
- test_document_list_filter_by_status
- test_document_download_presigned_url
- test_document_delete_soft_delete
- test_document_delete_unauthorized
```

**Expenses API** (`test_expenses_api.py`)
```python
# Test cases:
- test_list_expenses_default
- test_list_expenses_with_date_filter
- test_list_expenses_with_category_filter
- test_list_expenses_with_vendor_filter
- test_get_expense_by_id
- test_get_expense_not_found
- test_update_expense_fields
- test_update_expense_unauthorized
- test_delete_expense_soft_delete
```

**Review API** (`test_review_api.py`)
```python
# Test cases:
- test_review_queue_returns_pending
- test_review_queue_excludes_approved
- test_approve_extraction_creates_expense
- test_approve_extraction_creates_audit_log
- test_reject_extraction_updates_status
- test_update_extraction_fields
```

**Dashboard API** (`test_dashboard_api.py`)
```python
# Test cases:
- test_summary_mtd_calculation
- test_summary_with_no_data
- test_spend_over_time_weekly
- test_spend_over_time_monthly
- test_category_breakdown_correct_percentages
- test_forecast_returns_projections
- test_alerts_returns_active
```

#### Database Integration Tests

**Migrations** (`test_migrations.py`)
```python
# Test cases:
- test_migration_upgrade_all
- test_migration_downgrade_all
- test_migration_idempotent
```

**Queries** (`test_queries.py`)
```python
# Test cases:
- test_expense_aggregation_query_performance
- test_document_search_by_vendor
- test_audit_log_retrieval
```

#### Service Integration Tests

**Extraction Pipeline** (`test_extraction_pipeline.py`)
```python
# Test cases:
- test_pdf_extraction_end_to_end
- test_excel_extraction_end_to_end
- test_image_ocr_extraction
- test_extraction_with_review_queue
- test_extraction_failure_handling
```

**Storage Integration** (`test_storage.py`)
```python
# Test cases:
- test_upload_to_minio
- test_download_from_minio
- test_presigned_url_generation
- test_delete_from_minio
```

### Running Integration Tests

```bash
# Requires running Docker services
make test-int
# or
docker-compose exec backend pytest tests/integration -v

# With test database
docker-compose -f docker-compose.test.yml up -d
docker-compose exec backend pytest tests/integration -v
```

---

## 3. Data Extraction Accuracy Tests

**Critical for financial applications - extraction errors = accounting errors**

**Location:** `backend/tests/extraction/`

### Test Dataset

Create a labeled dataset of documents:
```
tests/extraction/fixtures/
├── invoices/
│   ├── invoice_001.pdf          # Standard invoice
│   ├── invoice_001_expected.json
│   ├── invoice_002.pdf          # Scanned/rotated
│   ├── invoice_002_expected.json
│   ├── invoice_arabic.pdf       # Arabic text
│   ├── invoice_arabic_expected.json
│   └── ...
├── receipts/
│   ├── receipt_001.jpg          # Thermal receipt
│   ├── receipt_001_expected.json
│   ├── receipt_002.png          # Handwritten
│   └── ...
├── bank_statements/
│   ├── statement_001.pdf
│   ├── statement_001_expected.json
│   └── ...
└── excel/
    ├── expenses_001.xlsx
    ├── expenses_001_expected.json
    └── ...
```

### Expected JSON Format
```json
{
  "vendor": "IKEA Saudi Arabia",
  "amount": 1250.50,
  "currency": "SAR",
  "date": "2024-01-15",
  "vat_amount": 187.58,
  "vat_rate": 15,
  "category": "Office Supplies",
  "payment_method": "Credit Card",
  "invoice_number": "INV-2024-001"
}
```

### Accuracy Tests

**Extraction Accuracy** (`test_extraction_accuracy.py`)
```python
import pytest
from pathlib import Path
import json

class TestExtractionAccuracy:
    """Test extraction accuracy against labeled dataset."""

    ACCURACY_THRESHOLD = 0.85  # 85% accuracy required

    @pytest.fixture
    def extraction_service(self):
        return ExtractionService()

    @pytest.mark.parametrize("doc_path", list(Path("tests/extraction/fixtures/invoices").glob("*.pdf")))
    def test_invoice_extraction_accuracy(self, extraction_service, doc_path):
        """Test invoice extraction against expected values."""
        expected_path = doc_path.with_suffix(".json")
        if not expected_path.exists():
            pytest.skip(f"No expected.json for {doc_path}")

        with open(expected_path) as f:
            expected = json.load(f)

        result = extraction_service.extract(doc_path)

        # Calculate field-level accuracy
        correct = 0
        total = len(expected)

        for field, expected_value in expected.items():
            if field == "amount":
                # Allow 1% tolerance for amounts
                if abs(result.get(field, 0) - expected_value) / expected_value < 0.01:
                    correct += 1
            elif field == "date":
                # Allow date format differences
                if self._dates_equal(result.get(field), expected_value):
                    correct += 1
            else:
                if self._normalize(result.get(field)) == self._normalize(expected_value):
                    correct += 1

        accuracy = correct / total
        assert accuracy >= self.ACCURACY_THRESHOLD, \
            f"Accuracy {accuracy:.2%} below threshold {self.ACCURACY_THRESHOLD:.2%}"

    def test_overall_extraction_metrics(self, extraction_service):
        """Calculate overall precision, recall, F1 for extraction."""
        all_results = []

        for doc_path in Path("tests/extraction/fixtures").rglob("*.pdf"):
            expected_path = doc_path.with_suffix(".json")
            if expected_path.exists():
                result = extraction_service.extract(doc_path)
                expected = json.load(open(expected_path))
                all_results.append((result, expected))

        # Calculate metrics
        precision, recall, f1 = self._calculate_metrics(all_results)

        print(f"Precision: {precision:.2%}")
        print(f"Recall: {recall:.2%}")
        print(f"F1 Score: {f1:.2%}")

        assert f1 >= 0.80, f"F1 score {f1:.2%} below 80% threshold"
```

### OCR Quality Tests

**OCR Tests** (`test_ocr_quality.py`)
```python
class TestOCRQuality:
    """Test OCR accuracy for different document types."""

    def test_ocr_printed_text_accuracy(self):
        """Test OCR on clear printed text."""
        pass

    def test_ocr_scanned_document(self):
        """Test OCR on scanned documents."""
        pass

    def test_ocr_rotated_document(self):
        """Test OCR handles rotated documents."""
        pass

    def test_ocr_low_quality_image(self):
        """Test OCR on low-resolution images."""
        pass

    def test_ocr_arabic_text(self):
        """Test OCR on Arabic text."""
        pass

    def test_ocr_mixed_language(self):
        """Test OCR on mixed English/Arabic."""
        pass
```

### Regression Testing

After any extraction model changes:
```bash
# Run extraction regression suite
make test-extraction

# Compare against baseline
make test-extraction-baseline

# Generate accuracy report
make extraction-report
```

---

## 4. Security Tests

**Location:** `backend/tests/security/`

### Authentication Security

**Auth Tests** (`test_auth_security.py`)
```python
class TestAuthSecurity:
    """Security tests for authentication."""

    def test_password_not_in_response(self):
        """Ensure password hash never returned in API responses."""
        pass

    def test_password_minimum_complexity(self):
        """Test password complexity requirements."""
        pass

    def test_brute_force_protection(self):
        """Test rate limiting on login endpoint."""
        pass

    def test_jwt_expiration_enforced(self):
        """Test expired tokens are rejected."""
        pass

    def test_jwt_tampering_detected(self):
        """Test modified tokens are rejected."""
        pass

    def test_session_invalidation_on_logout(self):
        """Test tokens invalid after logout."""
        pass

    def test_session_invalidation_on_password_change(self):
        """Test all sessions invalidated on password change."""
        pass
```

### Authorization Security

**RBAC Tests** (`test_rbac_security.py`)
```python
class TestRBACSecurity:
    """Security tests for role-based access control."""

    @pytest.mark.parametrize("endpoint,method,required_role", [
        ("/v1/users", "POST", "admin"),
        ("/v1/users/{id}", "DELETE", "admin"),
        ("/v1/expenses/{id}/approve", "POST", "finance"),
        ("/v1/dashboard/summary", "GET", "analyst"),
    ])
    def test_endpoint_role_enforcement(self, endpoint, method, required_role):
        """Test each endpoint enforces correct role."""
        pass

    def test_cannot_escalate_own_privileges(self):
        """Test user cannot change own role."""
        pass

    def test_cannot_access_other_org_data(self):
        """Test data isolation between organizations."""
        pass
```

### Input Validation Security

**Injection Tests** (`test_injection_security.py`)
```python
class TestInjectionSecurity:
    """Test protection against injection attacks."""

    @pytest.mark.parametrize("payload", [
        "'; DROP TABLE expenses;--",
        "1 OR 1=1",
        "admin'--",
        "<script>alert('xss')</script>",
        "{{7*7}}",  # SSTI
    ])
    def test_sql_injection_protection(self, payload):
        """Test SQL injection in various fields."""
        pass

    def test_xss_in_vendor_name(self):
        """Test XSS protection in stored data."""
        pass

    def test_xss_in_notes_field(self):
        """Test XSS protection in notes."""
        pass

    def test_path_traversal_in_filename(self):
        """Test path traversal in document uploads."""
        pass

    def test_file_upload_malicious_content(self):
        """Test malicious file upload rejection."""
        pass
```

### Data Protection

**Data Security Tests** (`test_data_security.py`)
```python
class TestDataSecurity:
    """Test data protection measures."""

    def test_pii_not_in_logs(self):
        """Test PII is not written to logs."""
        pass

    def test_presigned_url_expiration(self):
        """Test presigned URLs expire correctly."""
        pass

    def test_soft_delete_data_retained(self):
        """Test soft-deleted data retained for audit."""
        pass

    def test_audit_log_immutability(self):
        """Test audit logs cannot be modified."""
        pass
```

### Running Security Tests

```bash
# Run security test suite
make test-security

# Run OWASP ZAP scan (requires ZAP installed)
make security-scan

# Generate security report
make security-report
```

---

## 5. Performance Tests

**Location:** `backend/tests/performance/`

### Load Testing (Locust)

**Load Test Definition** (`locustfile.py`)
```python
from locust import HttpUser, task, between

class DashboardUser(HttpUser):
    """Simulate dashboard users."""
    wait_time = between(1, 3)

    def on_start(self):
        """Login on start."""
        response = self.client.post("/v1/auth/login", json={
            "email": "test@example.com",
            "password": "testpassword"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    @task(10)
    def view_dashboard(self):
        """Most common action - view dashboard."""
        self.client.get("/v1/dashboard/summary", headers=self.headers)

    @task(5)
    def view_expenses(self):
        """View expense list."""
        self.client.get("/v1/expenses", headers=self.headers)

    @task(3)
    def view_category_breakdown(self):
        """View category breakdown."""
        self.client.get("/v1/dashboard/category-breakdown", headers=self.headers)

    @task(1)
    def upload_document(self):
        """Upload document (least common)."""
        with open("tests/fixtures/sample.pdf", "rb") as f:
            self.client.post(
                "/v1/documents/upload",
                files={"file": f},
                headers=self.headers
            )


class ReviewerUser(HttpUser):
    """Simulate reviewers processing queue."""
    wait_time = between(2, 5)

    @task
    def review_extraction(self):
        """Review and approve extractions."""
        # Get queue
        response = self.client.get("/v1/review/queue", headers=self.headers)
        items = response.json()["data"]

        if items:
            # Approve first item
            self.client.post(
                f"/v1/review/{items[0]['id']}/approve",
                headers=self.headers
            )
```

### Performance Benchmarks

| Operation | Target | Maximum |
|-----------|--------|---------|
| Login | < 200ms | 500ms |
| Dashboard summary | < 500ms | 1s |
| Expense list (100 items) | < 300ms | 800ms |
| Document upload (5MB) | < 2s | 5s |
| Extraction task queue | < 100ms | 300ms |
| CSV export (1000 rows) | < 3s | 10s |

### Database Performance Tests

**Query Performance** (`test_query_performance.py`)
```python
import pytest
import time

class TestQueryPerformance:
    """Test database query performance."""

    def test_dashboard_summary_query_time(self, db_session, many_expenses):
        """Dashboard summary should complete in <100ms."""
        start = time.perf_counter()
        result = analytics_service.get_summary(db_session)
        duration = time.perf_counter() - start

        assert duration < 0.1, f"Query took {duration:.3f}s, expected <0.1s"

    def test_expense_list_with_filters(self, db_session, many_expenses):
        """Filtered expense list should use indexes."""
        # EXPLAIN ANALYZE the query
        pass

    def test_aggregation_query_with_large_dataset(self, db_session):
        """Test aggregation with 100k+ rows."""
        pass
```

### Running Performance Tests

```bash
# Run Locust load test
make perf-test
# or
cd backend && locust -f tests/performance/locustfile.py

# Run with specific users/rate
locust -f tests/performance/locustfile.py --users 50 --spawn-rate 5

# Run headless (CI)
locust -f tests/performance/locustfile.py --headless -u 100 -r 10 -t 5m

# Database query benchmarks
make perf-db
```

---

## 6. End-to-End Tests

**Location:** `frontend/tests/e2e/`

### E2E Test Scenarios (Cypress)

**Authentication Flow** (`auth.cy.ts`)
```typescript
describe('Authentication', () => {
  it('should login with valid credentials', () => {
    cy.visit('/login');
    cy.get('[data-testid="email-input"]').type('admin@dataweave.com');
    cy.get('[data-testid="password-input"]').type('adminpassword');
    cy.get('[data-testid="login-button"]').click();
    cy.url().should('include', '/dashboard');
  });

  it('should show error for invalid credentials', () => {
    cy.visit('/login');
    cy.get('[data-testid="email-input"]').type('wrong@email.com');
    cy.get('[data-testid="password-input"]').type('wrongpassword');
    cy.get('[data-testid="login-button"]').click();
    cy.get('[data-testid="error-message"]').should('be.visible');
  });

  it('should redirect to login when not authenticated', () => {
    cy.visit('/dashboard');
    cy.url().should('include', '/login');
  });
});
```

**Document Upload Flow** (`documents.cy.ts`)
```typescript
describe('Document Upload', () => {
  beforeEach(() => {
    cy.login('admin@dataweave.com', 'adminpassword');
  });

  it('should upload a PDF document', () => {
    cy.visit('/documents');
    cy.get('[data-testid="upload-zone"]').attachFile('sample-invoice.pdf');
    cy.get('[data-testid="upload-progress"]').should('be.visible');
    cy.get('[data-testid="upload-success"]', { timeout: 30000 }).should('be.visible');
    cy.get('[data-testid="document-list"]').should('contain', 'sample-invoice.pdf');
  });

  it('should reject invalid file types', () => {
    cy.visit('/documents');
    cy.get('[data-testid="upload-zone"]').attachFile('malicious.exe');
    cy.get('[data-testid="upload-error"]').should('contain', 'Invalid file type');
  });
});
```

**Review Workflow** (`review.cy.ts`)
```typescript
describe('Review Workflow', () => {
  beforeEach(() => {
    cy.login('reviewer@dataweave.com', 'reviewerpassword');
  });

  it('should display review queue', () => {
    cy.visit('/review');
    cy.get('[data-testid="review-queue"]').should('be.visible');
  });

  it('should allow editing extraction fields', () => {
    cy.visit('/review');
    cy.get('[data-testid="review-item"]').first().click();
    cy.get('[data-testid="vendor-input"]').clear().type('IKEA');
    cy.get('[data-testid="amount-input"]').clear().type('1500.00');
    cy.get('[data-testid="save-button"]').click();
    cy.get('[data-testid="save-success"]').should('be.visible');
  });

  it('should approve extraction and create expense', () => {
    cy.visit('/review');
    cy.get('[data-testid="review-item"]').first().click();
    cy.get('[data-testid="approve-button"]').click();
    cy.get('[data-testid="approval-success"]').should('be.visible');
  });
});
```

**Dashboard** (`dashboard.cy.ts`)
```typescript
describe('Dashboard', () => {
  beforeEach(() => {
    cy.login('admin@dataweave.com', 'adminpassword');
  });

  it('should display KPI cards', () => {
    cy.visit('/dashboard');
    cy.get('[data-testid="kpi-mtd-spend"]').should('be.visible');
    cy.get('[data-testid="kpi-last-month"]').should('be.visible');
    cy.get('[data-testid="kpi-pending-review"]').should('be.visible');
  });

  it('should filter by date range', () => {
    cy.visit('/dashboard');
    cy.get('[data-testid="date-range-picker"]').click();
    cy.get('[data-testid="preset-last-30-days"]').click();
    cy.get('[data-testid="kpi-mtd-spend"]').should('contain', 'SAR');
  });

  it('should export data as CSV', () => {
    cy.visit('/dashboard');
    cy.get('[data-testid="export-button"]').click();
    cy.get('[data-testid="export-csv"]').click();
    cy.readFile('cypress/downloads/expenses.csv').should('exist');
  });
});
```

### Running E2E Tests

```bash
# Run Cypress interactively
cd frontend && npm run cypress:open

# Run Cypress headless
cd frontend && npm run cypress:run

# Run specific spec
cd frontend && npm run cypress:run -- --spec "cypress/e2e/auth.cy.ts"

# Run with video recording
cd frontend && npm run cypress:run -- --record
```

---

## 7. Regression Test Suite

### Critical Path Tests

These tests must pass before any deployment:

1. **Authentication**
   - User can login
   - User can logout
   - Token refresh works

2. **Document Processing**
   - PDF upload succeeds
   - Extraction completes
   - Review workflow functions

3. **Dashboard**
   - Summary loads
   - Charts render
   - Filters work

4. **Data Integrity**
   - Expenses match documents
   - Audit logs created
   - No data loss on errors

### Regression Test Commands

```bash
# Run critical path tests
make test-regression

# Run before deployment
make test-deploy-ready

# Full regression suite
make test-all
```

---

## 8. Test Data Management

### Fixtures

**Location:** `backend/tests/fixtures/`

```
fixtures/
├── users.json           # Test users with various roles
├── documents/           # Sample documents for testing
│   ├── invoice_simple.pdf
│   ├── invoice_complex.pdf
│   ├── receipt_thermal.jpg
│   └── expenses.xlsx
├── expenses.json        # Sample expense data
├── extractions.json     # Sample extraction results
└── categories.json      # Category taxonomy
```

### Factory Pattern

**Factories** (`conftest.py`)
```python
import factory
from app.models import User, Expense, Document

class UserFactory(factory.Factory):
    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"user{n}@test.com")
    hashed_password = "hashed_test_password"
    role = "analyst"
    is_active = True

class ExpenseFactory(factory.Factory):
    class Meta:
        model = Expense

    amount = factory.Faker("pydecimal", min_value=10, max_value=10000)
    currency = "SAR"
    date = factory.Faker("date_this_year")
    vendor = factory.SubFactory(VendorFactory)
    category = factory.SubFactory(CategoryFactory)
```

### Database Seeding

```bash
# Seed test database
make seed-test

# Seed with large dataset (performance testing)
make seed-large
```

---

## 9. Continuous Integration

### GitHub Actions Workflow

```yaml
# .github/workflows/test.yml
name: Tests

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          cd backend
          pip install poetry
          poetry install
      - name: Run unit tests
        run: |
          cd backend
          poetry run pytest tests/unit -v --cov=app

  integration-tests:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: postgres
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    steps:
      - uses: actions/checkout@v4
      - name: Run integration tests
        run: |
          docker-compose -f docker-compose.test.yml up -d
          make test-int

  e2e-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Start application
        run: docker-compose up -d
      - name: Run Cypress tests
        uses: cypress-io/github-action@v6
        with:
          working-directory: frontend
          wait-on: 'http://localhost:3000'

  security-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run Bandit (Python security)
        run: |
          pip install bandit
          bandit -r backend/app
      - name: Run npm audit
        run: |
          cd frontend
          npm audit --audit-level=high
```

---

## 10. Test Coverage Requirements

### Coverage Targets

| Category | Target | Minimum |
|----------|--------|---------|
| Unit tests | 80% | 70% |
| Integration tests | 70% | 60% |
| Critical paths | 100% | 95% |

### Coverage Reports

```bash
# Generate coverage report
make test-cov

# View HTML report
open backend/htmlcov/index.html

# Upload to Codecov (CI)
bash <(curl -s https://codecov.io/bash)
```

---

## Quick Reference

```bash
# All tests
make test

# Unit tests only
make test-unit

# Integration tests
make test-int

# Security tests
make test-security

# Performance tests
make perf-test

# E2E tests
make test-e2e

# Extraction accuracy
make test-extraction

# Coverage report
make test-cov

# Pre-deployment check
make test-deploy-ready
```
