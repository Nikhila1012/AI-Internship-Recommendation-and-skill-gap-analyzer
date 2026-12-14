# AI Internship Recommendation & Skill Gap Analyzer

An intelligent automated internship aggregation, skill-gap analysis, and project recommendation platform.

---

## 1. Automated Internship Aggregation Architecture

The application aggregates live internship opportunities using:

1. **Adzuna API** (`ADZUNA_JOBS`) – India & global tech internship listings using official developer credentials.

### End-to-End Pipeline Flow

```
Adzuna API ───────┐
                  ↓
            Source Adapters
                  ↓
              Normalizer
                  ↓
          Internship Classifier
                  ↓
            Skill Extraction
                  ↓
             Deduplication
                  ↓
              Validation
                  ↓
              MongoDB
                  ↓
          Internship Finder
                  ↓
       Recommendation Engine
                  ↓
 Internship-specific Readiness Score
                  ↓
             Skill Gap
                  ↓
        Project Recommendations
                  ↓
             What-If
```

---

## 2. Ingestion Pipeline Components

- **Source Adapters**: Fetch raw internship payloads from Adzuna API with error handling, timeout controls, and multi-page pagination.
- **Normalizer**: Maps source-specific listing schemas into standard MongoDB document structure.
- **Internship Classifier**: Multi-signal scoring algorithm ensuring only genuine internships are accepted (`internship_confidence >= 0.65`). Rejects senior and non-internship full-time roles.
- **Skill Extraction & Normalization**: Canonical dictionary matching for skills (e.g. `js` → `JavaScript`, `py` → `Python`, `k8s` → `Kubernetes`, `reactjs` → `React`).
- **Deduplication**: Multi-signal matching by source ID, application URL, and normalized title + company. Updates existing document timestamps and merges skills without deleting history.
- **Validation**: Schema quality gates before database insertion.
- **MongoDB Storage**: Stores clean, active internship documents.

---

## 3. Environment Variable Configuration

API credentials and configuration settings are stored in `backend/.env` (which is strictly ignored by Git and must **NEVER** be committed).

Refer to `backend/.env.example` for required environment variables:

```env
MONGODB_URI=mongodb://localhost:27017/
GEMINI_API_KEY=
JWT_SECRET_KEY=skillgap_ai_jwt_super_secret_key_2026_production_grade_32bytes
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440

# Active External Internship API Configurations
ADZUNA_ENABLED=true
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
ADZUNA_MAX_DAYS_OLD=30

INTERNSHIP_SYNC_INTERVAL_HOURS=6
INTERNSHIP_CONFIDENCE_THRESHOLD=0.65
INTERNSHIP_STALE_DAYS=14
```

> **Security Note**: Never hardcode credentials in code, print them in logs, or expose them to frontend components.

---

## 4. Running Backend & Automated Tests

### Start FastAPI Server
```bash
cd backend
.\venv\Scripts\python.exe -m uvicorn main:app --reload
```

### Run Automated Ingestion & Recommendation Tests
```bash
cd backend
.\venv\Scripts\python.exe test_ingestion_system.py
.\venv\Scripts\python.exe test_auth_flow.py
```
