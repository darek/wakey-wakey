FROM python:3.12-slim

WORKDIR /app

# Create a non-root user
RUN useradd -m appuser && chown -R appuser:appuser /app

# Set environment variables
ENV PYTHONUNBUFFERED=1

COPY main.py .
    
USER appuser

EXPOSE 8069

CMD ["python", "main.py"]
