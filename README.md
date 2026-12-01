<div align="center">

# 🚑 Rota Vital — Mensageria com SQS

**Atividade individual 2 · Infraestrutura de Software · ADS · CESAR School · 2026.2**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![boto3](https://img.shields.io/badge/boto3-AWS%20SDK-FF9900?logo=amazonaws&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ElasticMQ-2496ED?logo=docker&logoColor=white)
![SQS](https://img.shields.io/badge/API-Amazon%20SQS-FF4F8B?logo=amazonsqs&logoColor=white)
![DLQ](https://img.shields.io/badge/opcional-DLQ%20%E2%9C%94-success)

*O hospital pede, a fila guarda, os consumidores emitem a guia de transporte.*

### [▶️ Assistir ao vídeo da demonstração](https://youtu.be/f0pOI9-ot9s)

</div>

---

## 📌 Resumo

| | |
|---|---|
| **Caminho** | A — ElasticMQ local em Docker (mesma API do Amazon SQS) |
| **Fila** | `guias` · Standard · `VisibilityTimeout = 15 s` |
| **Opcional** | ✅ DLQ `guias-dlq` com `maxReceiveCount = 3` |
| **Linguagem** | Python 3.12 + boto3 |
| **Troca para a AWS** | uma variável de ambiente (`SQS_ENDPOINT=aws`), sem mudar o código |

## 🗺️ Arquitetura

```mermaid
flowchart LR
    H["🏥 Hospital<br/>produtor.py"] -- "send_message<br/>21 pedidos" --> Q[("📬 Fila guias<br/>VisibilityTimeout 15 s")]
    Q -- receive --> A["⚙️ Consumidor A<br/>PID 21088"]
    Q -- receive --> B["⚙️ Consumidor B<br/>PID 12448"]
    A -- "delete_message<br/>(só após processar)" --> Q
    B -- "delete_message<br/>(só após processar)" --> Q
    Q -. "3 falhas<br/>maxReceiveCount" .-> D[("☠️ DLQ<br/>guias-dlq")]
    A --> G["📄 Guias G-R-001…G-R-020"]
    B --> G
```

### O ciclo de vida da mensagem inválida

```mermaid
sequenceDiagram
    autonumber
    participant P as Produtor
    participant Q as Fila guias
    participant C as Consumidor
    participant D as DLQ
    P->>Q: {"hospital": "H-Recife"} (sem requisicaoId)
    loop a cada 15 s (visibility timeout)
        Q->>C: entrega (ReceiveCount = n)
        Note over Q: mensagem fica invisível por 15 s
        C--xC: ValueError: sem requisicaoId
        Note over C: não chama delete_message
        Q-->>Q: timeout expira, mensagem volta a ficar visível
    end
    Q->>D: ReceiveCount > 3, movida para a DLQ
```

## 📁 Arquivos

| Arquivo | O que faz |
|---|---|
| [`config.py`](config.py) | Cria o cliente boto3. Por padrão aponta para o ElasticMQ (`http://localhost:9324`); com `SQS_ENDPOINT=aws` usa o SQS real, com as chaves do `aws configure`. |
| [`criar_filas.py`](criar_filas.py) | Cria a fila `guias` com `VisibilityTimeout=15`. Com `--dlq`, recria a fila ligada à `guias-dlq` (`maxReceiveCount=3`). |
| [`produtor.py`](produtor.py) | Publica 20 pedidos válidos (`R-001` a `R-020`) e 1 inválido (sem `requisicaoId`). |
| [`consumidor.py`](consumidor.py) | Recebe até 10 mensagens por vez (long polling de 10 s), processa e **só depois** apaga. Se falhar, não apaga, e a mensagem volta depois do visibility timeout. |
| [`ver_dlq.py`](ver_dlq.py) | Mostra o que caiu na DLQ, sem apagar. |
| [`evidencias/`](evidencias/) | Prints e logs das execuções. |

## ▶️ Como rodar

**Pré-requisitos:** Docker Desktop, Python 3.12 e `pip install -r requirements.txt`. A AWS CLI é opcional: `criar_filas.py` faz o mesmo que o `aws sqs create-queue`.

**1. Subir o ElasticMQ** (deixar este terminal aberto):

```bash
docker run --rm -p 9324:9324 softwaremill/elasticmq-native
```

**2. Criar a fila** (em outro terminal):

```bash
python criar_filas.py
```

<details>
<summary>Ou com a AWS CLI</summary>

```bash
export AWS_ACCESS_KEY_ID=x AWS_SECRET_ACCESS_KEY=x AWS_DEFAULT_REGION=us-east-1
aws sqs create-queue --queue-name guias --attributes VisibilityTimeout=15 --endpoint-url http://localhost:9324
```
</details>

**3. Um consumidor:** rode `python consumidor.py` num terminal e `python produtor.py` em outro.

**4. Dois consumidores:** pare tudo (Ctrl+C), reinicie o ElasticMQ e crie a fila de novo. Abra dois terminais com `python consumidor.py` (cada um mostra o seu PID) e rode `python produtor.py`.

**5. DLQ (opcional):**

```bash
python criar_filas.py --dlq   # recria "guias" ligada a "guias-dlq"
python consumidor.py          # em um terminal
python produtor.py            # em outro
python ver_dlq.py             # depois de ~45 s: a inválida está na DLQ
```

<details>
<summary>☁️ Caminho B: SQS de verdade na AWS</summary>

1. Criar uma fila Standard no console do SQS com visibility timeout de 15 s (e um alerta no AWS Budgets antes).
2. Criar um usuário IAM com permissão só para essa fila e configurar as chaves com `aws configure`. Nenhuma chave vai no código.
3. Rodar com:
   ```bash
   export SQS_ENDPOINT=aws AWS_DEFAULT_REGION=<região-da-fila>
   python consumidor.py
   python produtor.py
   ```
4. Ao terminar, apagar a fila.
</details>

## 📸 Evidências

🎬 **Vídeo (gravação de tela, 83 s):** https://youtu.be/f0pOI9-ot9s. Mostra a fila no ar, os dois consumidores dividindo as guias e a mensagem inválida voltando a cada 15 s.

### 1. ElasticMQ no ar
![ElasticMQ rodando](evidencias/01_elasticmq_no_ar.png)

### 2. Fila criada com visibility timeout de 15 s
![Fila criada](evidencias/02_fila_criada.png)

### 3. Um consumidor: 20 guias geradas e a inválida voltando
![Um consumidor](evidencias/03_um_consumidor.png)

A mensagem inválida voltou às **17:22:46 → 17:23:01 → 17:23:16**, exatamente de 15 em 15 s, com o `ApproximateReceiveCount` subindo **1 → 2 → 3**.

### 4. Dois consumidores dividindo o trabalho
![Dois consumidores](evidencias/04_dois_consumidores.png)

| Consumidor | PID | Guias processadas | Total |
|---|---|---|---|
| A | 21088 | R-001, R-003, R-005, …, R-019 (ímpares) | 10 |
| B | 12448 | R-002, R-004, R-006, …, R-020 (pares) | 10 |

A mensagem inválida **alternou entre os dois**: falhou no A (count 1, 17:23:35), no A (count 2, 17:23:50) e no B (count 3, 17:24:05). Nenhuma guia válida saiu duplicada.

### 5. DLQ (opcional)
![DLQ](evidencias/05_dlq.png)

Com a DLQ, a inválida falhou 3 vezes (17:24:21, 17:24:35, 17:24:50) e, em vez de voltar para sempre, foi movida para `guias-dlq`. O `ver_dlq.py` encontrou lá `{"hospital": "H-Recife"}`.

Logs em texto: [`log_um_consumidor.txt`](evidencias/log_um_consumidor.txt) · [`log_dois_consumidores.txt`](evidencias/log_dois_consumidores.txt) · [`log_dlq.txt`](evidencias/log_dlq.txt)

## 💬 Respostas

### 1. Por que o consumidor só apaga a mensagem depois de processar?
Apagar a mensagem é a confirmação (ack) de que o trabalho foi feito. Se o consumidor apagasse antes e caísse no meio do processamento (erro, queda de energia, deploy), a mensagem já teria sumido da fila e a guia nunca seria gerada: o pedido seria perdido sem ninguém perceber. Apagando depois, se o consumidor morrer, a mensagem fica invisível só até o visibility timeout e volta para outro consumidor tentar. Foi exatamente o que aconteceu com a mensagem inválida: como o `processar` falhou, o `delete_message` nunca rodou, e ela voltou.

### 2. Com dois consumidores, como as mensagens se dividiram? A ordem foi mantida?
Elas se dividiram meio a meio: o consumidor A ficou com as ímpares e o B com as pares, 10 para cada. Cada consumidor imprimiu a sua parte em ordem crescente, mas no sistema como um todo não existe ordem global garantida, porque os dois processam em paralelo e um pode terminar a R-005 antes de o outro terminar a R-004. A documentação do SQS diz que a fila Standard faz *best-effort ordering*: normalmente entrega na ordem de envio, mas pode entregar fora de ordem. Quem precisa de ordem estrita usa uma fila FIFO.

### 3. Entrega "pelo menos uma vez": o que isso exige do consumidor?
O consumidor precisa ser **idempotente**: processar a mesma mensagem duas vezes tem que dar o mesmo resultado que processar uma vez. A mesma mensagem pode chegar repetida, por exemplo quando o processamento demora mais que o visibility timeout ou quando o `delete_message` falha depois de a guia já ter sido gerada. Eu usaria o `requisicaoId` como chave de idempotência: antes de emitir, verificar num banco (com chave única, tipo `INSERT ... ON CONFLICT DO NOTHING`) se a guia `G-<requisicaoId>` já existe. Se já existir, o consumidor só apaga a mensagem, sem emitir de novo.

### 4. Visibility timeout e DLQ
Quando um consumidor recebe uma mensagem, ela não sai da fila: fica invisível para os outros por 15 s. Se ele apagar nesse prazo, acabou. Se não apagar, ela volta a ficar visível. Foi o que vi com a mensagem inválida: ela reapareceu de 15 em 15 s com o `ApproximateReceiveCount` subindo 1, 2, 3, e voltaria para sempre, porque o erro não se resolve sozinho (é uma mensagem "venenosa"). A DLQ serve para isso: depois de `maxReceiveCount` tentativas (3, no meu teste), a mensagem é movida para uma fila separada. Ela para de gastar processamento e de atrapalhar as outras, mas não se perde e pode ser analisada e reprocessada depois.

### 5. Síncrono x assíncrono no Rota Vital
**Síncrono:** o hospital chama o serviço de emissão de guia e fica esperando a resposta. Recebe a guia na hora e sabe na hora se deu erro, mas fica acoplado: se o serviço estiver fora do ar ou lento, a requisição do hospital falha ou trava, e um pico de pedidos pode derrubar o serviço.

**Assíncrono com fila:** o hospital só publica o pedido e segue a vida.

| ✅ Ganha | ❌ Perde |
|---|---|
| Desacoplamento: o emissor pode cair e voltar sem perder pedidos, que ficam na fila | Resposta imediata: o hospital precisa de outro jeito de saber que a guia saiu (consulta de status, notificação, evento de volta) |
| Absorção de picos: a fila funciona como buffer | Ordem garantida (na fila Standard) |
| Escala horizontal: é só subir mais consumidores, como vimos com dois | Possíveis duplicatas, o que exige idempotência |
| Retentativa automática e DLQ para os casos problemáticos | Mais peças para operar e monitorar, e consistência eventual |

## 🤖 Uso de IA

Conforme a PO-CESAR-021 (uso permitido com declaração):

- **Ferramenta:** Claude Code (Anthropic).
- **Finalidade:** montar o projeto a partir do enunciado (`config.py` para alternar entre ElasticMQ e SQS, `criar_filas.py` com a DLQ, `ver_dlq.py`), executar os testes, gerar as imagens da pasta `evidencias/` a partir das saídas reais dos terminais e redigir o README, incluindo o texto das respostas.
- **Como validei:** rodei o fluxo localmente com o ElasticMQ e conferi nos logs que as 20 guias foram geradas, que os dois PIDs dividiram as mensagens, que a inválida voltou a cada 15 s com o contador subindo e que, com a DLQ, ela saiu da fila depois de 3 tentativas. Revisei as respostas com base nesses resultados e na documentação do SQS (visibility timeout, filas padrão e DLQ).
