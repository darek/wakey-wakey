FROM python:3.12-slim

WORKDIR /app
COPY main.py .
EXPOSE 8069

CMD ["python", "-u", "main.py"]