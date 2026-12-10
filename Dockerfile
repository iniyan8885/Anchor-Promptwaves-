FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV STATE_DIR=/var/lib/anchor
EXPOSE 8000
# Self-signed rehearsal service: fixtures are signed with a key generated on first start in STATE_DIR (not an organiser key).
CMD ["python","synthetic_mvp.py","--host","0.0.0.0"]
