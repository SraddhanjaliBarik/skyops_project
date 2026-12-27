FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml .
COPY src ./src
COPY configs ./configs
COPY app ./app
RUN pip install --no-cache-dir -e .
RUN useradd -m appuser && chown -R appuser /app
USER appuser
EXPOSE 8501
CMD ["streamlit", "run", "app/streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
