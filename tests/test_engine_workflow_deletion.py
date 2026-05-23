import asyncio
import logging

from src.orchestrator.engine import OrchestrationEngine


class TestOrchestrationEngineWorkflowDeletion:
    def setup_method(self):
        self.engine = OrchestrationEngine()

    def teardown_method(self):
        self.engine.stop()

    def test_mark_workflow_deleted(self):
        assert self.engine.is_workflow_active("workflow-1")

        self.engine.mark_workflow_deleted("workflow-1")

        assert not self.engine.is_workflow_active("workflow-1")

    def test_task_without_workflow_id_is_dispatched(self):
        task = {"id": "task-1", "target_agent": "agent-1"}

        assert not self.engine._reject_deleted_workflow_task(task)

    def test_task_for_active_workflow_is_dispatched(self):
        task = {
            "id": "task-1",
            "workflow_id": "workflow-1",
            "target_agent": "agent-1",
        }

        assert not self.engine._reject_deleted_workflow_task(task)

    def test_deleted_workflow_task_is_completed_without_dispatch(self, caplog):
        task_id = self.engine.scheduler.enqueue({
            "type": "poll",
            "workflow_id": "workflow-1",
            "target_agent": "agent-1",
        })
        task = asyncio.run(self.engine.scheduler.dequeue())
        self.engine.mark_workflow_deleted("workflow-1")

        with caplog.at_level(logging.WARNING):
            assert self.engine._reject_deleted_workflow_task(task)

        assert task["id"] == task_id
        assert self.engine.scheduler.complete(task_id) is False
        assert "Rejected task" in caplog.text
        assert "workflow-1" in caplog.text
