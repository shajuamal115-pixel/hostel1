# Hostel Management System

A Django, SQLite and Bootstrap-style responsive application for managing hostel accommodation, room allocations and student maintenance complaints.

## Features

- Django authentication for registration, login and logout
- Student, Hostel Manager and Admin roles with server-side access checks
- Hostel, room, allocation and complaint CRUD
- Students can request bookings; hostel managers can manage their own rooms and allocate students
- Search and filtering for hostels, rooms and complaints
- Dashboard and responsive role-aware navigation
- Locally hosted hostel and room photos
- Template inheritance and reusable form templates

## Setup

```powershell
cd "C:\Users\Amal Shaju\Documents\Hostel"
python -m pip install django
$env:DJANGO_SECRET_KEY = python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

The superuser is an administrator. During registration, choose Student to book rooms, or Hostel / Hostel Manager to register a hostel and manage its rooms and allocations. Admin access is not available through public registration.

The local SQLite database is excluded from Git. Create your own administrator account after running migrations. Set a private `DJANGO_SECRET_KEY` environment variable for deployments and configure `DEBUG` and `ALLOWED_HOSTS` for the deployment environment.
