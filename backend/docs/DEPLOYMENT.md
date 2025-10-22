# Deployment Guide - FastAPI Task Management System

**Document Version**: 1.0
**Last Updated**: 2025-10-22
**Target Environment**: Production & Development

---

## Table of Contents

1. [Development Setup](#development-setup)
2. [Production Deployment](#production-deployment)
3. [Docker Deployment](#docker-deployment)
4. [Environment Variables](#environment-variables)
5. [Database Setup](#database-setup)
6. [Security Configuration](#security-configuration)
7. [Reverse Proxy Setup](#reverse-proxy-setup)
8. [Systemd Service](#systemd-service)
9. [Production Readiness Checklist](#production-readiness-checklist)
10. [Troubleshooting](#troubleshooting)

---

## Development Setup

### Prerequisites

- Python 3.13+ (or 3.11+)
- MariaDB 10.5+ or MySQL 8.0+
- Git
- pip and virtualenv

### Step-by-Step Development Setup

#### 1. Clone Repository

```bash
# Clone the repository
git clone <repository-url>
cd tasks

# Or if already cloned
cd /home/fvasquez/Code/FastApi/tasks
```

#### 2. Create Virtual Environment

```bash
# Create virtual environment
python3 -m venv .venv

# Activate on Linux/Mac
source .venv/bin/activate

# Activate on Windows
.venv\Scripts\activate
```

#### 3. Install Dependencies

```bash
# Install production dependencies
pip install -r requirements.txt

# Install development dependencies (optional)
pip install -r requirements-dev.txt
```

#### 4. Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your settings
nano .env  # or vim, code, etc.
```

**Minimum required in `.env`**:
```env
# Application
SECRET_KEY=your-very-secret-key-change-this-in-production
DEBUG=True

# Database
DATABASE_URL=mysql+pymysql://tasks_user:secure_password@localhost:3306/Tasks

# CORS (for development)
CORS_ORIGINS=["http://localhost:3000","http://localhost:8080"]
```

#### 5. Setup Database

**Create Database** (run as MySQL root):
```sql
CREATE DATABASE Tasks CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'tasks_user'@'localhost' IDENTIFIED BY 'secure_password';

GRANT ALL PRIVILEGES ON Tasks.* TO 'tasks_user'@'localhost';

FLUSH PRIVILEGES;
```

**Or use the setup script**:
```bash
# Edit setup_database.sql with your password
sudo mysql < setup_database.sql
```

#### 6. Run Database Migrations

```bash
# Generate initial migration (if not exists)
alembic revision --autogenerate -m "Initial schema"

# Apply migrations
alembic upgrade head
```

#### 7. Seed Database

```bash
# Seed default roles, permissions, and sample data
python app/seed_data.py
```

**Default admin credentials**:
- Email: `admin@example.com`
- Password: `Admin123!`

**IMPORTANT**: Change admin password after first login!

#### 8. Run Development Server

```bash
# Start server with auto-reload
uvicorn app.main:app --reload

# Or with custom host/port
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 9. Verify Installation

**Check API documentation**:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

**Test health endpoint**:
```bash
curl http://localhost:8000/health
```

**Test login**:
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -d "username=admin@example.com&password=Admin123!"
```

---

## Production Deployment

### Prerequisites

- Ubuntu 20.04+ or similar Linux distribution
- Python 3.13+ (or 3.11+)
- MariaDB 10.5+ or MySQL 8.0+
- Nginx (reverse proxy)
- Sudo access
- Domain name (optional but recommended)
- SSL certificate (Let's Encrypt recommended)

### Production Setup Steps

#### 1. Create Application User

```bash
# Create dedicated user for application
sudo useradd -m -s /bin/bash tasks
sudo su - tasks
```

#### 2. Clone and Setup Application

```bash
# Clone repository
git clone <repository-url> /home/tasks/app
cd /home/tasks/app

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

#### 3. Configure Environment

```bash
# Create .env file
nano /home/tasks/app/.env
```

**Production `.env`** (CRITICAL - Secure these values!):
```env
# Application
SECRET_KEY=<generate-strong-random-key-64-chars>
DEBUG=False
ENVIRONMENT=production

# Database (use production credentials)
DATABASE_URL=mysql+pymysql://tasks_prod:very_secure_password@localhost:3306/TasksProd

# Security
ALLOWED_HOSTS=["yourdomain.com","api.yourdomain.com"]
CORS_ORIGINS=["https://yourdomain.com","https://app.yourdomain.com"]

# Server
HOST=127.0.0.1
PORT=8000
WORKERS=4
```

**Generate SECRET_KEY**:
```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

#### 4. Setup Production Database

```bash
# Login to MySQL as root
sudo mysql

# Run these SQL commands
CREATE DATABASE TasksProd CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'tasks_prod'@'localhost' IDENTIFIED BY 'very_secure_password';

GRANT ALL PRIVILEGES ON TasksProd.* TO 'tasks_prod'@'localhost';

FLUSH PRIVILEGES;
EXIT;
```

#### 5. Run Migrations and Seed

```bash
# Activate virtualenv
source /home/tasks/app/.venv/bin/activate

# Run migrations
cd /home/tasks/app
alembic upgrade head

# Seed default data
python app/seed_data.py

# IMMEDIATELY change admin password
# (Login and use API to update password)
```

#### 6. Test Application

```bash
# Test run
uvicorn app.main:app --host 127.0.0.1 --port 8000

# In another terminal, test
curl http://127.0.0.1:8000/health

# If working, stop with Ctrl+C
```

---

## Docker Deployment

### Dockerfile

Create `/home/fvasquez/Code/FastApi/tasks/Dockerfile`:

```dockerfile
# Use official Python runtime
FROM python:3.13-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (for caching)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 tasks && chown -R tasks:tasks /app
USER tasks

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD python -c "import requests; requests.get('http://localhost:8000/health')"

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### docker-compose.yml

Create `/home/fvasquez/Code/FastApi/tasks/docker-compose.yml`:

```yaml
version: '3.8'

services:
  # MariaDB database
  db:
    image: mariadb:10.11
    container_name: tasks_db
    restart: unless-stopped
    environment:
      MYSQL_ROOT_PASSWORD: ${DB_ROOT_PASSWORD:-rootpassword}
      MYSQL_DATABASE: Tasks
      MYSQL_USER: tasks_user
      MYSQL_PASSWORD: ${DB_PASSWORD:-taskpassword}
    volumes:
      - db_data:/var/lib/mysql
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql:ro
    ports:
      - "3306:3306"
    networks:
      - tasks_network
    healthcheck:
      test: ["CMD", "healthcheck.sh", "--connect", "--innodb_initialized"]
      interval: 10s
      timeout: 5s
      retries: 5

  # FastAPI application
  app:
    build: .
    container_name: tasks_app
    restart: unless-stopped
    depends_on:
      db:
        condition: service_healthy
    environment:
      DATABASE_URL: mysql+pymysql://tasks_user:${DB_PASSWORD:-taskpassword}@db:3306/Tasks
      SECRET_KEY: ${SECRET_KEY}
      DEBUG: "False"
      CORS_ORIGINS: ${CORS_ORIGINS:-["http://localhost"]}
    ports:
      - "8000:8000"
    volumes:
      - ./app:/app/app:ro
    networks:
      - tasks_network
    healthcheck:
      test: ["CMD", "python", "-c", "import requests; requests.get('http://localhost:8000/health')"]
      interval: 30s
      timeout: 10s
      retries: 3
    command: >
      sh -c "
        echo 'Waiting for database...' &&
        sleep 5 &&
        alembic upgrade head &&
        python app/seed_data.py &&
        uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
      "

  # Nginx reverse proxy (optional)
  nginx:
    image: nginx:alpine
    container_name: tasks_nginx
    restart: unless-stopped
    depends_on:
      - app
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    networks:
      - tasks_network

volumes:
  db_data:
    driver: local

networks:
  tasks_network:
    driver: bridge
```

### .env for Docker

Create `.env.docker`:

```env
DB_ROOT_PASSWORD=very_secure_root_password
DB_PASSWORD=very_secure_tasks_password
SECRET_KEY=<generate-64-char-secret>
CORS_ORIGINS=["https://yourdomain.com"]
```

### Docker Commands

```bash
# Build and start
docker-compose up -d --build

# View logs
docker-compose logs -f app

# Stop
docker-compose down

# Stop and remove volumes
docker-compose down -v

# Restart application only
docker-compose restart app

# Execute commands in container
docker-compose exec app alembic upgrade head
docker-compose exec app python app/seed_data.py

# Access database
docker-compose exec db mysql -u tasks_user -p Tasks
```

---

## Environment Variables

### Complete Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SECRET_KEY` | Yes | - | JWT signing key (64+ chars random) |
| `DATABASE_URL` | Yes | - | Database connection string |
| `DEBUG` | No | False | Enable debug mode (dev only) |
| `ENVIRONMENT` | No | production | Environment name |
| `CORS_ORIGINS` | No | [] | Allowed CORS origins (JSON array) |
| `ALLOWED_HOSTS` | No | ["*"] | Allowed host headers |
| `HOST` | No | 0.0.0.0 | Server bind address |
| `PORT` | No | 8000 | Server port |
| `WORKERS` | No | 4 | Number of worker processes |

### Generating Secure SECRET_KEY

```bash
# Method 1: Python secrets module
python3 -c "import secrets; print(secrets.token_urlsafe(64))"

# Method 2: OpenSSL
openssl rand -base64 64 | tr -d '\n'

# Method 3: urandom
head -c 64 /dev/urandom | base64 | tr -d '\n'
```

**Example SECRET_KEY**:
```
mN8xQzV_pR7dL2kS9vF4jH6nB3yT8wE1aC5gK0mP7qZ_zX4cV9bN2lM6sH3fJ8rT
```

---

## Database Setup

### Production Database Configuration

**Create dedicated database user**:
```sql
-- DO NOT use root in production
CREATE USER 'tasks_prod'@'localhost' IDENTIFIED BY 'very_secure_password';

-- Grant only necessary privileges
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, INDEX, ALTER, DROP
ON TasksProd.* TO 'tasks_prod'@'localhost';

FLUSH PRIVILEGES;
```

### Database Backup Strategy

**Manual Backup**:
```bash
# Full backup
mysqldump -u tasks_prod -p TasksProd > backup_$(date +%Y%m%d_%H%M%S).sql

# Compressed backup
mysqldump -u tasks_prod -p TasksProd | gzip > backup_$(date +%Y%m%d).sql.gz
```

**Automated Backup (Cron)**:
```bash
# Edit crontab
crontab -e

# Add daily backup at 2 AM
0 2 * * * mysqldump -u tasks_prod -p'password' TasksProd | gzip > /backups/tasks_$(date +\%Y\%m\%d).sql.gz

# Add weekly cleanup (keep 30 days)
0 3 * * 0 find /backups -name "tasks_*.sql.gz" -mtime +30 -delete
```

**Restore from Backup**:
```bash
# Decompress and restore
gunzip < backup_20251022.sql.gz | mysql -u tasks_prod -p TasksProd

# Or restore directly
mysql -u tasks_prod -p TasksProd < backup_20251022.sql
```

---

## Security Configuration

### HTTPS/TLS Setup (Let's Encrypt)

**Install Certbot**:
```bash
sudo apt update
sudo apt install certbot python3-certbot-nginx
```

**Obtain Certificate**:
```bash
# For nginx
sudo certbot --nginx -d yourdomain.com -d api.yourdomain.com

# For standalone (stop nginx first)
sudo systemctl stop nginx
sudo certbot certonly --standalone -d yourdomain.com
sudo systemctl start nginx
```

**Auto-renewal**:
```bash
# Test renewal
sudo certbot renew --dry-run

# Certbot auto-renews via systemd timer
sudo systemctl status certbot.timer
```

### Security Headers

Add to nginx config (see Reverse Proxy section):
```nginx
# Security headers (already in nginx.conf example)
add_header X-Content-Type-Options "nosniff" always;
add_header X-Frame-Options "SAMEORIGIN" always;
add_header X-XSS-Protection "1; mode=block" always;
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
```

### Firewall Configuration

```bash
# Enable UFW firewall
sudo ufw enable

# Allow SSH (IMPORTANT - don't lock yourself out!)
sudo ufw allow 22/tcp

# Allow HTTP and HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Block direct access to application port
sudo ufw deny 8000/tcp

# Check status
sudo ufw status
```

---

## Reverse Proxy Setup (Nginx)

### Install Nginx

```bash
sudo apt update
sudo apt install nginx
```

### Nginx Configuration

Create `/etc/nginx/sites-available/tasks`:

```nginx
# Upstream application servers
upstream tasks_app {
    server 127.0.0.1:8000;
    # Add more servers for load balancing
    # server 127.0.0.1:8001;
    # server 127.0.0.1:8002;
}

# HTTP server (redirect to HTTPS)
server {
    listen 80;
    listen [::]:80;
    server_name yourdomain.com api.yourdomain.com;

    # Let's Encrypt validation
    location /.well-known/acme-challenge/ {
        root /var/www/html;
    }

    # Redirect all HTTP to HTTPS
    location / {
        return 301 https://$host$request_uri;
    }
}

# HTTPS server
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name yourdomain.com api.yourdomain.com;

    # SSL certificates (Let's Encrypt)
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    ssl_trusted_certificate /etc/letsencrypt/live/yourdomain.com/chain.pem;

    # SSL configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers 'ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256';
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;

    # Security headers
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;

    # Logging
    access_log /var/log/nginx/tasks_access.log;
    error_log /var/log/nginx/tasks_error.log;

    # Client body size (for file uploads if added)
    client_max_body_size 10M;

    # Proxy to FastAPI application
    location / {
        proxy_pass http://tasks_app;
        proxy_http_version 1.1;

        # Proxy headers
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $server_name;

        # WebSocket support (if needed in future)
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";

        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;

        # Buffering
        proxy_buffering on;
        proxy_buffer_size 4k;
        proxy_buffers 8 4k;
        proxy_busy_buffers_size 8k;
    }

    # Health check endpoint (optional monitoring)
    location /health {
        proxy_pass http://tasks_app/health;
        access_log off;
    }

    # Static files (if added in future)
    # location /static/ {
    #     alias /home/tasks/app/static/;
    #     expires 30d;
    #     add_header Cache-Control "public, immutable";
    # }
}
```

### Enable Site

```bash
# Create symbolic link
sudo ln -s /etc/nginx/sites-available/tasks /etc/nginx/sites-enabled/

# Test configuration
sudo nginx -t

# Reload nginx
sudo systemctl reload nginx

# Enable nginx on boot
sudo systemctl enable nginx
```

---

## Systemd Service

### Create Service File

Create `/etc/systemd/system/tasks.service`:

```ini
[Unit]
Description=FastAPI Task Management System
After=network.target mariadb.service
Requires=mariadb.service

[Service]
Type=notify
User=tasks
Group=tasks
WorkingDirectory=/home/tasks/app
Environment="PATH=/home/tasks/app/.venv/bin"
ExecStart=/home/tasks/app/.venv/bin/uvicorn app.main:app \
    --host 127.0.0.1 \
    --port 8000 \
    --workers 4 \
    --log-level info \
    --access-log \
    --use-colors

# Restart policy
Restart=always
RestartSec=10s

# Security hardening
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/home/tasks/app/logs

# Logging
StandardOutput=journal
StandardError=journal
SyslogIdentifier=tasks

[Install]
WantedBy=multi-user.target
```

### Service Management

```bash
# Reload systemd
sudo systemctl daemon-reload

# Start service
sudo systemctl start tasks

# Check status
sudo systemctl status tasks

# Enable on boot
sudo systemctl enable tasks

# View logs
sudo journalctl -u tasks -f

# Restart service
sudo systemctl restart tasks

# Stop service
sudo systemctl stop tasks
```

---

## Production Readiness Checklist

### Pre-Deployment

- [ ] Environment variables configured
- [ ] SECRET_KEY changed from default (64+ random chars)
- [ ] Database created and migrated
- [ ] Data seeded (roles, permissions, admin user)
- [ ] Admin password changed from default
- [ ] CORS origins set correctly (production domains only)
- [ ] DEBUG=False in production
- [ ] Database user has limited privileges (not root)
- [ ] Database backups configured
- [ ] Firewall configured (UFW or iptables)

### Security

- [ ] HTTPS configured (Let's Encrypt or commercial cert)
- [ ] Security headers enabled (X-Frame-Options, etc.)
- [ ] SSL/TLS configuration strong (TLS 1.2+)
- [ ] Rate limiting configured (nginx or application level)
- [ ] Sensitive files not exposed (.env, .git)
- [ ] Application user is non-root
- [ ] File permissions correct (644 for files, 755 for dirs)

### Monitoring & Logging

- [ ] Logging configured (systemd journal or file)
- [ ] Error tracking setup (Sentry recommended)
- [ ] Application metrics (Prometheus/Datadog)
- [ ] Database monitoring
- [ ] Disk space monitoring
- [ ] Alerting configured
- [ ] Health check endpoint working

### Performance

- [ ] Database indexes created (see PERFORMANCE.md)
- [ ] Connection pooling configured
- [ ] Number of workers appropriate for CPU cores
- [ ] Load tested with expected traffic
- [ ] Response time targets met (p95 < 500ms)

### Operational

- [ ] Backup strategy defined and tested
- [ ] Restore procedure tested
- [ ] Systemd service enabled
- [ ] Nginx configured and enabled
- [ ] SSL auto-renewal tested
- [ ] Documentation complete
- [ ] Deployment procedure documented
- [ ] Rollback procedure defined
- [ ] On-call rotation defined (if needed)

---

## Troubleshooting

### Application Won't Start

**Check logs**:
```bash
# Systemd logs
sudo journalctl -u tasks -n 100 --no-pager

# Or manual run to see errors
cd /home/tasks/app
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Common issues**:
- Database connection failed: Check DATABASE_URL in .env
- Port already in use: Check if another process using port 8000
- Module not found: Reinstall requirements.txt
- Permission denied: Check file ownership and permissions

### Database Connection Errors

**Test connection**:
```bash
# Login to database
mysql -u tasks_prod -p TasksProd

# Test from Python
python3 -c "from app.database import engine; engine.connect()"
```

**Common issues**:
- Can't connect to MySQL: Check if MariaDB is running
- Access denied: Check user credentials in .env
- Unknown database: Create database first
- Too many connections: Increase max_connections or reduce pool_size

### 502 Bad Gateway (Nginx)

**Causes**:
- Application not running
- Application crashed
- Wrong upstream port

**Check**:
```bash
# Is application running?
sudo systemctl status tasks

# Is port 8000 listening?
sudo netstat -tlnp | grep 8000

# Test application directly
curl http://127.0.0.1:8000/health
```

### Performance Issues

**Check resource usage**:
```bash
# CPU and memory
top
htop

# Disk usage
df -h
du -sh /home/tasks/app/*

# Database processes
mysqladmin -u root -p processlist
```

**Check slow queries**:
```sql
-- Enable slow query log
SET GLOBAL slow_query_log = 'ON';
SET GLOBAL long_query_time = 1;  -- queries > 1 second

-- View slow queries
SELECT * FROM mysql.slow_log;
```

### SSL Certificate Issues

**Check certificate**:
```bash
# Test SSL
sudo certbot certificates

# Test with OpenSSL
openssl s_client -connect yourdomain.com:443
```

**Renew certificate**:
```bash
# Force renewal
sudo certbot renew --force-renewal

# Reload nginx
sudo systemctl reload nginx
```

---

## Deployment Workflow

### Initial Deployment

1. Prepare server (OS, packages, users)
2. Install dependencies (Python, MariaDB, Nginx)
3. Clone application code
4. Setup virtual environment
5. Configure environment variables
6. Create and migrate database
7. Seed initial data
8. Configure systemd service
9. Configure nginx reverse proxy
10. Setup SSL certificate
11. Start services
12. Verify deployment
13. Configure monitoring
14. Setup backups

### Updating Deployment

```bash
# 1. Backup database
mysqldump -u tasks_prod -p TasksProd | gzip > backup_pre_update.sql.gz

# 2. Pull new code
cd /home/tasks/app
git pull origin main

# 3. Activate virtualenv
source .venv/bin/activate

# 4. Update dependencies
pip install -r requirements.txt

# 5. Run migrations
alembic upgrade head

# 6. Restart application
sudo systemctl restart tasks

# 7. Check logs
sudo journalctl -u tasks -f

# 8. Test
curl https://yourdomain.com/health
```

### Rollback Procedure

```bash
# 1. Stop application
sudo systemctl stop tasks

# 2. Rollback code
cd /home/tasks/app
git reset --hard <previous-commit-hash>

# 3. Rollback database
alembic downgrade -1  # Or restore from backup

# 4. Restart application
sudo systemctl start tasks

# 5. Verify
curl https://yourdomain.com/health
```

---

## Additional Resources

- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)
- [Uvicorn Deployment](https://www.uvicorn.org/deployment/)
- [Nginx Documentation](https://nginx.org/en/docs/)
- [Let's Encrypt](https://letsencrypt.org/)
- [MariaDB Documentation](https://mariadb.com/kb/en/documentation/)

---

**Deployment Guide Complete**
**Last Updated**: 2025-10-22
**Maintained By**: DevOps Team
