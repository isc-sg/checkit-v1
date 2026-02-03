---
description: Repository Information Overview
alwaysApply: true
---

# Checkit Application Information

## Summary
The **Checkit Application** is a Django-based system designed to compare images and determine the movement and focus of cameras. It serves as a central hub for image analysis, leveraging Celery for background task processing and OpenCV for image manipulation.

## Structure
- [./camera_checker/](./camera_checker/): Project core containing settings, URL configuration, and WSGI/ASGI entry points.
- [./main_menu/](./main_menu/): The primary Django application containing the business logic, models, views, and image processing tasks.
- [./templates/](./templates/): Global HTML templates and UI layout definitions.
- [./static/](./static/): Source static assets (CSS, JS, images).
- [./staticfiles/](./staticfiles/): Collected static files for production delivery.
- [./media/](./media/): Storage for uploaded images and generated reports.
- [./logs/](./logs/): Application and Celery execution logs.

## Language & Runtime
**Language**: Python  
**Version**: 3.10  
**Framework**: Django 4.2.4  
**Build System**: setuptools, Cython (for extension modules)  
**Package Manager**: pip

## Dependencies
**Main Dependencies**:
- **Django**: Web framework (v4.2.4).
- **Celery**: Distributed task queue for image processing.
- **OpenCV (opencv-python)**: Computer vision library for image analysis.
- **scikit-image & scikit-learn**: Scientific image processing and machine learning tools.
- **numpy**: Numerical computation.
- **MySQL (mysql-connector-python, mysqlclient)**: Database backend.
- **Redis**: Message broker for Celery.
- **Pillow**: Image processing library.
- **Django REST Framework**: API development toolkit.

**Development Dependencies**:
- **Cython**: Used to compile Python modules into C extensions.
- **django-extensions**: Custom management commands.
- **django-debug-toolbar**: Debugging information (configured in settings).

## Build & Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Compile Cython extensions
python setup.py build_ext --inplace

# Apply database migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic
```

## Testing
**Framework**: Django Test Framework (based on unittest)
**Test Location**: [./main_menu/tests.py](./main_menu/tests.py), [./main_menu/tests_new.py](./main_menu/tests_new.py)
**Naming Convention**: Standard Django `tests.py` or files prefixed with `test_`.

**Run Command**:
```bash
# Using a dedicated test settings file with SQLite to avoid database permission issues
python manage.py test main_menu.tests_new --settings=camera_checker.test_settings
```

## Main Files & Resources
- **Entry Points**: 
    - [./manage.py](./manage.py): Administrative command-line utility.
    - [./camera_checker/wsgi.py](./camera_checker/wsgi.py): WSGI entry point for web servers.
    - [./camera_checker/celery.py](./camera_checker/celery.py): Celery application configuration.
- **Configuration**:
    - [./camera_checker/settings.py](./camera_checker/settings.py): Main project settings.
    - [./requirements.txt](./requirements.txt): List of Python dependencies.
    - [./openapi-schema.yml](./openapi-schema.yml): API documentation schema.
