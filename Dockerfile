FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

COPY requirements-prod.txt requirements-embeddings.txt ./
RUN pip install --no-cache-dir -r requirements-prod.txt

# Mettre WITH_EMBEDDINGS=1 si le moteur gagnant est "embeddings" ou "hybride_embeddings"
ARG WITH_EMBEDDINGS=0
RUN if [ "$WITH_EMBEDDINGS" = "1" ]; then \
      pip install --no-cache-dir -r requirements-embeddings.txt && \
      python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')"; \
    fi

COPY src ./src
COPY app ./app
COPY data/processed ./data/processed
COPY data/echantillon ./data/echantillon
COPY resultats ./resultats
COPY config_production.json ./

RUN useradd --create-home appuser && mkdir -p /app/journal && chown -R appuser /app
USER appuser

EXPOSE 8000 8501
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request,os; urllib.request.urlopen('http://localhost:'+os.environ.get('PORT','8000')+'/sante')" || exit 1

# Par défaut : l'API. L'interface se lance avec : streamlit run app/interface.py (voir docker-compose.yml)
CMD ["sh", "-c", "uvicorn app.api:app --host 0.0.0.0 --port ${PORT}"]
