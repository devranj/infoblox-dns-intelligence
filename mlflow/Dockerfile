FROM python:3.11-slim
RUN pip install --no-cache-dir "mlflow>=2.17,<4.0" "psycopg2-binary>=2.9,<3.0" "boto3>=1.35,<2.0"
EXPOSE 5000
ENTRYPOINT ["mlflow", "server", "--host", "0.0.0.0", "--port", "5000", "--allowed-hosts", "*"]
