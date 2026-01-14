import pytest
from pydantic import ValidationError
from orchestrator.core.models import (
    SkillMetadata,
    SkillConfig,
    ExecutionStep,
    ExecutionPlan,
)


def test_skill_metadata_valid():
    """测试有效的 Skill 元数据"""
    metadata = SkillMetadata(
        name="test-skill",
        version="1.0.0",
        author="test",
        description="Test skill"
    )
    assert metadata.name == "test-skill"
    assert metadata.version == "1.0.0"


def test_skill_metadata_missing_required():
    """测试缺少必需字段"""
    with pytest.raises(ValidationError):
        SkillMetadata(name="test")


def test_skill_config_valid():
    """测试有效的 Skill 配置"""
    config = SkillConfig(
        metadata=SkillMetadata(
            name="test",
            version="1.0.0",
            author="test",
            description="test"
        ),
        tools=["database/*", "filesystem/compress"],
        orchestration_guidelines="Test guidelines"
    )
    assert len(config.tools) == 2
    assert config.tools[0] == "database/*"


def test_execution_step_valid():
    """测试有效的执行步骤"""
    step = ExecutionStep(
        name="导出数据库",
        tool="database/export",
        params={"database": "test"},
        output="db_file",
        on_error="stop"
    )
    assert step.tool == "database/export"
    assert step.on_error == "stop"


def test_execution_step_with_retry():
    """测试带重试的执行步骤"""
    step = ExecutionStep(
        name="上传文件",
        tool="cloud/upload",
        params={"file": "test.txt"},
        on_error="retry",
        retry_count=3,
        retry_delay=5
    )
    assert step.on_error == "retry"
    assert step.retry_count == 3


def test_execution_step_invalid_on_error():
    """测试无效的错误处理策略"""
    with pytest.raises(ValidationError):
        ExecutionStep(
            name="test",
            tool="test/tool",
            params={},
            on_error="invalid"
        )


def test_execution_plan_valid():
    """测试有效的执行计划"""
    plan = ExecutionPlan(
        steps=[
            ExecutionStep(
                name="步骤1",
                tool="tool1",
                params={},
                on_error="stop"
            ),
            ExecutionStep(
                name="步骤2",
                tool="tool2",
                params={},
                on_error="continue"
            )
        ]
    )
    assert len(plan.steps) == 2


def test_execution_plan_empty():
    """测试空执行计划"""
    with pytest.raises(ValidationError):
        ExecutionPlan(steps=[])
