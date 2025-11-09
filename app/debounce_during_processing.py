"""
Redis-based message coalescing mechanism for the Agroly WhatsApp bot.

Prevents duplicate processing when users send multiple messages while
their previous message is still being handled.

Key Features:
1. Buffers pending messages per user in Redis lists
2. Uses Redis locks to detect active processing
3. Waits for LLM task completion before picking new buffered messages
4. Combines multiple messages into one LLM call
5. Non-blocking and production-safe
6. Automatic cleanup of stale buffers
"""

import asyncio
import json
import os
import time
from typing import Any

import redis.asyncio as redis
from celery.result import AsyncResult

from app.config import get_settings
from app.logger import get_logger
from app.tasks.message_processor import process_chatwoot_message

logger = get_logger()


class MessageCoalescingService:
    """Redis-based service for message coalescing during active processing."""

    def __init__(self):
        settings = get_settings()
        self.redis_client = redis.from_url(settings.redis.url, decode_responses=True)

        # Configuration
        self.buffer_delay = 2  # 5 seconds buffer to collect multiple messages
        self.pending_buffer_ttl = 300  # 5 minutes
        self.processing_lock_ttl = 600  # 10 minutes safety lock
        self.llm_task_timeout = 300  # 5 minutes max wait for LLM completion
        self.log_llm_response = os.getenv("COALESCING_LOG_LLM_RESPONSE", "true").lower() == "true"

    async def close(self):
        if self.redis_client:
            await self.redis_client.close()

    def _get_pending_key(self, phone_number: str) -> str:
        return f"user:{phone_number}:pending"

    def _get_processing_key(self, phone_number: str) -> str:
        return f"user:{phone_number}:processing"

    async def queue_or_coalesce(self, phone_number: str, payload: dict[str, Any]) -> dict[str, str]:
        """Main entry point to queue a message or coalesce it if processing is active."""
        try:
            payload["queued_at"] = time.time()
            pending_key = self._get_pending_key(phone_number)
            processing_key = self._get_processing_key(phone_number)

            await self.redis_client.lpush(pending_key, json.dumps(payload))
            await self.redis_client.expire(pending_key, self.pending_buffer_ttl)

            # Try to acquire the processing lock
            lock_acquired = await self.redis_client.set(
                processing_key, "1", ex=self.processing_lock_ttl, nx=True
            )

            if lock_acquired:
                logger.info(f"Starting coalesced processing for {phone_number}")
                asyncio.create_task(self._process_coalesced(phone_number))
                return {"status": "processing_started", "phone_number": phone_number}
            else:
                return {"status": "buffered", "phone_number": phone_number}

        except Exception as e:
            logger.error(f"queue_or_coalesce failed for {phone_number}: {e}", exc_info=True)
            task = process_chatwoot_message.delay(payload)
            return {
                "status": "fallback_queued",
                "task_id": str(task.id),
                "phone_number": phone_number,
            }

    async def _process_coalesced(self, phone_number: str) -> None:
        """
        Process all pending messages for a user in a coalesced manner.
        Waits 5 seconds to collect multiple messages before processing.
        Waits until each LLM task returns before fetching new buffered messages.
        Logs the LLM response for observability (if enabled).
        """
        pending_key = self._get_pending_key(phone_number)
        processing_key = self._get_processing_key(phone_number)

        try:
            while True:
                logger.info(
                    f"Buffering messages for {phone_number} for {self.buffer_delay} seconds..."
                )
                await asyncio.sleep(self.buffer_delay)

                messages = await self._read_and_clear_pending(pending_key)
                if not messages:
                    break

                combined_payload = self._combine_messages(messages, phone_number)

                try:
                    # Send to Celery for LLM processing
                    task = process_chatwoot_message.delay(combined_payload)
                    logger.info(
                        f"Queued {len(messages)} message(s) for {phone_number} (task {task.id})"
                    )

                    # Wait until Celery task completes before re-picking buffered messages
                    result = AsyncResult(task.id)
                    start_time = time.time()

                    while not result.ready():
                        if time.time() - start_time > self.llm_task_timeout:
                            logger.warning(
                                f"Timeout waiting for LLM task {task.id} for {phone_number}"
                            )
                            break
                        await asyncio.sleep(0.5)

                    # Log result
                    if result.failed():
                        logger.warning(f"LLM task {task.id} for {phone_number} failed.")
                    elif result.successful():
                        try:
                            llm_response = result.get(timeout=5)
                            if self.log_llm_response:
                                logger.info(
                                    f"LLM response for {phone_number} (task {task.id}): "
                                    f"{str(llm_response)[:500]}"  # truncate for log safety
                                )
                        except Exception as fetch_err:
                            logger.warning(
                                f"Could not fetch LLM response for {phone_number}: {fetch_err}"
                            )
                    else:
                        logger.debug(f"LLM task {task.id} finished for {phone_number} (no state).")

                except Exception as e:
                    logger.error(
                        f"Celery dispatch or response retrieval failed for {phone_number}: {e}",
                        exc_info=True,
                    )

                # Only re-pickup after LLM finishes
                new_messages = await self.redis_client.lrange(pending_key, 0, -1)
                if not new_messages:
                    break

            await self.redis_client.delete(processing_key)

        except Exception as e:
            logger.error(f"_process_coalesced failed for {phone_number}: {e}", exc_info=True)
        finally:
            try:
                await self.redis_client.delete(processing_key)
            except Exception as e:
                logger.error(f"Lock release failed for {phone_number}: {e}")

    async def _read_and_clear_pending(self, pending_key: str) -> list[dict[str, Any]]:
        """Atomically read and clear all pending messages for a user."""
        try:
            pipe = self.redis_client.pipeline()
            pipe.lrange(pending_key, 0, -1)
            pipe.delete(pending_key)
            results = await pipe.execute()
            raw_messages = results[0] if results else []
            if not raw_messages:
                return []

            messages = []
            for raw_msg in reversed(raw_messages):
                try:
                    messages.append(json.loads(raw_msg))
                except json.JSONDecodeError:
                    continue
            return messages
        except Exception as e:
            logger.error(f"Error reading pending messages from {pending_key}: {e}")
            return []

    def _combine_messages(
        self, messages: list[dict[str, Any]], phone_number: str
    ) -> dict[str, Any]:
        """Combine multiple user messages into one payload for processing."""
        if not messages:
            raise ValueError("Cannot combine empty message list")

        latest_message = messages[-1]
        combined_payload = latest_message.copy()

        combined_content = "\n".join(
            msg.get("message_content", "").strip() for msg in messages if msg.get("message_content")
        )

        if len(messages) > 1:
            combined_content += (
                f"\n\n[Note: Combined {len(messages)} consecutive messages from this user]"
            )

        combined_payload["message_content"] = combined_content
        combined_payload["coalesced_count"] = len(messages)
        return combined_payload


# Global singleton instance
_coalescing_service: MessageCoalescingService | None = None


async def get_coalescing_service() -> MessageCoalescingService:
    global _coalescing_service
    if _coalescing_service is None:
        _coalescing_service = MessageCoalescingService()
    return _coalescing_service


async def queue_or_coalesce(phone_number: str, payload: dict[str, Any]) -> dict[str, str]:
    service = await get_coalescing_service()
    return await service.queue_or_coalesce(phone_number, payload)


async def cleanup_coalescing_service():
    global _coalescing_service
    if _coalescing_service:
        await _coalescing_service.close()
        _coalescing_service = None
        logger.info("Coalescing service closed")
