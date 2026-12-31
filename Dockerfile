FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CODEGRAPH_DB=/app/data/codegraph.sqlite3

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py README.md ./
COPY codegraph ./codegraph
COPY examples ./examples
RUN mkdir -p /app/data && useradd --create-home --uid 10001 codegraph \
    && chown -R codegraph:codegraph /app
USER codegraph
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0"]
