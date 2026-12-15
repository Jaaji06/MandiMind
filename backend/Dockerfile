FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && apt-get clean
COPY backend/requirements.txt /app/backend/requirements.txt
RUN python -m pip install --no-cache-dir -r backend/requirements.txt
COPY agents agents
COPY market_intelligence market_intelligence
COPY profit_optimisation profit_optimisation
COPY backend/*.py backend/
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["sh","-c","exec python -m uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8010} --workers 1"]
