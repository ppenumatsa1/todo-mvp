FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt ./
ARG PIP_INDEX_URL
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py config.py identity.py tools.py ./
RUN useradd --system --uid 10001 --no-create-home app
USER 10001
EXPOSE 3000
CMD ["python", "app.py"]
