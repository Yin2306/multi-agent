from coordinator import AgentCoordinator


def test_coordinator_loads():
    c = AgentCoordinator.from_config("config.yaml")
    assert c is not None


def test_execute_unknown():
    c = AgentCoordinator.from_config("config.yaml")
    result = c.execute_task({"type": "unknown"})
    assert result["success"] is False
