FROM python:3.11-slim
WORKDIR /workspace
COPY backend/requirements.txt /tmp/requirements.txt
RUN python -m pip install --no-cache-dir -r /tmp/requirements.txt jsonschema
COPY backend/app/ backend/app/
COPY detection-correlation/detection_engine/ detection-correlation/detection_engine/
COPY detection-correlation/tests/ detection-correlation/tests/
COPY docs/specs/schemas/ docs/specs/schemas/
COPY demo/seed_demo.py demo/seed_demo.py
RUN useradd --no-create-home --uid 10001 demo
USER 10001
CMD ["sh", "-c", "python demo/seed_demo.py && exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"]
