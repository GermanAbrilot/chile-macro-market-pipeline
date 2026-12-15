#IMAGEN OFICIAL
FROM apache/airflow:2.9.3-python3.11 
#INSTALACION GIT ADMIN
USER root
RUN apt-get update && \
    apt-get install -y --no-install-recommends git && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*
#INSTALACION LIBS EN CONTENEDOR
USER airflow
COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir -r /requirements.txt