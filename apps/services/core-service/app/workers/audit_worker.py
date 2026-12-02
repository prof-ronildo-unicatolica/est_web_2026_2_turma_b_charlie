import asyncio
import json
import logging
from datetime import datetime

import aio_pika
from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings

logger = logging.getLogger(__name__)

FILA_AUDITORIA = "audit.logs"
BACKOFF_INICIAL = 2   # segundos
BACKOFF_MAXIMO = 60   # segundos

async def process_message(message: aio_pika.IncomingMessage):
    async with message.process():
        try:
            # Carrega os dados da mensagem
            data = json.loads(message.body.decode("utf-8"))
            logger.info("[Worker] Mensagem recebida: %s", data)

            # Conecta ao MongoDB
            mongo_client = AsyncIOMotorClient(settings.MONGODB_URL)
            db = mongo_client[settings.MONGODB_DB]
            collection = db["logs_auditoria"]

            # Adiciona timestamp e salva no MongoDB
            log_document = {
                **data,
                "timestamp": datetime.utcnow().isoformat()
            }
            await collection.insert_one(log_document)
            logger.info("[Worker] Log registrado com sucesso no MongoDB.")

        except Exception as exc:
            logger.exception("[Worker] Erro ao processar mensagem: %s", exc)

async def main():
    backoff = BACKOFF_INICIAL

    while True:
        try:
            logger.info("[Worker] Conectando ao RabbitMQ: %s", settings.RABBITMQ_URL)
            connection = await aio_pika.connect_robust(settings.RABBITMQ_URL, timeout=10)

            async with connection:
                backoff = BACKOFF_INICIAL  # reseta o backoff após conexão bem-sucedida
                channel = await connection.channel()
                await channel.set_qos(prefetch_count=10)
                queue = await channel.declare_queue(FILA_AUDITORIA, durable=True)
                logger.info("[Worker] Aguardando mensagens na fila '%s'...", FILA_AUDITORIA)
                await queue.consume(process_message)
                await asyncio.Future()  # mantém o worker vivo indefinidamente

        except Exception as exc:
            logger.warning(
                "[Worker] Conexão perdida: %s. Reconectando em %ds...",
                exc,
                backoff,
            )
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, BACKOFF_MAXIMO)  # backoff exponencial

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("[Worker] Parado pelo usuário.")
