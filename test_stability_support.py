import asyncio
import inspect
import time
import unittest
from stability_support import safe_tool


class StabilityTests(unittest.IsolatedAsyncioTestCase):
    async def test_signature_and_result(self):
        def sample(job_id: int, offset: int = 0) -> dict:
            return {"status": "success", "job_id": job_id, "offset": offset}
        wrapped = safe_tool(sample)
        self.assertEqual(inspect.signature(sample), inspect.signature(wrapped))
        self.assertTrue(inspect.iscoroutinefunction(wrapped))
        self.assertEqual(wrapped.__name__, "sample")
        self.assertEqual(await wrapped(job_id=1), sample(1))

    async def test_event_loop_not_blocked(self):
        def slow() -> dict:
            time.sleep(0.35)
            return {"status": "success"}
        wrapped = safe_tool(slow)
        started = time.monotonic()
        task = asyncio.create_task(wrapped())
        await asyncio.sleep(0.03)
        self.assertLess(time.monotonic() - started, 0.25)
        self.assertFalse(task.done())
        await task

    async def test_concurrent_reads(self):
        def slow() -> dict:
            time.sleep(0.35)
            return {"status": "success"}
        wrapped = safe_tool(slow)
        started = time.monotonic()
        results = await asyncio.gather(*(wrapped() for _ in range(3)))
        self.assertLess(time.monotonic() - started, 0.9)
        self.assertTrue(all(r["status"] == "success" for r in results))

    async def test_safe_read_error(self):
        def bad() -> dict:
            raise RuntimeError("PRIVATE_TEST_SECRET")
        result = await safe_tool(bad)()
        self.assertEqual(result["status"], "error")
        self.assertNotIn("PRIVATE_TEST_SECRET", str(result))

    async def test_writes_serialized(self):
        active = 0
        maximum = 0
        def save_job() -> dict:
            nonlocal active, maximum
            active += 1
            maximum = max(maximum, active)
            time.sleep(0.1)
            active -= 1
            return {"status": "success"}
        wrapped = safe_tool(save_job)
        await asyncio.gather(*(wrapped() for _ in range(3)))
        self.assertEqual(maximum, 1)

    async def test_write_error_not_retried(self):
        calls = 0
        def save_job() -> dict:
            nonlocal calls
            calls += 1
            raise RuntimeError("PRIVATE_TEST_SECRET")
        result = await safe_tool(save_job)()
        self.assertEqual(calls, 1)
        self.assertEqual(result["error_code"], "WRITE_OUTCOME_UNKNOWN")
        self.assertNotIn("PRIVATE_TEST_SECRET", str(result))


if __name__ == "__main__":
    unittest.main(verbosity=2)
