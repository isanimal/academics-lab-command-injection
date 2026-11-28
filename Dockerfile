# Academics Lab — lingkungan latihan command injection (SENGAJA RENTAN)
FROM python:3.11-slim

# ping, zip, dan util dasar agar fitur lab berjalan realistis
RUN apt-get update && apt-get install -y --no-install-recommends \
        iputils-ping \
        zip \
        unzip \
        curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py init_db.py ./
COPY templates ./templates
COPY static ./static

# buat database SQLite + data dummy saat build image
RUN python init_db.py

EXPOSE 5000

CMD ["python", "app.py"]
