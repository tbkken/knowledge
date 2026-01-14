import pytest
from click.testing import CliRunner
from orchestrator.cli import cli


def test_cli_version():
    """测试版本信息"""
    runner = CliRunner()
    result = runner.invoke(cli, ['--version'])
    assert result.exit_code == 0
    assert "0.1.0" in result.output


def test_cli_help():
    """测试帮助信息"""
    runner = CliRunner()
    result = runner.invoke(cli, ['--help'])
    assert result.exit_code == 0
    # Check for key words in the help text
    assert "智能任务编排系统" in result.output or "任务" in result.output


def test_skills_list_command():
    """测试 skills list 命令"""
    runner = CliRunner()
    result = runner.invoke(cli, ['skills', 'list'])
    assert result.exit_code == 0


def test_tools_list_command():
    """测试 tools list 命令"""
    runner = CliRunner()
    result = runner.invoke(cli, ['tools', 'list'])
    assert result.exit_code == 0
