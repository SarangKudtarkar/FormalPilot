FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    yosys \
    z3 \
    boolector \
    git \
    make \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install SymbiYosys from its upstream source repository.
RUN git clone --depth 1 https://github.com/YosysHQ/sby.git /tmp/sby \
    && make -C /tmp/sby install \
    && rm -rf /tmp/sby

WORKDIR /app

ENV FORMALPILOT_WEB_DIR=/app/web

COPY pyproject.toml README.md ./
COPY src ./src
COPY web ./web

RUN pip install --upgrade pip \
    && pip install ".[api]"

EXPOSE 10000

CMD ["sh", "-c", "uvicorn formalpilot.api:app --host 0.0.0.0 --port ${PORT:-10000}"]
