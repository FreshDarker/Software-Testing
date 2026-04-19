# Software Testing Project Report

## Overview

This report documents the testing strategy and implementation for a Career Opportunity Management web application built with FastAPI. The application supports user registration, authentication, job publishing, job listing, and job applications. The design intentionally separates business logic into service functions so that isolated tests and patch-based checks are straightforward.

## Test Plan

### Testing Tools and Frameworks

- `pytest` was selected as the main test runner because it keeps test code concise and is widely used in Python backend projects.
- `fastapi.testclient` was used for API, integration, and system tests because it exercises the FastAPI application without needing a deployed server.
- `unittest.mock.patch` and `MagicMock` were used to isolate dependencies and verify behavior through mocks and patches.

### 1. Unit Tests

Unit tests focus on small pieces of logic without depending on a real running application stack:

- password hashing and token decoding in `tests/unit/test_security.py`
- registration and duplicate-application business rules in `tests/unit/test_services.py`
- patch-based verification that the password hashing function is invoked correctly

### 2. Integration Tests

Integration tests validate cooperation between the service layer, SQLAlchemy models, and the SQLite database:

- persistence of registered users
- creation of jobs by an authenticated owner
- submission of applications by a different authenticated user

### 3. System Tests

System tests simulate a realistic user journey across multiple features:

- loading HTML pages
- registering two users
- logging in and receiving tokens
- creating a job
- listing jobs
- applying to a job

### 4. REST API Tests

REST API tests verify endpoint behavior and defensive handling:

- authentication is required for protected endpoints
- successful login returns a bearer token
- duplicate job applications are rejected safely
- endpoint internals can be isolated with a patched token factory

## Mocks and Patches

Mocks and patches are used to demonstrate dependency isolation:

- `MagicMock` replaces the database session in unit tests where the objective is to validate service logic rather than persistence
- `patch("app.services.get_password_hash")` proves registration delegates password hashing correctly
- `patch("app.main.security.create_access_token")` proves the login endpoint can be tested independently of JWT creation details

## Expected Outcomes

The expected outcomes of this test suite are:

- core service functions behave correctly
- API endpoints return the correct responses for valid inputs
- invalid and unauthorized requests are rejected safely
- realistic user workflows operate across multiple components
- dependency isolation can be demonstrated through patch-based tests

## Challenges and Solutions

- Password handling required secure hashing rather than plain-text storage, so Passlib with bcrypt was used.
- Authentication endpoints needed form-based login support, so `python-multipart` was included.
- The testing strategy needed coverage across multiple levels, so a shared fixture was created to build a temporary SQLite-backed application for each test.

## Conclusion

The project meets the assignment goals by combining a working FastAPI application with an organized multi-layer test suite and written documentation of the testing strategy and expected outcomes.
