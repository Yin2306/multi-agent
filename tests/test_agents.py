from coordinator import AgentCoordinator


def test_code_review():
    c = AgentCoordinator.from_config("config.yaml")
    result = c.execute_task({
        "type": "code_review",
        "data": {"files": {"demo.py": "def add(a, b):\n    return a + b\n"}}
    })
    assert "result" in result


def test_task_analysis():
    c = AgentCoordinator.from_config("config.yaml")
    result = c.execute_task({
        "type": "task_analysis",
        "data": {"requirement": "实现登录系统"}
    })
    assert result["success"] is True
