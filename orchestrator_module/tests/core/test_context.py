import pytest
from orchestrator.core.context import ExecutionContext


def test_context_set_and_get():
    """测试基本的设置和获取"""
    ctx = ExecutionContext()
    ctx.set("key1", "value1")
    assert ctx.get("key1") == "value1"


def test_context_get_nonexistent_key():
    """测试获取不存在的键"""
    ctx = ExecutionContext()
    with pytest.raises(KeyError):
        ctx.get("nonexistent")


def test_context_nested_set():
    """测试嵌套数据设置"""
    ctx = ExecutionContext()
    ctx.set("result", {"file_path": "/tmp/test.txt", "size": 1024})
    assert ctx.get("result")["file_path"] == "/tmp/test.txt"


def test_context_resolve_variable():
    """测试变量引用解析"""
    ctx = ExecutionContext()
    ctx.set("db_file", "/tmp/backup.sql")

    resolved = ctx.resolve("${context.db_file}")
    assert resolved == "/tmp/backup.sql"


def test_context_resolve_nested_variable():
    """测试嵌套变量引用解析"""
    ctx = ExecutionContext()
    ctx.set("result", {"file_path": "/tmp/test.txt"})

    resolved = ctx.resolve("${context.result.file_path}")
    assert resolved == "/tmp/test.txt"


def test_context_resolve_in_dict():
    """测试字典中的变量引用解析"""
    ctx = ExecutionContext()
    ctx.set("input_file", "/tmp/input.txt")

    params = {"file": "${context.input_file}", "format": "json"}
    resolved = ctx.resolve_params(params)

    assert resolved["file"] == "/tmp/input.txt"
    assert resolved["format"] == "json"


def test_context_to_dict():
    """测试导出为字典"""
    ctx = ExecutionContext()
    ctx.set("key1", "value1")
    ctx.set("key2", {"nested": "value2"})

    data = ctx.to_dict()
    assert data["key1"] == "value1"
    assert data["key2"]["nested"] == "value2"
