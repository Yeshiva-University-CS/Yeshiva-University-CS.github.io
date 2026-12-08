FROM python:3.9-slim

WORKDIR /app

# Set Python to run in unbuffered mode
ENV PYTHONUNBUFFERED=1

COPY requirements.txt /app/
RUN pip install -r requirements.txt

COPY *.py /app/

CMD ["python", "main.py"]