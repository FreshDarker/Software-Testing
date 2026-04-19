# Career Opportunity Management Web Application

This project is a FastAPI-based web application for posting and applying to career opportunities. It was structured to satisfy the course assignment requirements for development plus software testing across unit, integration, system, and REST API levels.

## Libraries Used

- fastapi
- uvicorn
- sqlalchemy
- pydantic[email]
- python-jose[cryptography]
- passlib[bcrypt]
- python-multipart
- pytest
- httpx

## Main Features

- User registration
- Login and JWT token generation
- Job creation by authenticated users
- Public job listing
- Job application by authenticated users
- HTML pages for home, signup, and signin

## Project Structure

```text
app/
  database.py
  dependencies.py
  main.py
  models.py
  schemas.py
  security.py
  services.py
tests/
  api/
  integration/
  system/
  unit/
docs/
  test_report.md
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Run Tests

```bash
pytest
```

## Key Endpoints

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/jobs`
- `POST /api/jobs`
- `POST /api/jobs/{job_id}/apply`
- `GET /`
- `GET /signup`
- `GET /signin`
