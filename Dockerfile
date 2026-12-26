FROM python:3.14-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MALLOC_ARENA_MAX=2
WORKDIR /site
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# One process: jobs and limits live in its memory. No access log, because a book's link is its key.
CMD exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log
