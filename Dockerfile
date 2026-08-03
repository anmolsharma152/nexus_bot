# CommerceCortex - Stateful AI Operations Agent & Control Room
FROM python:3.12-slim

LABEL maintainer="Anmol Sharma"
LABEL description="CommerceCortex Stateful Agent & Control Room"

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["sh", "-c", "python db/init_db.py && uvicorn server:app --host 0.0.0.0 --port 8000"]
