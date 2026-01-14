"""CLI 入口

命令行接口
"""
import asyncio
import click
from rich.console import Console
from rich.table import Table
from orchestrator.core.skill_loader import SkillLoader
from orchestrator.core.tool_registry import ToolRegistry
from orchestrator.core.llm_planner import LLMPlanner
from orchestrator.core.executor import ExecutionEngine
from orchestrator.mcp.client import MCPClient


console = Console()


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """智能任务编排系统

    通过自然语言和 MCP 工具实现任务自动化
    """
    pass


@cli.command()
@click.option('--skill', required=True, help='Skill 名称')
@click.argument('request')
def run(skill: str, request: str):
    """执行任务

    示例: orchestrator run --skill database-ops "备份数据库"
    """
    asyncio.run(_run_task(skill, request))


async def _run_task(skill_name: str, user_request: str):
    """执行任务的异步实现"""
    try:
        # 1. 加载 Skill
        console.print(f"[cyan]🔍 加载 skill: {skill_name}[/cyan]")
        skill_loader = SkillLoader()
        skill = skill_loader.load_skill(skill_name)

        # 2. 初始化 MCP 客户端和工具注册中心
        console.print("[cyan]📦 初始化工具注册中心...[/cyan]")
        mcp_client = MCPClient()

        # TODO: 从配置加载真实的 MCP 工具
        # 当前使用 Mock 工具用于演示
        console.print("[yellow]⚠️  当前使用 Mock 工具（开发模式）[/yellow]")

        registry = ToolRegistry(mcp_client)
        registry.refresh()

        # 3. 过滤工具
        available_tools = registry.filter_tools(skill.tools)
        console.print(f"[cyan]📦 加载 MCP 工具: {len(available_tools)} 个工具[/cyan]")

        # 4. 生成执行计划
        console.print("[cyan]🤔 分析任务需求...[/cyan]")
        planner = LLMPlanner()
        plan = planner.generate_plan(skill, available_tools, user_request)

        # 5. 显示计划
        console.print("\n[bold]📋 生成执行计划:[/bold]")
        for i, step in enumerate(plan.steps, 1):
            console.print(f"  {i}. {step.name} ({step.tool})")
            if step.reasoning:
                console.print(f"     [dim]理由: {step.reasoning}[/dim]")

        # 6. 确认执行
        if not click.confirm("\n确认执行?", default=True):
            console.print("[yellow]已取消[/yellow]")
            return

        # 7. 执行
        console.print("\n[bold]⚙️  执行中...[/bold]")
        engine = ExecutionEngine(mcp_client)
        context = await engine.execute(plan)

        console.print("\n[bold green]✅ 任务完成![/bold green]")

    except FileNotFoundError as e:
        console.print(f"[red]错误: {e}[/red]")
        console.print("[yellow]提示: 使用 'orchestrator skills list' 查看可用的 skills[/yellow]")
    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")
        import traceback
        console.print(f"[dim]{traceback.format_exc()}[/dim]")


@cli.group()
def skills():
    """管理 Skills"""
    pass


@skills.command('list')
def skills_list():
    """列出所有 Skills"""
    loader = SkillLoader()
    skill_names = loader.list_skills()

    if not skill_names:
        console.print("[yellow]没有找到 skills[/yellow]")
        return

    table = Table(title="可用的 Skills")
    table.add_column("名称", style="cyan")

    for name in skill_names:
        table.add_row(name)

    console.print(table)


@skills.command('show')
@click.argument('name')
def skills_show(name: str):
    """查看 Skill 详情"""
    try:
        loader = SkillLoader()
        skill = loader.load_skill(name)

        console.print(f"\n[bold]{skill.metadata.name}[/bold]")
        console.print(f"版本: {skill.metadata.version}")
        console.print(f"作者: {skill.metadata.author}")
        console.print(f"描述: {skill.metadata.description}")
        console.print(f"\n可用工具:")
        for tool in skill.tools:
            console.print(f"  - {tool}")

    except FileNotFoundError:
        console.print(f"[red]Skill '{name}' 不存在[/red]")


@cli.group()
def tools():
    """管理工具"""
    pass


@tools.command('list')
def tools_list():
    """列出所有已注册的 MCP 工具"""
    # 初始化
    client = MCPClient()
    registry = ToolRegistry(client)
    registry.refresh()

    all_tools = registry.list_tools()

    if not all_tools:
        console.print("[yellow]没有找到工具[/yellow]")
        console.print("[dim]提示: 配置 MCP 服务器以加载工具[/dim]")
        return

    table = Table(title="已注册的 MCP 工具")
    table.add_column("工具 ID", style="cyan")
    table.add_column("描述", style="white")

    for tool_id, tool_info in all_tools.items():
        table.add_row(tool_id, tool_info.description)

    console.print(table)


def main():
    """入口函数"""
    cli()


if __name__ == '__main__':
    main()
