"""Cria a fila `guias` (VisibilityTimeout=15).

    python criar_filas.py          # fila simples
    python criar_filas.py --dlq    # recria `guias` com DLQ `guias-dlq` (maxReceiveCount=3)

Equivalente na AWS CLI (fila simples):
    aws sqs create-queue --queue-name guias --attributes VisibilityTimeout=15 \
        --endpoint-url http://localhost:9324
"""
import json
import sys

from config import FILA, cliente_sqs

sqs = cliente_sqs()
com_dlq = "--dlq" in sys.argv

atributos = {"VisibilityTimeout": "15"}

if com_dlq:
    # apaga a fila principal para recriá-la com a política de redrive
    try:
        sqs.delete_queue(QueueUrl=sqs.get_queue_url(QueueName=FILA)["QueueUrl"])
    except sqs.exceptions.QueueDoesNotExist:
        pass
    dlq_url = sqs.create_queue(QueueName=FILA + "-dlq")["QueueUrl"]
    dlq_arn = sqs.get_queue_attributes(
        QueueUrl=dlq_url, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]
    atributos["RedrivePolicy"] = json.dumps(
        {"deadLetterTargetArn": dlq_arn, "maxReceiveCount": "3"})
    print("DLQ:", dlq_url)

url = sqs.create_queue(QueueName=FILA, Attributes=atributos)["QueueUrl"]
print("Fila:", url)
print(json.dumps(sqs.get_queue_attributes(QueueUrl=url, AttributeNames=["All"])["Attributes"], indent=2))
