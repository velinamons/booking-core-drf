# 📅 Booking Core DRF - Швидкий старт

REST API для управління календарними сесіями (одноразові + повторювані події)

## 🚀 Швидкий запуск

```bash
# 1. Встановлення
poetry install

# 2. Запуск БД
make local-up

# 3. Міграції
poetry run python manage.py migrate

# 4. Створення адміна
poetry run python manage.py createsuperuser

# 5. Запуск
poetry run python manage.py runserver 0.0.0.0:8080
```

## 🌐 Доступ

- **API Docs:** http://127.0.0.1:8080/api/docs/
- **Admin:** http://127.0.0.1:8080/admin/
- **API:** http://127.0.0.1:8080/api/v1/

## 📡 Основні ендпоінти

```
# Одноразові сесії
GET/POST    /api/v1/one-time-sessions/
GET/PUT/PATCH/DELETE  /api/v1/one-time-sessions/{id}/

# Повторювані сесії
GET/POST    /api/v1/recurring-sessions/
POST        /api/v1/recurring-sessions/{id}/cancel-occurrence/
POST        /api/v1/recurring-sessions/{id}/modify-occurrence/

# Календар
GET         /api/v1/calendar/sessions/?start_date=...&end_date=...
```

## 🧪 Тести

```bash
# Всі тести (27)
poetry run pytest apps/booking/tests.py -v

# З покриттям
poetry run pytest --cov=apps.booking --cov-report=html
```

## ✨ Можливості

- ✅ Одноразові події (CRUD)
- ✅ Щотижневі повторювані події
- ✅ Скасування/зміна окремих екземплярів
- ✅ Календарний перегляд з фільтрацією
- ✅ Валідація на рівні БД
- ✅ 100% покриття тестами

## 🛠️ Стек

Django 5.0 | DRF 3.14 | PostgreSQL 18 | pytest 7.4 | Docker

Детальна документація: [README.md](README.md)