FROM python:3.13-slim
RUN apt update && apt install -y --no-install-recommends \
    build-essential \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

#
# ENV PYTHONUNBUFFERED=1
#
WORKDIR /app

COPY requirements.txt .
RUN python3.13 -m pip install -r requirements.txt

# Копирование исходного кода
COPY main.py .
COPY app/ ./app/


CMD ["python3.13",  "main.py"]
