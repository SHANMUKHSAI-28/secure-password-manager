FROM python:3.9

WORKDIR /app

# Install system dependencies for mysqlclient
RUN apt-get update && apt-get install -y default-libmysqlclient-dev build-essential netcat-openbsd

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install cryptography mysqlclient gunicorn

COPY . .

# Wait for MySQL and run migrations then server
CMD ["sh", "-c", "while ! nc -z mysql 3306; do sleep 1; done; python manage.py migrate && python manage.py init_admin && python manage.py runserver 0.0.0.0:8000"]
