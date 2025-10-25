# DataHub - Advanced CSV File Management System

A comprehensive web application built with Django for managing, analyzing, and processing CSV files with enterprise-level authentication and security features.

![Python Version](https://img.shields.io/badge/python-3.14-blue.svg)
![Django Version](https://img.shields.io/badge/django-5.0-green.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

## Features

### Authentication & Security
- **User Registration** with email verification (6-digit code system)
- **Secure Login** with username or email support
- **Account Lockout Protection** - Automatic lockout after 5 failed login attempts (10-minute duration)
- **OAuth Integration** with email-based Two-Factor Authentication (2FA)
- **Login Attempt Tracking** - Monitor all login attempts with IP address logging
- **Rate Limiting** - Maximum 5 verification codes per hour per email
- **Session Management** - Secure session handling with configurable timeout

### File Management
- **CSV File Upload** - Support for files up to 25MB
- **File Storage Management** - Track user storage usage (75MB total limit)
- **File Validation** - Automatic CSV format validation
- **Active File Tracking** - Monitor and manage uploaded files

### Analytics (In Development)
- Data analysis and visualization features
- CSV data processing capabilities

## Technology Stack

### Backend
- **Django 5.0** - Python web framework
- **Python 3.14** - Programming language
- **SQLite3** - Database (can be configured for PostgreSQL/MySQL)

### Frontend
- **Bootstrap 5** - Responsive CSS framework
- **HTML5/CSS3** - Modern web standards
- **JavaScript** - Client-side interactivity
- **AJAX** - Real-time status updates

### Security
- Django's built-in authentication system
- CSRF protection
- Password hashing (PBKDF2)
- Session security (HttpOnly, SameSite cookies)

## Installation

### Prerequisites
- Python 3.10 or higher
- pip package manager
- Git

### Setup Instructions

1. **Clone the repository**
```bash
git clone https://github.com/khalidtarik/Datahub.git
cd Datahub
```

2. **Create virtual environment**
```bash
python -m venv venv
```

3. **Activate virtual environment**
- Windows:
  ```bash
  venv\Scripts\activate
  ```
- macOS/Linux:
  ```bash
  source venv/bin/activate
  ```

4. **Install dependencies**
```bash
pip install -r requirements.txt
```

5. **Configure environment variables**

Create a `.env` file in the project root:
```env
SECRET_KEY=your-secret-key-here
DEBUG=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

6. **Run migrations**
```bash
python manage.py migrate
```

7. **Create superuser (optional)**
```bash
python manage.py createsuperuser
```

8. **Run development server**
```bash
python manage.py runserver
```

9. **Access the application**
- Open browser and navigate to `http://127.0.0.1:8000/`
- Admin panel: `http://127.0.0.1:8000/admin/`

## Configuration

### Email Settings (Gmail SMTP)

1. Enable 2-Step Verification on your Google Account
2. Generate an App Password:
   - Go to Google Account Settings → Security
   - Under "2-Step Verification", find "App passwords"
   - Generate a new app password for "Mail"
3. Update `settings.py` or `.env` with your credentials

### Database Configuration

Default: SQLite (for development)

For production, configure PostgreSQL or MySQL in `settings.py`:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'datahub_db',
        'USER': 'your_user',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

## Project Structure

```
datahub/
├── authentication/          # User authentication and OAuth
│   ├── models.py           # User, VerificationCode, LoginAttempt, OAuth2FAToken
│   ├── views.py            # Registration, login, verification views
│   ├── forms.py            # Registration and login forms
│   ├── email_utils.py      # Email sending utilities
│   └── urls.py             # Authentication URL routing
├── core/                   # Main application logic
│   ├── views.py            # Home page and core views
│   └── urls.py             # Core URL routing
├── files/                  # File management
│   ├── models.py           # CSVFile model
│   └── views.py            # File upload and management
├── analytics/              # Data analysis (in development)
├── templates/              # HTML templates
│   ├── authentication/     # Auth-related templates
│   ├── core/              # Core templates
│   └── base.html          # Base template
├── static/                # CSS, JS, images
├── media/                 # User-uploaded files
├── datahub_project/       # Project settings
│   ├── settings.py        # Django settings
│   ├── urls.py            # Main URL configuration
│   └── wsgi.py            # WSGI configuration
└── manage.py              # Django management script
```

## Usage

### User Registration
1. Navigate to `/auth/register/`
2. Fill in username, email, and password
3. Receive 6-digit verification code via email
4. Enter code on verification page (valid for 5 minutes)
5. Account created and automatically logged in

### Login
1. Navigate to `/auth/login/`
2. Enter username/email and password
3. Access granted (if credentials valid)
4. Account locks after 5 failed attempts for 10 minutes

### OAuth Login
1. Click "Login with TestX" button
2. Enter email address
3. Receive verification email with Verify/Deny buttons
4. Click "Verify" to login or "Deny" to reject
5. Token valid for 10 minutes

## Security Features

### Email Verification
- 6-digit random code generation
- 5-minute expiration time
- Single-use codes
- Rate limiting (5 codes per hour)

### Account Protection
- Automatic lockout after 5 failed login attempts
- 10-minute lockout duration
- Email notification on account lock
- Login attempt tracking with IP addresses

### Session Security
- 24-hour session timeout
- HttpOnly cookies (XSS protection)
- SameSite cookies (CSRF protection)
- Secure session management

### Password Security
- Minimum 8 characters
- Django's built-in password validators
- PBKDF2 hashing algorithm
- Password confirmation required

## API Endpoints

### Authentication
- `POST /auth/register/` - User registration
- `POST /auth/verify/` - Email verification
- `POST /auth/login/` - User login
- `POST /auth/logout/` - User logout
- `POST /auth/oauth-login/` - OAuth login initiation
- `GET /auth/oauth-verify/<token>/` - OAuth verification
- `GET /auth/oauth-deny/<token>/` - OAuth denial

### AJAX Endpoints
- `POST /auth/resend-code/` - Resend verification code
- `GET /auth/oauth-check-status/` - Check OAuth verification status

## Development

### Running Tests
```bash
python manage.py test
```

### Creating Migrations
```bash
python manage.py makemigrations
```

### Applying Migrations
```bash
python manage.py migrate
```

### Collecting Static Files
```bash
python manage.py collectstatic
```

## Deployment

### Production Checklist
- [ ] Set `DEBUG = False` in settings
- [ ] Configure production database (PostgreSQL/MySQL)
- [ ] Set up proper `SECRET_KEY`
- [ ] Configure `ALLOWED_HOSTS`
- [ ] Set up static file serving (Nginx/Apache)
- [ ] Configure HTTPS
- [ ] Set `SESSION_COOKIE_SECURE = True`
- [ ] Set `CSRF_COOKIE_SECURE = True`
- [ ] Set up email backend for production
- [ ] Configure logging
- [ ] Set up backup system

### Recommended Production Stack
- **Web Server**: Nginx or Apache
- **Application Server**: Gunicorn or uWSGI
- **Database**: PostgreSQL
- **Cache**: Redis
- **Static Files**: AWS S3 or CDN

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Author

**Khalid Tarik**
- GitHub: [@khalidtarik](https://github.com/khalidtarik)

## Acknowledgments

- Django documentation and community
- Bootstrap framework
- Python community
- Open-source contributors

## Support

For support, please open an issue in the GitHub repository or contact the maintainer.

## Roadmap

### Planned Features
- [ ] Password reset functionality
- [ ] User profile management
- [ ] Advanced CSV analytics dashboard
- [ ] Data visualization charts
- [ ] Export processed data
- [ ] API for third-party integrations
- [ ] Multi-language support
- [ ] Dark mode theme
- [ ] Email notification preferences
- [ ] Two-factor authentication for regular login (TOTP)

## Screenshots

### Registration with Email Verification
![Registration Flow](docs/screenshots/registration.png)

### Secure Login
![Login Page](docs/screenshots/login.png)

### OAuth 2FA
![OAuth Login](docs/screenshots/oauth.png)

### Dashboard
![Dashboard](docs/screenshots/dashboard.png)

---

**Built with ❤️ using Django**
