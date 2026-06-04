#!/bin/bash
set -e

# ─────────────────────────────────────────────
# Wait for PostgreSQL to be ready
# ─────────────────────────────────────────────
echo "⏳ Waiting for PostgreSQL at ${DB_HOST:-db}:${DB_PORT:-5432}..."

MAX_RETRIES=30
RETRY_COUNT=0
until pg_isready -h "${DB_HOST:-db}" -p "${DB_PORT:-5432}" -U "${DB_USER:-postgres}" -q; do
    RETRY_COUNT=$((RETRY_COUNT + 1))
    if [ $RETRY_COUNT -ge $MAX_RETRIES ]; then
        echo "❌ PostgreSQL did not become ready after $MAX_RETRIES attempts. Exiting."
        exit 1
    fi
    echo "   Attempt $RETRY_COUNT/$MAX_RETRIES — PostgreSQL not ready yet..."
    sleep 2
done

echo "✅ PostgreSQL is ready!"

# ─────────────────────────────────────────────
# Run database migrations
# ─────────────────────────────────────────────
echo "🔄 Running database migrations..."
python manage.py migrate --noinput
echo "✅ Migrations complete!"

# ─────────────────────────────────────────────
# Collect static files (production only)
# ─────────────────────────────────────────────
if [ "${DJANGO_ENV}" = "production" ]; then
    echo "📦 Collecting static files..."
    python manage.py collectstatic --noinput
    echo "✅ Static files collected!"
fi

# ─────────────────────────────────────────────
# Create superuser if not already exists
# ─────────────────────────────────────────────
echo "👤 Ensuring superuser exists..."
python manage.py shell -c "
from django.contrib.auth import get_user_model
import os

User = get_user_model()
username = os.environ.get('DJANGO_SUPERUSER_USERNAME', 'admin')
email = os.environ.get('DJANGO_SUPERUSER_EMAIL', 'admin@example.com')
password = os.environ.get('DJANGO_SUPERUSER_PASSWORD', 'admin123')

if not User.objects.filter(username=username).exists():
    User.objects.create_superuser(username=username, email=email, password=password)
    print(f'   ✅ Superuser \"{username}\" created.')
else:
    print(f'   ℹ️  Superuser \"{username}\" already exists.')
"

# ─────────────────────────────────────────────
# Start the server
# ─────────────────────────────────────────────
if [ "${DJANGO_ENV}" = "production" ]; then
    echo "🚀 Starting Gunicorn (production)..."
    exec gunicorn config.wsgi:application \
        --bind 0.0.0.0:8000 \
        --workers 4 \
        --threads 2 \
        --timeout 120 \
        --access-logfile - \
        --error-logfile -
else
    echo "🚀 Starting Django development server..."
    exec python manage.py runserver 0.0.0.0:8000
fi
