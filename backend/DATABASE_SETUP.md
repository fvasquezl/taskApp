# Database Setup Guide

This guide explains how to set up the MariaDB database for the Task Management API.

## Prerequisites

- MariaDB/MySQL installed on your system
- Root or administrative access to MariaDB

## Setup Steps

### Option 1: Using the SQL Script (Recommended)

1. Run the setup script as root:
```bash
sudo mysql < setup_database.sql
```

2. Verify the database was created:
```bash
sudo mysql -e "SHOW DATABASES LIKE 'Tasks';"
```

### Option 2: Manual Setup

1. Connect to MariaDB as root:
```bash
sudo mysql
```

2. Create the database:
```sql
CREATE DATABASE IF NOT EXISTS Tasks
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
```

3. (Optional) Create a dedicated user:
```sql
CREATE USER IF NOT EXISTS 'taskuser'@'localhost' IDENTIFIED BY 'yourpassword';
GRANT ALL PRIVILEGES ON Tasks.* TO 'taskuser'@'localhost';
FLUSH PRIVILEGES;
```

4. Exit MySQL:
```sql
EXIT;
```

### Option 3: Using Root with Password Authentication

If you want to use the root user with password authentication (for development):

1. Connect to MariaDB as root:
```bash
sudo mysql
```

2. Set a password for root user:
```sql
ALTER USER 'root'@'localhost' IDENTIFIED WITH mysql_native_password BY 'password';
FLUSH PRIVILEGES;
EXIT;
```

3. Update `.env` file:
```env
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/Tasks
```

## Configuration

After creating the database, update your `.env` file with the correct connection string:

### For root user:
```env
DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/Tasks
```

### For dedicated user:
```env
DATABASE_URL=mysql+pymysql://taskuser:yourpassword@localhost:3306/Tasks
```

## Running Migrations

Once the database is created and `.env` is configured:

1. Activate virtual environment:
```bash
source .venv/bin/activate
```

2. Create initial migration:
```bash
alembic revision --autogenerate -m "Initial schema"
```

3. Run migration:
```bash
alembic upgrade head
```

4. Verify tables were created:
```bash
mysql -u root -p Tasks -e "SHOW TABLES;"
```

You should see:
- users
- roles
- permissions
- tasks
- user_roles
- role_permissions
- alembic_version

## Troubleshooting

### Error: Access denied for user 'root'@'localhost'

This occurs when MariaDB uses auth_socket plugin for root. Solutions:

1. **Use sudo** to connect:
   ```bash
   sudo mysql
   ```

2. **Or set a password** for root (see Option 3 above)

### Error: Unknown database 'Tasks'

The database hasn't been created yet. Follow the setup steps above.

### Error: Can't connect to MySQL server

MariaDB service is not running. Start it:
```bash
sudo systemctl start mariadb
# or
sudo systemctl start mysql
```

## Seed Data

After migrations are complete, run the seed script to populate default roles, permissions, and admin user:

```bash
python app/seed_data.py
```

This will create:
- **Roles**: Admin, Manager, Member
- **Permissions**: create_tasks, assign_tasks, delete_tasks, view_all_tasks, manage_users
- **Admin user**: admin@example.com / Admin123!
