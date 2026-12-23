FROM python:3.12-slim
WORKDIR /app
COPY requirements-pinned.txt .
ARG PIP_INDEX_URL
RUN pip install --no-cache-dir -r requirements-pinned.txt
COPY app ./app
ENV PGSSLROOTCERT=/etc/ssl/certs/ca-certificates.crt
USER 10001
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
