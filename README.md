# DataWeave ERP

<div align="center">

![DataWeave ERP](https://img.shields.io/badge/DataWeave-ERP-blue?style=for-the-badge)
![License](https://img.shields.io/badge/License-Proprietary-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-In%20Development-yellow?style=for-the-badge)

**Internal Finance & HR Management Platform**

[Features](#-features) • [Architecture](#-architecture) • [Quick Start](#-quick-start) • [Documentation](#-documentation)

</div>

---

## 🎯 The Problem

Managing company finances is chaotic:

- **Scattered Data**: Invoices in emails, receipts as PDFs, expenses in Excel sheets
- **Manual Entry**: Hours spent manually typing data from documents into spreadsheets
- **No Visibility**: CEOs can't see real-time financial status without asking finance team
- **Audit Nightmares**: "Where's the receipt for this expense?" → 30 minutes of searching
- **Forecasting Blindness**: No idea what cash position will look like next month

## 💡 The Solution

DataWeave ERP is an **intelligent expense management system** that:

1. **Ingests** documents from multiple sources (upload, email)
2. **Extracts** data automatically using OCR + AI
3. **Reviews** with human-in-the-loop for accuracy
4. **Dashboards** everything for executive visibility
5. **Audits** with full traceability to source documents

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Upload    │───▶│  AI Extract │───▶│   Review    │───▶│  Dashboard  │
│  PDF/Excel  │    │  OCR + LLM  │    │  & Approve  │    │   & Reports │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
                          │
                          ▼
                   ┌─────────────┐
                   │ Full Audit  │
                   │    Trail    │
                   └─────────────┘
```

## ✨ Features

### 📄 Smart Document Processing
- **Multi-format Support**: PDF invoices, Excel spreadsheets, image receipts
- **Intelligent OCR**: Tesseract-powered text extraction (English + Arabic)
- **AI-Powered Extraction**: Uses LLM to identify vendor, amount, date, VAT, category
- **Duplicate Detection**: Fuzzy matching to catch duplicate expenses
- **Confidence Scoring**: Flags low-confidence extractions for human review

### 👀 Human Review Workflow
- **Review Queue**: Prioritized list of extractions needing attention
- **Side-by-side View**: See original document alongside extracted data
- **Inline Editing**: Fix incorrect extractions before approval
- **Audit Trail**: Every change tracked with who/when/what

### 📊 CEO Dashboard
- **KPIs at a Glance**: MTD spend, burn rate, pending approvals
- **Spend Trends**: Interactive charts showing expense patterns
- **Category Breakdown**: Where is money going?
- **Top Vendors**: Who are we spending most with?
- **Smart Alerts**: Unusual spikes, missing receipts, duplicates
- **Forecasting**: Project next 4-12 weeks of expenses

### 🔐 Enterprise Security
- **Role-Based Access**: Admin, Finance, Manager, Analyst, Reviewer
- **JWT Authentication**: Secure token-based auth with refresh
- **Audit Logging**: Every action recorded for compliance
- **Data Encryption**: At rest and in transit

### 💰 Cost Optimized
- **Free AI Option**: Ollama for local LLM processing (no API costs)
- **Minimal Infrastructure**: Runs on single VM (~$40/month)
- **Self-hosted Storage**: MinIO for document storage

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Load Balancer                            │
└─────────────────────────────────────────────────────────────────┘
                                │
                ┌───────────────┴───────────────┐
                ▼                               ▼
┌───────────────────────────┐   ┌───────────────────────────┐
│   Frontend (Next.js 14)   │   │   Backend (FastAPI)       │
│   • React + TypeScript    │   │   • REST API              │
│   • Tailwind CSS          │   │   • Async Python          │
│   • Recharts              │   │   • Pydantic validation   │
└───────────────────────────┘   └───────────────────────────┘
                                            │
                ┌───────────────────────────┼───────────────┐
                ▼                           ▼               ▼
┌───────────────────┐   ┌───────────────────┐   ┌───────────────────┐
│   PostgreSQL 15   │   │      Redis        │   │   MinIO (S3)      │
│   • Data store    │   │   • Task queue    │   │   • Documents     │
│   • JSONB fields  │   │   • Cache         │   │   • Receipts      │
└───────────────────┘   └───────────────────┘   └───────────────────┘
                                │
                                ▼
                ┌───────────────────────────┐
                │     Celery Workers        │
                │   • OCR processing        │
                │   • LLM extraction        │
                │   • Email polling         │
                └───────────────────────────┘
```

### Tech Stack

| Layer | Technology | Why |
|-------|------------|-----|
| Frontend | Next.js 14, TypeScript, Tailwind | Modern, fast, type-safe |
| Backend | FastAPI, Python 3.11 | Async, auto-docs, validation |
| Database | PostgreSQL 15 | Reliable, JSONB for flexibility |
| Queue | Redis + Celery | Battle-tested async processing |
| Storage | MinIO | S3-compatible, self-hosted |
| OCR | Tesseract | Free, accurate, multi-language |
| AI | Ollama / OpenAI / Claude | Flexible, cost options |

## 🚀 Quick Start

### Prerequisites
- Docker Desktop 4.x+
- Make (optional)

### One-Command Setup

```bash
# Clone the repository
git clone https://github.com/ChickSA-v1/ERP.git
cd ERP

# Start everything
make quickstart
```

Or manually:

```bash
# Copy environment config
cp .env.example .env

# Start services
docker-compose up -d

# Run migrations
docker-compose exec backend alembic upgrade head

# Seed initial data
docker-compose exec backend python -m app.db.seed
```

### Access the Application

| Service | URL | Credentials |
|---------|-----|-------------|
| Frontend | http://localhost:3000 | admin@dataweave.com / admin123 |
| API Docs | http://localhost:8000/docs | - |
| MinIO Console | http://localhost:9001 | minioadmin / minioadmin |

## 📁 Project Structure

```
ERP/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # REST endpoints
│   │   ├── core/           # Security, logging
│   │   ├── db/             # Database setup
│   │   ├── models/         # SQLAlchemy models
│   │   ├── services/       # Business logic
│   │   └── workers/        # Celery tasks
│   └── alembic/            # Migrations
│
├── frontend/               # Next.js frontend
│   └── src/
│       ├── app/            # Pages (App Router)
│       ├── components/     # React components
│       └── lib/            # Utilities
│
├── docker-compose.yml      # Development environment
├── CLAUDE.md              # Detailed documentation
├── TODO.md                # Development roadmap
└── TESTING.md             # Testing strategy
```

## 📖 Documentation

| Document | Description |
|----------|-------------|
| [CLAUDE.md](./CLAUDE.md) | Complete technical documentation |
| [TODO.md](./TODO.md) | Development roadmap and tasks |
| [TESTING.md](./TESTING.md) | Testing strategy and guidelines |

## 🗺 Roadmap

### MVP (Weeks 1-4)
- [x] Project setup & infrastructure
- [ ] Authentication & authorization
- [ ] Document upload & storage
- [ ] AI extraction pipeline
- [ ] Review workflow
- [ ] Basic dashboard

### v1.0 (Weeks 5-8)
- [ ] Advanced dashboard with forecasting
- [ ] Email ingestion
- [ ] HR module (basic)
- [ ] Reporting & exports

### Future
- [ ] Gmail API integration
- [ ] Bank feed integration
- [ ] Mobile app
- [ ] Multi-tenancy

## 🤝 Contributing

1. Check [TODO.md](./TODO.md) for available tasks
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Follow coding conventions in [CLAUDE.md](./CLAUDE.md)
4. Write tests for new functionality
5. Submit a pull request

## 📄 License

Proprietary - DataWeave Internal Use Only

---

<div align="center">

**Built with ❤️ for DataWeave**

</div>
