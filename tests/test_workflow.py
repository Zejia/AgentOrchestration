from src.orchestrator.workflow import StepStatus, WorkflowManager, WorkflowStep


class TestWorkflowManager:
    def setup_method(self):
        self.manager = WorkflowManager()

    def test_execute_workflow_runs_steps(self):
        workflow = self.manager.create_workflow("deploy")
        workflow.add_step(WorkflowStep("build", lambda: "ok"))

        assert self.manager.execute_workflow(workflow.id)

        assert workflow.status == StepStatus.COMPLETED
        assert workflow.steps[0].status == StepStatus.COMPLETED
        assert workflow.steps[0].result == "ok"

    def test_deleted_workflow_stops_stale_poll_commit(self):
        workflow = self.manager.create_workflow("cleanup-race")
        calls = []

        def delete_during_poll():
            calls.append("delete")
            assert self.manager.delete_workflow(workflow.id)
            return "late-result"

        def should_not_run():
            calls.append("next")

        first = WorkflowStep("poll-result", delete_during_poll)
        second = WorkflowStep("next-poll", should_not_run)
        workflow.add_step(first).add_step(second)

        assert not self.manager.execute_workflow(workflow.id)

        assert calls == ["delete"]
        assert self.manager.get_workflow(workflow.id) is None
        assert workflow.status == StepStatus.DELETED
        assert first.status == StepStatus.SKIPPED
        assert first.result is None
        assert second.status == StepStatus.SKIPPED

        events = self.manager.get_audit_events()
        assert [event["event"] for event in events] == [
            "workflow_deleted",
            "stale_workflow_poll_rejected",
        ]
        assert events[-1]["workflow_id"] == workflow.id
        assert events[-1]["step_name"] == "poll-result"
