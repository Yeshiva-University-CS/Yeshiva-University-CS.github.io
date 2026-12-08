FROM python:3.10-slim

ENV DOCKER_HOST=unix:///var/run/docker.sock
ENV DOCKER_TLS_VERIFY=
ENV DOCKER_CERT_PATH= 
ENV PYTHONUNBUFFERED=1

WORKDIR /code

COPY requirements.txt /code/
RUN pip install --no-cache-dir -r requirements.txt

COPY . /code/

EXPOSE 8000

CMD ["python", "-m", "app.main"]