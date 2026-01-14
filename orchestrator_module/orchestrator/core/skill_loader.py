"""Skill 加载器

从 Markdown 文件加载和解析 Skill 配置
"""
import re
import yaml
from pathlib import Path
from typing import Dict, List, Any
from orchestrator.core.models import SkillConfig, SkillMetadata


class SkillLoader:
    """Skill 加载器"""

    def __init__(self, skills_dir: Path = None):
        """初始化

        Args:
            skills_dir: Skills 目录路径，默认为项目根目录的 skills/
        """
        if skills_dir is None:
            # 获取项目根目录
            current_file = Path(__file__)
            project_root = current_file.parent.parent.parent
            skills_dir = project_root / "skills"

        self.skills_dir = Path(skills_dir)

    def load_skill(self, skill_name: str) -> SkillConfig:
        """加载 Skill 配置

        Args:
            skill_name: Skill 名称（不含 .md 后缀）

        Returns:
            SkillConfig 对象

        Raises:
            FileNotFoundError: Skill 文件不存在
        """
        skill_file = self.skills_dir / f"{skill_name}.md"

        if not skill_file.exists():
            raise FileNotFoundError(f"Skill file not found: {skill_file}")

        content = skill_file.read_text(encoding='utf-8')

        # 解析各个部分
        metadata_dict = self._parse_yaml_block(content, "## Metadata")
        tools_dict = self._parse_yaml_block(content, "## MCP Tools")
        guidelines = self._extract_section(content, "## Orchestration Guidelines")

        # 构造 SkillConfig
        metadata = SkillMetadata(**metadata_dict)

        return SkillConfig(
            metadata=metadata,
            tools=tools_dict.get("tools", []),
            orchestration_guidelines=guidelines
        )

    def _parse_yaml_block(self, content: str, section_header: str) -> Dict[str, Any]:
        """解析 YAML 代码块

        Args:
            content: Markdown 内容
            section_header: 章节标题（如 "## Metadata"）

        Returns:
            解析后的字典
        """
        # 找到章节
        pattern = rf'{re.escape(section_header)}.*?```yaml\n(.*?)\n```'
        match = re.search(pattern, content, re.DOTALL)

        if not match:
            return {}

        yaml_content = match.group(1)
        return yaml.safe_load(yaml_content)

    def _extract_section(self, content: str, section_header: str) -> str:
        """提取章节内容

        Args:
            content: Markdown 内容
            section_header: 章节标题

        Returns:
            章节内容
        """
        # 找到章节开始
        pattern = rf'{re.escape(section_header)}\n\n(.*?)(?=\n##|\Z)'
        match = re.search(pattern, content, re.DOTALL)

        if not match:
            return ""

        return match.group(1).strip()

    def list_skills(self) -> List[str]:
        """列出所有可用的 Skills

        Returns:
            Skill 名称列表
        """
        if not self.skills_dir.exists():
            return []

        skills = []
        for file in self.skills_dir.glob("*.md"):
            skills.append(file.stem)

        return sorted(skills)
