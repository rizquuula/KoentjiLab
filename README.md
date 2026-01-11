# KoentjiLab - Auth Key Management Dashboard

A modern, fullstack authentication key management dashboard built with FastAPI, HTMX, Jinja2, and TailwindCSS.

## Features

✨ **Key Management**
- Create, read, update, and soft-delete API keys
- Cryptographically secure key generation (`klab_` prefix)
- Masked key display with reveal/copy functionality
- Rate limit tracking and reset capability

📊 **Analytics Dashboard**
- Real-time statistics with date range filtering
- Interactive charts (Chart.js):
  - Keys by subscription type (pie chart)
  - Rate limit usage distribution (bar chart)
  - Daily creation trends (line chart)
- Responsive stats cards

🔐 **Security**
- Environment-based admin authentication
- Secure session management with `itsdangerous`
- Soft deletion for audit trails
- Audit fields (created_by, updated_by, deleted_by)

🎨 **Modern UI/UX**
- Responsive design with TailwindCSS
- HTMX for seamless interactivity
- Alpine.js for reactive components
- Toast notifications
- Modal forms

## Tech Stack

**Backend:**
- FastAPI (async web framework)
- SQLAlchemy with asyncpg (PostgreSQL ORM)
- Pydantic (data validation)
- python-dotenv (configuration)
- itsdangerous (session security)

**Frontend:**
- Jinja2 (templating)
- TailwindCSS (styling via CDN)
- HTMX 2.x (interactivity)
- Alpine.js (reactive UI)
- Chart.js (data visualization)

**Database:**
- PostgreSQL (existing schema compatible)

## Project Structure

```
KoentjiLab/
├── src/
│   ├── main.py              # FastAPI application entry point
│   ├── config.py            # Settings and environment configuration
│   ├── database.py          # Database connection and session management
│   ├── models.py            # SQLAlchemy models
│   ├── schemas.py           # Pydantic schemas
│   ├── services.py          # Business logic and services
│   ├── routers/
│   │   ├── auth.py          # Authentication routes
│   │   ├── dashboard.py     # Analytics dashboard routes
│   │   └── keys.py          # Key management routes
│   ├── templates/
│   │   ├── base.html        # Base template with CDN assets
│   │   ├── login.html       # Login page
│   │   ├── dashboard.html   # Analytics dashboard
│   │   ├── keys/            # Key management templates
│   │   │   ├── list.html
│   │   │   ├── _table.html
│   │   │   ├── _row.html
│   │   │   ├── _form.html
│   │   │   └── _created.html
│   │   └── components/      # Reusable components
│   │       └── _stats_cards.html
│   └── static/
│       └── js/
│           └── charts.js    # Chart.js initialization
├── .env.example             # Environment variables template
├── pyproject.toml           # Project dependencies
└── README.md
```

## Setup Instructions

### Prerequisites

- Python 3.13+
- PostgreSQL database (with existing `authentication_key` table)
- `uv` package manager (or pip)

### 1. Clone and Install Dependencies

```bash
cd /root/eiProject/KoentjiLab

# Install dependencies with uv
uv sync

# Or with pip
pip install -e .
```

### 2. Configure Environment

Create a `.env` file from the example:

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Database Configuration
DATABASE_URL=postgresql+asyncpg://username:password@localhost:5432/koentjilab

# Admin Credentials (change these!)
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your_secure_password_here

# Security (generate a secure random string)
SECRET_KEY=your_secret_key_here_minimum_32_characters

# Application
DEBUG=False
```

**Generate a secure SECRET_KEY:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 3. Verify Database Schema

Ensure your PostgreSQL database has the `authentication_key` table:

```sql
CREATE TABLE public.authentication_key (
    id serial4 NOT NULL,
    "key" varchar(255) NOT NULL,
    device_id varchar(255) NOT NULL,
    "subscription" varchar(255) NULL,
    rate_limit_daily int4 DEFAULT 6000 NULL,
    rate_limit_remaining int4 NULL,
    rate_limit_updated_at timestamp NULL,
    created_by varchar(100) NULL,
    updated_by varchar(100) NULL,
    deleted_by varchar(100) NULL,
    created_at timestamp DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp NULL,
    expired_at timestamp NULL,
    deleted_at timestamp NULL,
    username varchar NULL,
    email varchar NULL,
    CONSTRAINT authentication_key_pkey PRIMARY KEY (id)
);
```

### 4. Run the Application

```bash
# Development mode (with auto-reload)
uv run python src/main.py

# Or production mode with uvicorn directly
uv run uvicorn src.main:app --host 0.0.0.0 --port 8000
```

The application will be available at: **http://localhost:8000**

### 5. Login

Navigate to `http://localhost:8000/auth/login` and use your configured admin credentials.

## Usage Guide

### Dashboard

Access `/dashboard/` to view:
- Total, active, expired, and deleted key counts
- Date range selector (7d, 30d, 90d, custom)
- Charts for subscription distribution, rate limits, and trends

### Key Management

Access `/keys/` to:

**Create Keys:**
1. Click "Create New Key"
2. Fill in device ID (required), username, email, subscription, rate limit
3. Set optional expiration date
4. Save and copy the generated key (shown only once!)

**View Keys:**
- See all keys with masked display
- Click eye icon to reveal full key
- Click copy icon to copy to clipboard

**Edit Keys:**
- Click edit icon on any key row
- Modify details (key itself cannot be changed)

**Delete Keys:**
- Click delete icon (soft delete)
- Key remains in database with `deleted_at` timestamp

**Reset Rate Limit:**
- Click reset icon to restore daily limit

## API Endpoints

### Authentication
- `GET /auth/login` - Login page
- `POST /auth/login` - Process login
- `POST /auth/logout` - Logout
- `GET /auth/check` - Check authentication status

### Dashboard
- `GET /dashboard/` - Dashboard page
- `GET /dashboard/stats` - Get statistics (JSON)
- `GET /dashboard/stats/partial` - Get stats cards (HTML partial)

### Keys
- `GET /keys/` - List keys (with pagination, search, filters)
- `POST /keys/` - Create new key
- `GET /keys/{id}/reveal` - Reveal full key
- `GET /keys/{id}/edit` - Get edit form
- `PUT /keys/{id}` - Update key
- `DELETE /keys/{id}` - Soft delete key
- `POST /keys/{id}/reset-rate-limit` - Reset rate limit

### Utility
- `GET /` - Redirect to dashboard
- `GET /health` - Health check

## Security Considerations

1. **Change default credentials** in `.env` before deploying
2. **Use HTTPS** in production (configure reverse proxy like Nginx)
3. **Secure SECRET_KEY** - generate a strong random key
4. **Database credentials** - use restricted database user
5. **Session cookies** - configured with `httponly` and `samesite=lax`
6. **API keys** - generated with `secrets.token_urlsafe(32)` (256-bit security)

## Development

### Add New Subscription Types

Edit templates to include new subscription options:
- `src/templates/keys/_form.html` (form select)
- Update filtering logic if needed

### Customize Rate Limits

Modify default in `src/services.py`:
```python
rate_limit_daily = Column(Integer, default=6000, nullable=True)
```

### Add More Statistics

Extend `get_dashboard_stats()` in `src/services.py` and update chart rendering in `src/static/js/charts.js`.

## Troubleshooting

**Database connection errors:**
- Verify `DATABASE_URL` in `.env`
- Check PostgreSQL is running
- Ensure database user has necessary permissions

**Login not working:**
- Check `ADMIN_USERNAME` and `ADMIN_PASSWORD` in `.env`
- Verify cookies are enabled in browser
- Check `SECRET_KEY` is set

**Charts not loading:**
- Check browser console for JavaScript errors
- Verify Chart.js CDN is accessible
- Ensure `/static/js/charts.js` is being served

**HTMX updates not working:**
- Check HTMX CDN is accessible
- Verify `HX-Request` headers in router responses
- Check browser network tab for failed requests

## License

MIT License - feel free to use and modify for your projects.

## Credits

Built with ❤️ using:
- [FastAPI](https://fastapi.tiangolo.com/)
- [HTMX](https://htmx.org/)
- [Alpine.js](https://alpinejs.dev/)
- [TailwindCSS](https://tailwindcss.com/)
- [Chart.js](https://www.chartjs.org/)
