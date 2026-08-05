FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

# Docker CLI so the sandbox executor can launch sibling containers
# (requires the host docker socket to be mounted -- see docker-compose.yml)
RUN curl -fsSL https://download.docker.com/linux/static/stable/x86_64/docker-25.0.3.tgz \
    -o docker.tgz \
    && tar xzf docker.tgz --strip-components=1 -C /usr/local/bin docker/docker \
    && rm docker.tgz

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
