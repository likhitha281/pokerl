FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY pokerl ./pokerl
RUN pip install --no-cache-dir -e .
CMD ["python", "-m", "pokerl.evaluation.tournament", "--pairs", "50"]
