"""
Example usage and testing script for the message coalescing mechanism.

This version runs against the real Redis-based coalescing logic
and simulates a slow LLM (3 seconds per request) to observe how
many messages get coalesced while the model is still processing.
"""

import asyncio
import time

# -------------------------------------------------------------------
# Redis connection check
# -------------------------------------------------------------------


async def check_redis_connection():
    """Ensure Redis is running and reachable."""
    try:
        import redis

        r = redis.Redis(host="localhost", port=6379, decode_responses=True)
        r.ping()
        print("[INFO] Redis connection successful.")
        return True
    except Exception as e:
        print(f"[ERROR] Redis connection failed: {e}")
        print("To start Redis locally:")
        print("  docker run -d --name redis-test -p 6379:6379 redis:latest")
        return False


# -------------------------------------------------------------------
# Slow LLM simulation test
# -------------------------------------------------------------------


async def simulate_slow_llm_coalescing():
    """
    Send rapid messages from the same user while the LLM is 'thinking' for 3 seconds.
    This helps verify that Redis correctly buffers and coalesces messages.
    """
    from app.debounce_during_processing import queue_or_coalesce

    phone_number = "+5555555555"

    # A burst of messages from the same user
    messages = [
        {
            "conversation_id": 1,
            "phone_number": phone_number,
            "message_content": "Hi",
            "sender_name": "User",
        },
        {
            "conversation_id": 1,
            "phone_number": phone_number,
            "message_content": "Show me potatoes",
            "sender_name": "User",
        },
        {
            "conversation_id": 1,
            "phone_number": phone_number,
            "message_content": "And onions",
            "sender_name": "User",
        },
        {
            "conversation_id": 1,
            "phone_number": phone_number,
            "message_content": "Also cucumbers",
            "sender_name": "User",
        },
    ]

    print("\n=== Simulating Slow LLM Coalescing ===")
    print(f"[TEST] Sending {len(messages)} messages every 0.5s while the LLM runs (3s each).")

    results = []
    start_time = time.time()

    for i, msg in enumerate(messages):
        print(f"\n--- Sending message {i + 1}: '{msg['message_content']}' ---")
        result = await queue_or_coalesce(phone_number, msg)
        print(f"[RESULT] {result}")
        results.append(result)
        await asyncio.sleep(0.5)  # simulate rapid user messages

    print("\n[INFO] Waiting 5 seconds for background tasks to finish...")
    await asyncio.sleep(25)

    total_time = time.time() - start_time
    print(f"[INFO] Test duration: {total_time:.2f}s")

    print("\n=== Summary ===")
    started = sum(1 for r in results if r["status"] == "processing_started")
    buffered = sum(1 for r in results if r["status"] == "buffered")
    print(f"Messages sent: {len(messages)}")
    print(f"Processing started immediately: {started}")
    print(f"Buffered and coalesced: {buffered}")
    print("[INFO] Check your logs for combined message content and coalesced count.")

    return results


# -------------------------------------------------------------------
# Main entrypoint
# -------------------------------------------------------------------


async def main():
    """Run the coalescing test with the real LLM pipeline."""
    print("=== Running Coalescing Simulation (Real Environment) ===")

    if not await check_redis_connection():
        return

    try:
        await simulate_slow_llm_coalescing()
        print("\n✅ Test completed successfully.")
    finally:
        try:
            from app.debounce_during_processing import cleanup_coalescing_service

            await cleanup_coalescing_service()
            print("[INFO] Cleaned up coalescing service.")
        except ImportError:
            print("[WARN] cleanup_coalescing_service not available.")


if __name__ == "__main__":
    asyncio.run(main())
