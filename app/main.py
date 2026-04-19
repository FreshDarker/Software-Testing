from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from string import Template

from fastapi import Depends, FastAPI, Form, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app import schemas, security, services
from app.database import DatabaseManager
from app.dependencies import get_current_user, get_db, get_optional_current_user
from app.models import User


TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"


def render_template(template_name: str, **context: str) -> str:
    template_text = (TEMPLATES_DIR / template_name).read_text(encoding="utf-8")
    return Template(template_text).safe_substitute(context)


def message_html(message: str | None, color: str) -> str:
    if not message:
        return ""
    return f'<p style="color: {color}; font-weight: 600;">{message}</p>'


def home_page_body(
    current_user: User | None,
    jobs: list[schemas.JobRead] | list[object],
    error_message: str | None = None,
    success_message: str | None = None,
    form_data: dict[str, str] | None = None,
) -> str:
    if current_user is None:
        return render_template(
            "index.html",
            page_title="Career Opportunities",
            content="""
<h1>Career Opportunity Management</h1>
<p>Post jobs, discover opportunities, and apply securely.</p>
<div class="card">
    <h2>Quick Links</h2>
    <p><a href="/signup">Create an account</a></p>
    <p><a href="/signin">Sign in</a></p>
    <p><a href="/docs">Explore the REST API</a></p>
</div>
""".strip(),
        )

    form_data = form_data or {"title": "", "description": "", "location": ""}
    error_html = message_html(error_message, "#b42318")
    success_html = message_html(success_message, "#067647")

    job_cards: list[str] = []
    for job in jobs:
        delete_html = f"""
<form method="post" action="/jobs/{job.id}/delete">
    <button type="submit">Delete Job</button>
</form>
"""
        apply_html = f"""
<form method="post" action="/jobs/{job.id}/apply">
    <label for="cover_letter_{job.id}">Cover Letter</label>
    <textarea id="cover_letter_{job.id}" name="cover_letter" placeholder="Explain why you are a good fit." required></textarea>
    <button type="submit">Apply</button>
</form>
"""
        job_cards.append(
            f"""
<div class="card">
    <h3>{job.title}</h3>
    <p><strong>Location:</strong> {job.location}</p>
    <p>{job.description}</p>
    {delete_html}
    {apply_html}
</div>
""".strip()
        )

    jobs_html = "\n".join(job_cards) or '<div class="card"><p>No jobs posted yet.</p></div>'
    content = f"""
<h1>Welcome, {current_user.full_name}</h1>
<p>You are signed in and can post career opportunities from this page.</p>
<div class="card">
    <form method="post" action="/logout">
        <button type="submit">Log Out</button>
    </form>
</div>
<div class="card">
    <h2>Post a Job</h2>
    {error_html}
    {success_html}
    <form method="post" action="/jobs">
        <label for="title">Job Title</label>
        <input id="title" name="title" placeholder="QA Engineer" value="{form_data["title"]}" required />
        <label for="description">Description</label>
        <textarea id="description" name="description" placeholder="Describe the opportunity." required>{form_data["description"]}</textarea>
        <label for="location">Location</label>
        <input id="location" name="location" placeholder="Remote" value="{form_data["location"]}" required />
        <button type="submit">Publish job</button>
    </form>
</div>
<h2>Available Jobs</h2>
{jobs_html}
""".strip()
    return render_template(
        "index.html",
        page_title="Career Opportunities",
        content=content,
    )


def create_app(database_url: str | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.db = DatabaseManager(database_url)
        app.state.db.create_tables()
        yield

    app = FastAPI(
        title="Career Opportunity Management",
        version="1.0.0",
        lifespan=lifespan,
    )

    @app.get("/", response_class=HTMLResponse)
    def home_page(
        db: Session = Depends(get_db),
        current_user: User | None = Depends(get_optional_current_user),
    ) -> str:
        jobs = services.list_jobs(db)
        return home_page_body(current_user, jobs)

    @app.get("/signup", response_class=HTMLResponse)
    def signup_page() -> str:
        return render_template(
            "register.html",
            page_title="Sign Up",
            error_message="",
        )

    @app.post("/signup")
    def signup_submit(
        full_name: str = Form(...),
        email: str = Form(...),
        password: str = Form(...),
        db: Session = Depends(get_db),
    ) -> Response:
        payload = schemas.UserCreate(
            email=email,
            full_name=full_name,
            password=password,
        )
        try:
            services.register_user(db, payload)
        except (services.ServiceError, ValueError) as exc:
            return HTMLResponse(
                content=render_template(
                    "register.html",
                    page_title="Sign Up",
                    error_message=message_html(str(exc), "#b42318"),
                ),
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return RedirectResponse(url="/signin", status_code=status.HTTP_303_SEE_OTHER)

    @app.get("/signin", response_class=HTMLResponse)
    def signin_page() -> str:
        return render_template(
            "login.html",
            page_title="Sign In",
            error_message="",
        )

    @app.post("/signin")
    def signin_submit(
        username: str = Form(...),
        password: str = Form(...),
        db: Session = Depends(get_db),
    ) -> Response:
        user = services.authenticate_user(db, username, password)
        if user is None:
            return HTMLResponse(
                content=render_template(
                    "login.html",
                    page_title="Sign In",
                    error_message=message_html("Incorrect email or password.", "#b42318"),
                ),
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        token = security.create_access_token(user.email)
        response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
        response.set_cookie(
            key="access_token",
            value=token,
            httponly=True,
            samesite="lax",
        )
        return response

    @app.post("/logout")
    def logout_submit() -> Response:
        response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
        response.delete_cookie("access_token")
        return response

    @app.post("/api/auth/register", response_model=schemas.UserRead, status_code=status.HTTP_201_CREATED)
    def register(payload: schemas.UserCreate, db: Session = Depends(get_db)) -> schemas.UserRead:
        try:
            user = services.register_user(db, payload)
        except services.ServiceError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        return user

    @app.post("/api/auth/login", response_model=schemas.Token)
    def login(
        form_data: OAuth2PasswordRequestForm = Depends(),
        db: Session = Depends(get_db),
    ) -> schemas.Token:
        user = services.authenticate_user(db, form_data.username, form_data.password)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        token = security.create_access_token(user.email)
        return schemas.Token(access_token=token)

    @app.post("/api/jobs", response_model=schemas.JobRead, status_code=status.HTTP_201_CREATED)
    def create_job(
        payload: schemas.JobCreate,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
    ) -> schemas.JobRead:
        return services.create_job(db, current_user, payload)

    @app.get("/api/jobs", response_model=list[schemas.JobRead])
    def get_jobs(db: Session = Depends(get_db)) -> list[schemas.JobRead]:
        return services.list_jobs(db)

    @app.post("/jobs")
    def create_job_from_form(
        title: str = Form(...),
        description: str = Form(...),
        location: str = Form(...),
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
    ) -> Response:
        try:
            payload = schemas.JobCreate(
                title=title,
                description=description,
                location=location,
            )
        except ValueError:
            jobs = services.list_jobs(db)
            return HTMLResponse(
                content=home_page_body(
                    current_user,
                    jobs,
                    error_message="Please enter a longer description. It must be at least 10 characters.",
                    form_data={
                        "title": title,
                        "description": description,
                        "location": location,
                    },
                ),
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        services.create_job(db, current_user, payload)
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

    @app.post("/jobs/{job_id}/delete")
    def delete_job_from_form(
        job_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
    ) -> Response:
        try:
            services.delete_job(db, current_user, job_id)
        except services.ServiceError as exc:
            return HTMLResponse(
                content=home_page_body(
                    current_user,
                    services.list_jobs(db),
                    error_message=str(exc),
                ),
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

    @app.post("/jobs/{job_id}/apply")
    def apply_to_job_from_form(
        job_id: int,
        cover_letter: str = Form(...),
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
    ) -> Response:
        jobs = services.list_jobs(db)
        try:
            payload = schemas.ApplicationCreate(cover_letter=cover_letter)
        except ValueError:
            return HTMLResponse(
                content=home_page_body(
                    current_user,
                    jobs,
                    error_message="Please enter a longer cover letter. It must be at least 10 characters.",
                ),
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        try:
            services.apply_to_job(db, current_user, job_id, payload)
        except services.ServiceError as exc:
            return HTMLResponse(
                content=home_page_body(
                    current_user,
                    jobs,
                    error_message=str(exc),
                ),
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        return HTMLResponse(
            content=home_page_body(
                current_user,
                services.list_jobs(db),
                success_message="Your application was submitted successfully.",
            ),
            status_code=status.HTTP_200_OK,
        )

    @app.post(
        "/api/jobs/{job_id}/apply",
        response_model=schemas.ApplicationRead,
        status_code=status.HTTP_201_CREATED,
    )
    def apply_to_job(
        job_id: int,
        payload: schemas.ApplicationCreate,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
    ) -> schemas.ApplicationRead:
        try:
            return services.apply_to_job(db, current_user, job_id, payload)
        except services.ServiceError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    @app.get("/health")
    def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
