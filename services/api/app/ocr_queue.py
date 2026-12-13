import redis

from app.config import get_settings

QUEUE_NAME = "studymate:ocr:documents"


def enqueue_ocr_task(document_id: int) -> None:
    client = redis.Redis.from_url(get_settings().redis_url, decode_responses=True, socket_connect_timeout=3)
    try:
        client.lpush(QUEUE_NAME, str(document_id))
    finally:
        client.close()
