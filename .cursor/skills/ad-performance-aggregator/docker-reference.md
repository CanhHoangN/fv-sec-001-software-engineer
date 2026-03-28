# Docker Reference

## Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENTRYPOINT ["python", "aggregator.py"]
```

## Build and Run

```bash
# Build image
docker build -t ad-aggregator .

# Run with volume mount for input/output
docker run --rm \
  -v $(pwd)/input:/app/input \
  -v $(pwd)/results:/app/results \
  ad-aggregator \
  --input input/ad_data.csv \
  --output results/
```

## requirements.txt

```
duckdb>=1.1.0
pytest>=8.0.0
```
