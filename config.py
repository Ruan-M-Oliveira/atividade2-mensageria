"""Cliente SQS compartilhado pelo produtor, consumidor e script de filas.

Caminho A (padrão): ElasticMQ local em http://localhost:9324 com credenciais falsas.
Caminho B: defina SQS_ENDPOINT=aws e AWS_DEFAULT_REGION=<região>; as chaves vêm do
`aws configure` (nunca do código).
"""
import os

import boto3

FILA = os.environ.get("FILA", "guias")
ENDPOINT = os.environ.get("SQS_ENDPOINT", "http://localhost:9324")


def cliente_sqs():
    if ENDPOINT == "aws":
        return boto3.client("sqs", region_name=os.environ.get("AWS_DEFAULT_REGION", "us-east-1"))
    return boto3.client(
        "sqs", endpoint_url=ENDPOINT, region_name="us-east-1",
        aws_access_key_id="x", aws_secret_access_key="x")
