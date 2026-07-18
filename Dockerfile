FROM python:3.13-slim

# 1. Install uv inside the container for lightning-fast dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/

# 2. Set the working directory inside the container
WORKDIR /app

# 3. Copy your project configuration and install dependencies
COPY pyproject.toml .python-version ./
RUN uv sync

# 4. Copy your ETL script into the container
COPY app.py .

# 5. Execute the continuous loop script when the container boots
ENTRYPOINT ["uv", "run", "python", "app.py"]