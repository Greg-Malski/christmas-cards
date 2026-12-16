FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml alembic.ini ./
COPY alembic ./alembic
COPY christmas_cards ./christmas_cards
RUN pip install --no-cache-dir .
ENV PYTHONPATH=/app
ENV CARDS_HOST=0.0.0.0
ENV CARDS_DATABASE_URL=sqlite:////data/cards.db
USER 1000:1000
EXPOSE 8765
CMD ["cards", "serve", "--port", "8765"]
