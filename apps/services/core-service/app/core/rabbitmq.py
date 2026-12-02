import json
import logging

import aio_pika

from app.core.config import settings

logger = logging.getLogger(__name__)

async def publish_event(queue_name: str, event_data: dict) -> bool:
    """
    Publica um evento JSON em uma fila do RabbitMQ.
    Retorna True em caso de sucesso ou False se o broker estiver indisponível,
    permitindo que o chamador decida como reagir (RNFO06 — degradação graciosa).
    """
    try:
        connection = await aio_pika.connect_robust(
            settings.RABBITMQ_URL,
            timeout=5,                # Desiste após 5 segundos se não conectar
        )
        async with connection:
            channel = await connection.channel()
            queue = await channel.declare_queue(queue_name, durable=True)
            message_body = json.dumps(event_data, default=str).encode("utf-8")
            await channel.default_exchange.publish(
                aio_pika.Message(
                    body=message_body,
                    delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                ),
                routing_key=queue.name,
            )
            logger.info("[RabbitMQ] Evento '%s' publicado na fila '%s'.", event_data.get("tipo"), queue_name)
            return True

    except Exception as exc:
        logger.warning(
            "[RabbitMQ] Falha ao publicar na fila '%s': %s. O sistema continua operando em modo degradado.",
            queue_name,
            exc,
        )
        return False
