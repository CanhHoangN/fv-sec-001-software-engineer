FROM python:3.11-slim

WORKDIR /app

# Install dependencies first — separate layer so it is cached on code-only changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code (input/ and results/ are mounted at runtime, not baked in)
COPY aggregator.py .
COPY src/ src/

ENTRYPOINT ["python", "aggregator.py"]
