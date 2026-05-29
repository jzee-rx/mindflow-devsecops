# Stage 1: build dependencies
FROM python:3.13-slim AS builder

WORKDIR /build
COPY app/requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Stage 2: runtime image (smaller, no build tools)
FROM python:3.13-slim AS runtime

# Run as non-root user — security best practice
RUN useradd --create-home --uid 1001 mindflow
USER mindflow
WORKDIR /home/mindflow/app

# Copy installed packages from builder
COPY --from=builder /root/.local /home/mindflow/.local

# Copy application code
COPY --chown=mindflow:mindflow app/ .

ENV PATH=/home/mindflow/.local/bin:$PATH
ENV PYTHONPATH=/home/mindflow

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD python -c "import httpx; httpx.get('http://localhost:8000/health')" || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
