# 🏢 Agentic FacilityOps AI Platform

### Agentic AI for Smart Facility Operations and Optimization

![Python](https://img.shields.io/badge/Python-3.13-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)
![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-336791?logo=postgresql)
![Machine Learning](https://img.shields.io/badge/Machine%20Learning-scikit--learn-orange)
![Gemini](https://img.shields.io/badge/AI-Google%20Gemini-blue)
![Render](https://img.shields.io/badge/Deployment-Render-purple)
![Status](https://img.shields.io/badge/Status-Deployed-success)

An intelligent, AI-powered facility management platform that integrates energy monitoring, predictive maintenance, occupancy intelligence, security analytics, and cost optimization into a unified multi-agent ecosystem.

Developed as part of **Infosys Springboard Internship – Batch 5**.

---

## 🌐 Live Demo

| Resource | Link |
|---|---|
| Live Application | [Launch FacilityOps AI](https://facilityops-ai-1.onrender.com/) |
| Backend API | [FastAPI Swagger Documentation](https://facilityops-ai.onrender.com/docs) |
| GitHub Repository | [Source Code](https://github.com/ANUJZENDE2456/facilityops-ai) |

> The application is hosted on Render. Initial requests may take longer when the service is inactive.

---

## 📖 Project Overview

Traditional facility management systems often operate independently, making it difficult to monitor operational performance, identify risks, optimize resources, and control costs.

The Agentic FacilityOps AI Platform addresses these challenges by integrating five specialized AI agents, machine learning models, operational analytics, and large language models into a centralized intelligent facility management system.

The platform enables facility managers to monitor multiple facilities, identify anomalies, assess equipment health, forecast occupancy, analyze security risks, optimize operational expenditure, and generate actionable recommendations.

---

## 🎯 Project Objectives

- Improve facility operational efficiency.
- Identify abnormal energy consumption patterns.
- Enable proactive equipment maintenance.
- Optimize space utilization and occupancy.
- Detect unusual security activities.
- Reduce unnecessary operational expenditure.
- Provide AI-powered decision support.
- Integrate multiple intelligent agents into a centralized platform.
- Automate facility intelligence reporting.

---

## ✨ Key Features

- Five specialized AI agents.
- Multi-facility monitoring and analytics.
- Machine learning-based anomaly detection.
- Equipment health assessment and maintenance scheduling.
- Occupancy forecasting and utilization heatmaps.
- Security event and visitor monitoring.
- Operational expenditure forecasting.
- Budget and vendor contract optimization.
- Return on Investment (ROI) analysis.
- Cross-agent orchestration.
- Executive intelligence dashboard.
- AI-powered conversational assistants.
- Automated PDF report generation.
- JWT authentication.
- Role-based access control.
- Audit logging.
- Cloud deployment using Render and Neon PostgreSQL.

---

## 🤖 Specialized AI Agents

### 1. ⚡ Energy Intelligence Agent

Monitors energy consumption and identifies opportunities for energy optimization.

**Features:**

- Real-time-style energy monitoring dashboard.
- Historical energy consumption analytics.
- Energy consumption trends.
- Peak consumption analysis.
- Meter-wise energy monitoring.
- Isolation Forest anomaly detection.
- Energy cost estimation.
- AI-powered energy recommendations.
- Conversational Energy AI Assistant.

**Machine Learning:** Isolation Forest

---

### 2. 🔧 Predictive Maintenance Agent

Analyzes equipment condition and supports proactive maintenance planning.

**Features:**

- Equipment health scoring.
- Asset condition monitoring.
- Equipment risk classification.
- Predictive maintenance alerts.
- Asset lifecycle management.
- Maintenance scheduling.
- Work order creation and tracking.
- Maintenance priority recommendations.
- AI Maintenance Assistant.

**Maintenance Risk Levels:**

- Critical
- High
- Medium
- Low

**Approach:** Rule-based equipment health scoring, telemetry analytics, and AI-assisted recommendations.

---

### 3. 👥 Occupancy Intelligence Agent

Analyzes building occupancy and recommends efficient space utilization.

**Features:**

- Space-wise occupancy monitoring.
- Occupancy utilization analytics.
- Occupancy heatmaps.
- Peak occupancy identification.
- Occupancy forecasting.
- Underutilized space identification.
- Overcrowding alerts.
- Space optimization recommendations.
- AI Occupancy Assistant.

**Machine Learning:** Random Forest Regressor

---

### 4. 🛡️ Security Intelligence Agent

Monitors access activities, visitor behavior, and suspicious security events.

**Features:**

- Access control monitoring.
- Access event analytics.
- Unauthorized access detection.
- Suspicious activity identification.
- CCTV event metadata analytics.
- Visitor management.
- Visitor overstay detection.
- Security alerts and risk classification.
- AI Security Assistant.

**Machine Learning:** Isolation Forest

> CCTV analytics use synthetic event metadata rather than live video surveillance.

---

### 5. 💰 Cost Optimization Agent

Analyzes operational expenditure and identifies financial optimization opportunities.

**Features:**

- Operational expense monitoring.
- Category-wise expenditure analytics.
- Budget versus actual expenditure comparison.
- Budget variance analysis.
- Expense anomaly detection.
- 30-day expenditure forecasting.
- Vendor performance analysis.
- Vendor contract optimization.
- Underutilized contract identification.
- Investment and ROI analysis.
- Cost-saving recommendations.
- AI Cost Optimization Assistant.

**Machine Learning:**

- Isolation Forest for expense anomaly detection.
- Random Forest Regressor for expenditure forecasting.

---

## 🧠 Multi-Agent Orchestration

The platform integrates all five specialized AI agents through a centralized orchestration layer.

The orchestrator combines insights from multiple operational domains to generate comprehensive facility intelligence and cross-domain recommendations.

### Orchestration Capabilities

- Execute specialized agents across multiple facilities.
- Aggregate operational intelligence.
- Identify relationships between different operational domains.
- Generate cross-agent recommendations.
- Prioritize operational risks.
- Support facility-level decision-making.
- Generate campus-level intelligence.
- Provide AI-assisted executive insights.

### Example Cross-Agent Insights

- High energy consumption combined with low occupancy may indicate inefficient resource utilization.
- Equipment degradation combined with increasing energy consumption may indicate maintenance requirements.
- Underutilized spaces combined with high operating costs may indicate consolidation opportunities.
- Security anomalies combined with unusual occupancy patterns may require investigation.
- High maintenance expenditure combined with aging equipment may indicate replacement opportunities.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    U[Facility Managers and Administrators] --> F[React Frontend]
    F --> API[FastAPI Backend]

    API --> AUTH[JWT Authentication]
    API --> ORCH[Multi-Agent Orchestrator]
    API --> REPORT[PDF Reporting Service]

    ORCH --> E[Energy Agent]
    ORCH --> M[Maintenance Agent]
    ORCH --> O[Occupancy Agent]
    ORCH --> S[Security Agent]
    ORCH --> C[Cost Optimization Agent]

    E --> ML[Machine Learning and Analytics]
    M --> ML
    O --> ML
    S --> ML
    C --> ML

    E --> LLM[LLM Assistance]
    M --> LLM
    O --> LLM
    S --> LLM
    C --> LLM

    ML --> DB[(PostgreSQL / Neon)]
    AUTH --> DB
    REPORT --> DB
    API --> DB
```

---

## 📊 Executive Intelligence Dashboard

The Executive Dashboard provides a centralized view of facility operations.

### Dashboard Capabilities

- Campus-level operational overview.
- Multi-facility performance monitoring.
- Agent execution status.
- Energy performance indicators.
- Equipment health indicators.
- Occupancy utilization metrics.
- Security risk indicators.
- Financial performance indicators.
- Cross-agent recommendations.
- Prioritized operational actions.
- AI-powered executive assistance.
- Facility and campus PDF report generation.

---

## 📄 Automated PDF Reports

The platform supports automated facility intelligence reports using ReportLab.

### Report Types

- Individual Facility Intelligence Report.
- Campus-Level Intelligence Report.

### Report Contents

- Executive summary.
- Energy consumption analytics.
- Equipment maintenance insights.
- Occupancy performance.
- Security intelligence.
- Financial performance.
- Operational risks.
- Cross-agent recommendations.
- Optimization opportunities.

---

## 🔐 Authentication and Security

The backend implements JWT-based authentication and role-based access control.

### Security Features

- JWT access tokens.
- Argon2 password hashing.
- Secure password verification.
- Role-based authorization.
- User account management.
- Account activation and deactivation.
- Token version management.
- Audit logging.
- Environment-based secret management.

### User Roles

| Role | Description |
|---|---|
| ADMIN | Administrative and user management privileges |
| MANAGER | Facility management and operational access |
| VIEWER | Read-only monitoring access |

Frontend authentication integration and authorization coverage should be validated before enterprise production use.

---

## 🛠️ Technology Stack

### Frontend

- React.js
- Vite
- JavaScript
- CSS
- Recharts

### Backend

- Python
- FastAPI
- Uvicorn
- Pydantic
- SQLAlchemy
- Alembic

### Artificial Intelligence

- Google Gemini
- Large Language Models
- Domain-Specific AI Agents
- Multi-Agent Orchestration
- LangChain
- LangGraph

### Machine Learning

- Scikit-learn
- Isolation Forest
- Random Forest Regressor
- NumPy
- Pandas
- SciPy
- Joblib

### Database

- PostgreSQL
- Neon PostgreSQL
- SQLAlchemy ORM

### Authentication

- JWT
- PyJWT
- Argon2
- Pwdlib

### Reporting

- ReportLab

### Deployment and Development

- Docker
- Git
- GitHub
- Render
- Neon Cloud Database

---

## 📈 Machine Learning Models and Performance

### Energy Anomaly Detection

| Metric | Result |
|---|---:|
| Algorithm | Isolation Forest |
| Accuracy | 94.41% |

### Occupancy Forecasting

| Metric | Result |
|---|---:|
| Algorithm | Random Forest Regressor |
| MAE | 2.1788 |
| RMSE | 3.8657 |
| R² Score | 0.9279 |

### Security Anomaly Detection

| Metric | Result |
|---|---:|
| Algorithm | Isolation Forest |
| Accuracy | 99.16% |
| Precision | 84.58% |
| Recall | 91.41% |
| F1 Score | 87.86% |

### Expense Anomaly Detection

| Metric | Result |
|---|---:|
| Algorithm | Isolation Forest |
| Precision | 24.30% |
| Recall | 100% |
| F1 Score | 39.10% |

### Expense Forecasting

| Metric | Result |
|---|---:|
| Algorithm | Random Forest Regressor |
| Forecast Horizon | 30 Days |
| One-Step WAPE | 13.65% |
| Recursive WAPE | 14.06% |

> All evaluation results are based on synthetic development datasets. They do not represent independently validated real-world performance. Occupancy evaluation uses observed lag features, and expense anomaly detection requires further precision improvement.

---

## 🗃️ Demonstration Dataset

The platform supports three demonstration facilities.

### Facilities

1. Demo Corporate Office
2. Tech Campus – Tower B
3. Research Annex C

### Dataset Statistics

| Dataset | Records |
|---|---:|
| Facilities | 3 |
| Energy Readings | 25,920 |
| Equipment Assets | 30 |
| Monitored Spaces | 30 |
| Occupancy Readings | 64,800 |
| Access Points | 24 |
| Access Events | 38,335 |
| CCTV Metadata Events | 11,894 |
| Visitor Logs | 1,329 |
| Operational Expenses | 8,937 |
| Budget Records | 312 |
| Vendor Contracts | 24 |
| Optimization Investments | 15 |

These statistics represent the local development dataset. Production database counts may differ.

---

## 🚀 Project Milestones

### Milestone 1 – Energy Intelligence and Monitoring

- Energy monitoring infrastructure.
- PostgreSQL database integration.
- Energy consumption analytics.
- Machine learning-based anomaly detection.
- Energy AI Assistant.
- Energy monitoring dashboard.

### Milestone 2 – Predictive Maintenance

- Equipment asset management.
- Equipment health scoring.
- Predictive maintenance alerts.
- Asset lifecycle management.
- Maintenance work orders.
- Maintenance AI Assistant.

### Milestone 3 – Occupancy and Security Intelligence

- Occupancy monitoring.
- Occupancy forecasting.
- Space utilization analytics.
- Access control monitoring.
- Security anomaly detection.
- Visitor management.
- Occupancy and Security AI Assistants.

### Milestone 4 – Cost Optimization and Multi-Agent Integration

- Operational expense analytics.
- Budget monitoring.
- Expense anomaly detection.
- Expenditure forecasting.
- Vendor optimization.
- ROI analysis.
- Cost Optimization AI Agent.
- Cross-agent orchestration.
- Executive Intelligence Dashboard.
- Automated PDF reporting.
- Backend authentication and authorization.
- User management and audit logging.
- Cloud deployment.

---

## 📁 Project Structure

```text
facilityops-ai/
│
├── backend/
│   ├── alembic/
│   │   └── versions/
│   │
│   ├── app/
│   │   ├── agents/
│   │   ├── database/
│   │   ├── ml/
│   │   ├── models/
│   │   ├── routes/
│   │   ├── security/
│   │   ├── services/
│   │   ├── config.py
│   │   └── main.py
│   │
│   ├── artifacts/
│   │   ├── occupancy/
│   │   ├── security/
│   │   └── cost/
│   │
│   ├── scripts/
│   ├── .env.example
│   ├── alembic.ini
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── services/
│   │   ├── App.jsx
│   │   └── App.css
│   │
│   └── package.json
│
├── .gitignore
└── README.md
```

---

## ⚙️ Local Installation

### Prerequisites

- Python 3.13.1
- Node.js and npm
- PostgreSQL or Docker
- Git
- Google Gemini API credentials for LLM features

### 1. Clone the Repository

```bash
git clone https://github.com/ANUJZENDE2456/facilityops-ai.git
cd facilityops-ai
```

### 2. Backend Setup

```powershell
cd backend

python -m venv venv

.\venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

### 3. Environment Configuration

Create a `.env` file using the provided example.

```powershell
Copy-Item .env.example .env
```

Configure the database connection and JWT settings.

```env
DATABASE_URL=postgresql+psycopg://facilityops:YOUR_PASSWORD@localhost:5434/facilityops_db

JWT_SECRET_KEY=YOUR_SECURE_RANDOM_SECRET
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Generate a secure JWT secret:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Configure the required AI provider credentials according to `.env.example`.

> Never commit API keys, database credentials, JWT secrets, or `.env` files to GitHub.

### 4. Database Initialization

Create a PostgreSQL database and database user matching your environment configuration.

Apply the database migrations:

```bash
alembic upgrade head
```

### 5. Generate Demonstration Data

For a fresh local database, execute the following scripts in order:

```bash
python -m scripts.seed_campus

python -m scripts.generate_energy_data

python -m scripts.generate_asset_data

python -m scripts.generate_occupancy_data

python -m scripts.generate_security_data

python -m scripts.generate_cost_data
```

Create an administrator account:

```bash
python -m scripts.create_admin
```

Some alerts and recommendations may require additional module-specific processing.

### 6. Start the Backend

```bash
uvicorn app.main:app --reload --port 8000
```

Backend URL:

```text
http://localhost:8000
```

Swagger API Documentation:

```text
http://localhost:8000/docs
```

### 7. Frontend Setup

Open a separate terminal from the project root.

```bash
cd frontend

npm install

npm run dev
```

Open the local URL displayed by Vite.

Configure the frontend API base URL according to the existing service configuration.

---

## 📡 API Documentation

The backend provides REST APIs using FastAPI.

### API Modules

| Module | Functionality |
|---|---|
| Energy | Energy monitoring and anomaly detection |
| Maintenance | Asset health, maintenance alerts and work orders |
| Occupancy | Occupancy forecasting and utilization analytics |
| Security | Access events, visitors and security alerts |
| Cost | Expense analytics, budgets, forecasting and ROI |
| Orchestration | Multi-agent execution and recommendations |
| Reports | Facility and campus PDF reports |
| Authentication | Login and token management |
| Users | User administration |

Business APIs use the `/api/v1` prefix.

### Health Check Endpoints

```text
GET /health
GET /health/db
```

### Interactive API Documentation

https://facilityops-ai.onrender.com/docs

Swagger documentation provides the exact endpoint paths, request schemas, response formats, and authentication requirements.

---

## ☁️ Cloud Deployment

The application is deployed using Render and Neon PostgreSQL.

| Component | Hosting Platform |
|---|---|
| Frontend | Render |
| Backend | Render |
| Production Database | Neon PostgreSQL |
| Source Code | GitHub |

### Deployment Architecture

```mermaid
flowchart LR
    USER[User] --> FRONTEND[Render Frontend]
    FRONTEND --> BACKEND[Render FastAPI Backend]
    BACKEND --> NEON[(Neon PostgreSQL)]
    BACKEND --> GEMINI[Gemini API]
    BACKEND --> MODELS[ML Model Artifacts]
    GITHUB[GitHub Repository] --> FRONTEND
    GITHUB --> BACKEND
```

### ML Dependency Compatibility

The following versions are used to maintain compatibility with the trained machine learning artifacts.

| Dependency | Version |
|---|---|
| Python | 3.13.1 |
| Scikit-learn | 1.9.1 |
| NumPy | 2.5.4 |
| SciPy | 1.18.1 |
| Joblib | 1.6.0 |

Production secrets are managed using Render environment variables.

---

## 📌 Project Highlights

- Five specialized AI agents integrated into one platform.
- Multi-facility operational intelligence.
- More than 64,000 synthetic occupancy readings.
- More than 38,000 synthetic access events.
- Machine learning-based anomaly detection and forecasting.
- Cross-domain operational recommendations.
- Financial intelligence and cost optimization.
- Automated executive PDF reporting.
- JWT-based backend security.
- Cloud-hosted frontend, backend, and database.
- Modular and extensible full-stack architecture.

---

## ⚠️ Limitations

- Demonstration datasets are synthetic.
- Maintenance health assessment is rule-based rather than a trained equipment failure prediction model.
- CCTV analytics operate on event metadata instead of live video.
- Machine learning predictions require further real-world validation.
- Expense anomaly detection has a relatively high false-positive rate.
- AI-generated recommendations require human review.
- Enterprise deployment requires additional security and performance testing.

---

## 🔮 Future Enhancements

- Real-time IoT sensor integration.
- Building Management System integration.
- Live energy meter connectivity.
- Advanced equipment failure prediction.
- Real-time CCTV video analytics.
- Automated email and SMS notifications.
- Digital twin integration.
- Advanced multi-agent collaboration.
- Human-approved autonomous workflows.
- Model explainability and drift monitoring.
- Improved financial forecasting.
- Mobile application.
- Enterprise multi-tenant architecture.
- Carbon footprint and sustainability analytics.

---

## 👨‍💻 Developer

### Anuj Atul Zende

**B.E. Computer Engineering**

**Infosys Springboard Internship – Batch 5**

Interests:

- Artificial Intelligence
- Machine Learning
- Agentic AI
- Full Stack Development
- Backend Engineering
- Data Engineering

GitHub: [ANUJZENDE2456](https://github.com/ANUJZENDE2456)

---

## 🙏 Acknowledgements

- Infosys Springboard
- Internship mentors and trainers
- Google Gemini
- FastAPI Community
- React Community
- Scikit-learn Community
- PostgreSQL Community
- Render
- Neon

---

## ⭐ Support

If you find this project interesting or useful, consider giving the repository a star.

---

<p align="center">
  <b>Agentic FacilityOps AI Platform</b>
  <br>
  Intelligent Facilities. Smarter Operations. AI-Powered Decisions.
  <br><br>
  Developed by Anuj Atul Zende
</p>
