import asyncio

from src.agent.executor import AgentExecutor


class TestAgentExecutor:
    def test_cancel_stores_terminal_result(self):
        async def run_case():
            executor = AgentExecutor()
            started = asyncio.Event()

            async def handler(agent_id, task):
                started.set()
                await asyncio.Event().wait()

            execute_task = asyncio.create_task(
                executor.execute("agent-1", {"id": "task-1"}, handler)
            )

            await started.wait()
            execution_id = next(iter(executor._active_tasks))

            assert executor.cancel(execution_id)
            assert await execute_task == execution_id

            result = executor.get_result(execution_id)
            assert result["execution_id"] == execution_id
            assert result["agent_id"] == "agent-1"
            assert result["task_id"] == "task-1"
            assert result["status"] == "cancelled"
            assert result["error"] == "Execution cancelled"
            assert execution_id not in executor._active_tasks

        asyncio.run(run_case())
