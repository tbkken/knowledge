"""执行引擎

按计划执行任务步骤
"""
import asyncio
from typing import Optional
from rich.console import Console
from orchestrator.core.models import ExecutionPlan, ExecutionStep
from orchestrator.core.context import ExecutionContext
from orchestrator.mcp.client import MCPClient


console = Console()


class ExecutionEngine:
    """执行引擎"""

    def __init__(self, mcp_client: MCPClient):
        """初始化

        Args:
            mcp_client: MCP 客户端
        """
        self.mcp_client = mcp_client

    async def execute(self, plan: ExecutionPlan) -> ExecutionContext:
        """执行计划

        Args:
            plan: 执行计划

        Returns:
            执行上下文

        Raises:
            Exception: 当步骤失败且 on_error='stop' 时
        """
        context = ExecutionContext()

        for i, step in enumerate(plan.steps, 1):
            console.print(f"[cyan]→ 步骤 {i}/{len(plan.steps)}: {step.name}[/cyan]")

            try:
                await self._execute_step(step, context)
                console.print(f"[green]✓ 步骤 {i}/{len(plan.steps)}: {step.name} [完成][/green]")

            except Exception as e:
                console.print(f"[red]✗ 步骤 {i}/{len(plan.steps)}: {step.name} [失败][/red]")
                console.print(f"[red]  错误: {str(e)}[/red]")

                if step.on_error == "stop":
                    raise
                elif step.on_error == "continue":
                    console.print("[yellow]  继续执行后续步骤...[/yellow]")
                    continue
                elif step.on_error == "retry":
                    # 简化版重试逻辑
                    retry_count = step.retry_count or 3
                    retry_delay = step.retry_delay or 5

                    for attempt in range(retry_count):
                        console.print(f"[yellow]  重试 {attempt + 1}/{retry_count}...[/yellow]")
                        await asyncio.sleep(retry_delay)

                        try:
                            await self._execute_step(step, context)
                            console.print(f"[green]✓ 步骤 {i}/{len(plan.steps)}: {step.name} [重试成功][/green]")
                            break
                        except Exception:
                            if attempt == retry_count - 1:
                                raise

        return context

    async def _execute_step(self, step: ExecutionStep, context: ExecutionContext):
        """执行单个步骤

        Args:
            step: 执行步骤
            context: 执行上下文
        """
        # 解析参数中的变量引用
        resolved_params = context.resolve_params(step.params)

        # 调用 MCP 工具
        result = await self.mcp_client.call_tool(step.tool, resolved_params)

        # 保存结果到上下文
        if step.output:
            context.set(step.output, result)
            console.print(f"[dim]  → context.{step.output} = {result}[/dim]")
