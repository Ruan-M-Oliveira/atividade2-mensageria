# Atividade individual 2 — Mensageria (Rota Vital)

Fila compatível com o Amazon SQS, um produtor e consumidores que geram a guia de transporte de cada requisição do Rota Vital.

**Caminho escolhido:** Caminho A — ElasticMQ local em Docker (mesma API do SQS). Opcional da DLQ também implementado.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `config.py` | Cria o cliente boto3. Por padrão aponta para o ElasticMQ (`http://localhost:9324`); com `SQS_ENDPOINT=aws` usa o SQS de verdade, com as chaves do `aws configure`. |
| `criar_filas.py` | Cria a fila `guias` com `VisibilityTimeout=15`. Com `--dlq`, recria a fila com a DLQ `guias-dlq` (`maxReceiveCount=3`). |
| `produtor.py` | Publica 20 pedidos válidos (`R-001` a `R-020`) e 1 inválido (sem `requisicaoId`). |
| `consumidor.py` | Recebe até 10 mensagens por vez (long polling de 10 s), processa e **só depois** apaga. Se falhar, não apaga, e a mensagem volta depois do visibility timeout. |
| `ver_dlq.py` | Mostra o que caiu na DLQ, sem apagar. |
| `evidencias/` | Prints e logs das execuções. |

## Como rodar

Pré-requisitos: Docker Desktop, Python 3.12 e `pip install -r requirements.txt`. A AWS CLI é opcional: `criar_filas.py` faz o mesmo que o `aws sqs create-queue`.

**1. Subir o ElasticMQ** (deixar este terminal aberto):

```bash
docker run --rm -p 9324:9324 softwaremill/elasticmq-native
```

**2. Criar a fila** (em outro terminal):

```bash
python criar_filas.py
```

Ou, com a AWS CLI:

```bash
export AWS_ACCESS_KEY_ID=x AWS_SECRET_ACCESS_KEY=x AWS_DEFAULT_REGION=us-east-1
aws sqs create-queue --queue-name guias --attributes VisibilityTimeout=15 --endpoint-url http://localhost:9324
```

**3. Um consumidor:** num terminal `python consumidor.py`; em outro `python produtor.py`.
As 20 guias são geradas e a mensagem inválida reaparece a cada 15 s com `ApproximateReceiveCount` subindo.

**4. Dois consumidores:** pare tudo (Ctrl+C), reinicie o ElasticMQ e crie a fila de novo (assim a mensagem inválida do teste anterior some). Abra dois terminais com `python consumidor.py` (cada um mostra o PID) e rode `python produtor.py`.

**5. DLQ (opcional):**

```bash
python criar_filas.py --dlq   # recria "guias" ligada a "guias-dlq"
python consumidor.py          # em um terminal
python produtor.py            # em outro
python ver_dlq.py             # depois de ~45 s: a mensagem inválida está na DLQ
```

**Caminho B (SQS de verdade):** criar a fila Standard com visibility timeout 15 s, configurar as chaves com `aws configure` e rodar com `SQS_ENDPOINT=aws` e `AWS_DEFAULT_REGION=<região da fila>`. Nenhuma chave fica no código.

## Resultados observados

**Dois consumidores** (`evidencias/log_dois_consumidores.txt`): o PID 37688 processou R-002, R-004, …, R-020 e o PID 37732 processou R-001, R-003, …, R-019. Cada um ficou com 10 guias. Nenhuma guia saiu duplicada.

**Mensagem inválida:**

```
17:16:41 37732 falhou; volta para a fila: mensagem sem requisicaoId {'ApproximateReceiveCount': '1'}
17:16:56 37688 falhou; volta para a fila: mensagem sem requisicaoId {'ApproximateReceiveCount': '2'}
17:17:11 37732 falhou; volta para a fila: mensagem sem requisicaoId {'ApproximateReceiveCount': '3'}
```

Ela voltou exatamente a cada 15 s, ora para um consumidor, ora para o outro.

**Com DLQ** (`evidencias/log_dlq.txt`): falhou 3 vezes (17:17:35, 17:17:50, 17:18:05) e, na quarta tentativa de recebimento, foi movida para `guias-dlq`. `ver_dlq.py` mostrou `{"hospital": "H-Recife"}`.

## Respostas

> ⚠️ RASCUNHO: reescrever com as próprias palavras antes de entregar (a rubrica avalia isso).

**1. Por que só apagar depois de processar?**
Apagar é a confirmação (ack) de que o trabalho foi feito. Se o consumidor apagasse antes e caísse no meio do processamento (erro, queda de energia, deploy), a mensagem já teria sumido da fila e a guia nunca seria gerada: o pedido seria perdido sem ninguém perceber. Apagando depois, se o consumidor morrer, a mensagem fica invisível só até o visibility timeout e volta para outro consumidor tentar.

**2. Como as mensagens se dividiram com dois consumidores? A ordem foi mantida?**
Dividiram-se meio a meio: um ficou com as pares e o outro com as ímpares. Cada consumidor imprimiu a sua parte em ordem crescente, mas, olhando o sistema como um todo, não existe ordem global garantida, porque os dois processam em paralelo e um pode terminar R-005 antes do outro terminar R-004. A documentação do SQS diz que a fila Standard faz *best-effort ordering*: normalmente entrega na ordem em que as mensagens foram enviadas, mas pode entregar fora de ordem. Quem precisa de ordem estrita usa fila FIFO.

**3. Entrega pelo menos uma vez: o que isso exige do consumidor?**
O consumidor precisa ser idempotente: processar a mesma mensagem duas vezes tem que dar o mesmo resultado que processar uma vez. Uma mensagem pode chegar repetida, por exemplo quando o processamento demora mais que o visibility timeout ou quando o `delete_message` falha depois que a guia já foi gerada. Para isso, eu usaria o `requisicaoId` como chave de idempotência: antes de emitir, verificar num banco (ou em uma tabela com chave única/`INSERT ... ON CONFLICT DO NOTHING`) se a guia `G-<requisicaoId>` já existe. Se existir, só apaga a mensagem sem emitir de novo.

**4. Visibility timeout e DLQ**
Quando um consumidor recebe uma mensagem, ela não sai da fila: fica invisível para os outros por 15 s. Se ele apaga nesse prazo, acabou. Se não apaga, ela volta a ficar visível. Foi o que aconteceu com a mensagem inválida: ela reapareceu de 15 em 15 s (17:16:41, 17:16:56, 17:17:11) com o `ApproximateReceiveCount` subindo 1, 2, 3, e para sempre, porque o erro não se resolve sozinho (mensagem "venenosa"). A DLQ serve para isso: depois de `maxReceiveCount` tentativas (3, no meu teste), a mensagem é movida para uma fila separada. Ela para de gastar processamento e de atrapalhar as outras, mas não é perdida e pode ser analisada e reprocessada depois.

**5. Síncrono x assíncrono no Rota Vital**
Síncrono: o hospital chama o serviço de emissão de guia e fica esperando a resposta. Ele recebe a guia na hora e sabe imediatamente se deu erro, mas fica acoplado: se o serviço estiver fora do ar ou lento, a requisição do hospital falha ou trava, e um pico de pedidos derruba o serviço.
Assíncrono com fila: o hospital só publica o pedido e segue a vida. **Ganha-se:** desacoplamento (o emissor pode cair e voltar sem perder pedidos, que ficam na fila), absorção de picos (a fila serve de buffer), escala horizontal (é só subir mais consumidores, como vimos com dois) e retentativa automática. **Perde-se:** a resposta imediata (o hospital precisa de outro jeito de saber que a guia saiu, como consulta de status, notificação ou um evento de volta), a ordem garantida, e ganha-se complexidade: possíveis duplicatas (exige idempotência), DLQ para monitorar e consistência eventual.

## Uso de IA

- **Ferramenta:** Claude Code (Anthropic).
- **Finalidade:** montar a estrutura do projeto a partir do enunciado (`config.py` para alternar ElasticMQ/SQS, `criar_filas.py` com a DLQ, `ver_dlq.py`), testar o fluxo e redigir um rascunho do README e das respostas.
- **Como validei:** rodei tudo localmente com o ElasticMQ, conferi nos logs que as 20 guias foram geradas, que os dois PIDs dividiram as mensagens, que a inválida voltou a cada 15 s com o contador subindo e que, com a DLQ, ela saiu da fila após 3 tentativas. Conferi as respostas na documentação do SQS (visibility timeout, filas padrão e DLQ) e reescrevi com as minhas palavras.
