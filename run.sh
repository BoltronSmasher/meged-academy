#!/bin/bash

echo "Choose mode:"
echo "1. Development (runserver)"
echo "2. Production (gunicorn + nginx must be running)"

read -p "Enter your choice [1/2]: " choice

if [ "$choice" = "1" ]; then
    echo "Starting Django development server..."
    source venv/bin/activate
    python manage.py runserver
elif [ "$choice" = "2" ]; then
    echo "Starting Gunicorn..."
    source venv/bin/activate
    gunicorn myschool.wsgi:application --bind 127.0.0.1:8000
else
    echo "Invalid choice. Exiting."
fi

