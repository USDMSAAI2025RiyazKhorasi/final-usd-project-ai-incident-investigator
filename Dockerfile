FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system investigator \
    && useradd --system --gid investigator --home-dir /app investigator

COPY --chown=investigator:investigator agent/ agent/
COPY --chown=investigator:investigator backend/ backend/
COPY --chown=investigator:investigator eval/ eval/
COPY --chown=investigator:investigator knowledge/ knowledge/
COPY --chown=investigator:investigator recorder/ recorder/
COPY --chown=investigator:investigator scenarios/ scenarios/
COPY --chown=investigator:investigator tools/ tools/
COPY --chown=investigator:investigator ui/ ui/

RUN mkdir -p /app/results/live /app/snapshots /app/.streamlit \
    && chown -R investigator:investigator /app/results /app/snapshots /app/.streamlit

USER investigator

EXPOSE 8080 8501

CMD ["uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8080"]
