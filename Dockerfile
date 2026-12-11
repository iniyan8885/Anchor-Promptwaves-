FROM node:22-alpine AS ui-build
WORKDIR /ui
COPY frontend-react/package*.json ./
RUN npm ci
COPY frontend-react/ .
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=ui-build /ui/dist ./frontend-react/dist
ENV STATE_DIR=/var/lib/anchor
EXPOSE 8000
# Self-signed rehearsal service: fixtures are signed with a key generated on first start in STATE_DIR (not an organiser key).
CMD ["python","synthetic_mvp.py","--host","0.0.0.0"]
