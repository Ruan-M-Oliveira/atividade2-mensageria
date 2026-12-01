"""Mostra (sem apagar) o que caiu na DLQ `guias-dlq`."""
from config import FILA, cliente_sqs

sqs = cliente_sqs()
url = sqs.get_queue_url(QueueName=FILA + "-dlq")["QueueUrl"]
resp = sqs.receive_message(QueueUrl=url, MaxNumberOfMessages=10, WaitTimeSeconds=2,
                           VisibilityTimeout=0)
msgs = resp.get("Messages", [])
print(len(msgs), "mensagem(ns) na DLQ")
for m in msgs:
    print(m["Body"])
