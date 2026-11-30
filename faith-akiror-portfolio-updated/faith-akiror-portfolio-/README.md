# Faith Akiror — Portfolio & Content Management System

A production-ready, database-driven personal portfolio and Content Management System (CMS) built with **Python**, **Django**, and **Django REST Framework** for **Faith Akiror** (Full-Stack Developer, UI/UX Designer, Graphic Designer, and Creative Technologist based in Uganda).

> **Brand Statement:** “Building meaningful digital experiences through technology, design, and purpose.”

---

## Key Features

- **100% Database-Driven CMS:** Edit global identity, brand colors, navigation items, section order/visibility, hero animated headlines, portrait, biography, experience timeline, professional development, projects, multi-image UI/UX mockups, skills, education/certifications, social links, and contact settings directly in Django Admin without touching source code.
- **UI/UX & Digital Product Design Showcase:** Dedicated showcase supporting mobile device mockups (iOS/Android), desktop browser previews, problem/process/solution case studies, multi-screenshot galleries, and Figma prototype links.
- **Project Portfolio & Category Filtering:** Supports all 8 project categories (*Mobile App Design*, *Web App Design*, *Website Design*, *UI/UX Case Study*, *Dashboard Design*, *Graphic Design*, *Branding and Visual Identity*, *Full-Stack Development*) with instant filtering and dedicated case study detail pages (`/projects/<slug>/`), plus read-only DRF endpoints (`/api/v1/projects/`).
- **Genuine CV PDF Download System:** Upload or replace the CV PDF via Django Admin. Validates real PDF headers (`%PDF-`), verifies file existence before serving, streams with `Content-Type: application/pdf` and `Faith_Akilor_CV.pdf` download filename, and displays a helpful message if no PDF is uploaded yet.
- **Secure Contact Form:** Server-side validation, CSRF protection, honeypot spam protection, IP rate limiting, database persistence (`ContactMessage`), and environment-configured email delivery.
- **Draft & Preview Workflow:** Mark projects, experiences, or education items as *Draft* and preview them safely when logged in as staff via `?preview=1`.
- **SEO & Accessibility:** Semantic HTML5, keyboard navigation, `prefers-reduced-motion` support, Open Graph metadata, JSON-LD structured data, dynamic `/sitemap.xml`, and `/robots.txt`.

---

## Technology Stack

- **Backend:** Python 3.11+, Django 5.1, Django REST Framework, Pillow
- **Database:** SQLite (local development) / PostgreSQL via `DATABASE_URL` (production)
- **Static & Media Serving:** WhiteNoise (static files), Django `FileSystemStorage` (media uploads; ready for S3/cloud storage in production)
- **Frontend:** Django Templates, custom CSS design system (`static/css/main.css`), vanilla JavaScript (`static/js/main.js`), Lucide Icons (`static/vendor/lucide.min.js`)
- **Testing:** `pytest` & `pytest-django`

---

## Local Development Setup

### 1. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and update values as needed:

```bash
cp .env.example .env
```

Key environment variables:

| Variable | Description | Local Default |
|---|---|---|
| `DJANGO_SECRET_KEY` | Cryptographic signing key | Dev fallback when `DJANGO_DEBUG=True` |
| `DJANGO_DEBUG` | Enable debug mode (`True` / `False`) | `True` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames | `localhost,127.0.0.1` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated trusted origins | `http://localhost:8000,http://127.0.0.1:8000` |
| `DJANGO_ADMIN_URL` | Protected URL path for Django Admin | `studio-admin/` |
| `DJANGO_SECURE_SSL` | Enforce HTTPS redirect & secure cookies (`False` locally, `True` in prod) | `False` |
| `DATABASE_URL` | PostgreSQL connection string (`postgres://...`). Leave empty for local SQLite | SQLite (`db.sqlite3`) |
| `EMAIL_BACKEND` | Django email backend | `django.core.mail.backends.console.EmailBackend` |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_USE_TLS` | SMTP server configuration for production | `smtp.gmail.com` / `587` / `True` |
| `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | SMTP credentials | Empty |
| `DEFAULT_FROM_EMAIL` | Sender email address | `noreply@faithakilor.dev` |
| `CONTACT_RECIPIENT_EMAIL` | Destination inbox for contact inquiries | Empty |

### 3. Run migrations and seed initial portfolio data

```bash
python manage.py migrate
python manage.py seed_portfolio
```

### 4. Create an administrator account

```bash
python manage.py createsuperuser
```

### 5. Start the development server

```bash
python manage.py runserver
```

- Public website: `http://127.0.0.1:8000/`
- Admin CMS dashboard: `http://127.0.0.1:8000/studio-admin/` (or the path set in `DJANGO_ADMIN_URL`)

---

## Running Tests & Verification

```bash
python manage.py check
pytest -v
```

---

## Using the Admin CMS Dashboard

Log in at `/studio-admin/` using your superuser account:

### Upload Your Portrait Photo
1. Go to **Hero Section** (under *Portfolio Content & CMS*).
2. Open the active Hero entry, upload your professional photo under **Portrait**, update **Portrait alt** if desired, and click **Save**.
3. Optionally upload a secondary studio photo in **About Section**.

### Upload or Replace Your CV PDF
1. Go to **CV Management** (`CVDocument`).
2. Open **Faith Akilor CV**.
3. Upload your real `.pdf` file in **Cv file** (non-PDF or empty files are rejected automatically).
4. Confirm **Download filename** (e.g., `Faith_Akilor_CV.pdf`), ensure **Is visible** and **Is active** are checked, and click **Save**.
5. Click **Test Download** in the admin row or test `/cv/download/` on the public site.

### Add Your Real Social Links & Contact Email
1. Go to **Global Site Settings** to set **Contact email**, **Contact recipient email**, and optionally **Whatsapp number**.
2. Go to **Social Links**, paste your real **LinkedIn**, **GitHub**, and **X** profile URLs, and check **Is visible**. (Unconfigured links stay hidden so visitors never encounter broken links.)

### Manage Projects, Screenshots, & Draft Previews
- In **Projects & Design Case Studies**, add or edit projects, assign multiple categories, paste real GitHub/Live/Figma links, attach screenshots/mockups inline under **Project Screenshots & Mockups**, set **Status** to *Draft* or *Published*, and click **Preview** to inspect drafts before publishing.
- In **Page Sections (Order & Headings)**, edit section headings/descriptions, reorder sections, or hide any section without editing code.

---

## Production Deployment Guide

1. Set production environment variables:
   - `DJANGO_DEBUG=False`
   - `DJANGO_SECRET_KEY=<long-random-50+-char-key>`
   - `DJANGO_ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com`
   - `DJANGO_CSRF_TRUSTED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com`
   - `DJANGO_SECURE_SSL=True`
   - `DATABASE_URL=postgres://<user>:<password>@<host>:5432/<dbname>`
   - Configure SMTP credentials (`EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`, `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `CONTACT_RECIPIENT_EMAIL`).
2. Install production server (if deploying with Gunicorn):
   ```bash
   pip install gunicorn
   ```
3. Run migrations, seed initial records (first deploy), collect static files, and run deployment check:
   ```bash
   python manage.py migrate
   python manage.py seed_portfolio
   python manage.py collectstatic --noinput
   python manage.py check --deploy
   ```
4. Launch WSGI server (`Procfile` included):
   ```bash
   gunicorn config.wsgi:application
   ```
5. Mount persistent storage (or configure S3 via `django-storages`) for `/media/` so uploaded portraits, project screenshots, and CV PDFs persist across deployments.
