import pytest
from pathlib import Path
from orchestrator.core.skill_loader import SkillLoader
from orchestrator.core.models import SkillConfig


def test_load_skill_from_file(tmp_path):
    """测试从文件加载 Skill"""
    # 创建测试 Skill 文件
    skill_content = """# Test Skill

Test description

## Metadata

```yaml
name: test-skill
version: 1.0.0
author: test
description: Test skill
```

## MCP Tools

```yaml
tools:
  - test/tool1
  - test/tool2
```

## Orchestration Guidelines

Test guidelines
"""

    skill_file = tmp_path / "test-skill.md"
    skill_file.write_text(skill_content, encoding='utf-8')

    loader = SkillLoader(skills_dir=tmp_path)
    config = loader.load_skill("test-skill")

    assert config.metadata.name == "test-skill"
    assert config.metadata.version == "1.0.0"
    assert len(config.tools) == 2
    assert "test/tool1" in config.tools


def test_load_nonexistent_skill():
    """测试加载不存在的 Skill"""
    loader = SkillLoader()
    with pytest.raises(FileNotFoundError):
        loader.load_skill("nonexistent-skill")


def test_parse_yaml_block():
    """测试解析 YAML 代码块"""
    loader = SkillLoader()
    content = """
Some text

```yaml
key1: value1
key2: value2
```

More text
"""
    result = loader._parse_yaml_block(content, "Some text")
    assert result["key1"] == "value1"
    assert result["key2"] == "value2"


def test_list_skills(tmp_path):
    """测试列出所有 Skills"""
    # 创建测试文件
    (tmp_path / "skill1.md").write_text("# Skill 1", encoding='utf-8')
    (tmp_path / "skill2.md").write_text("# Skill 2", encoding='utf-8')
    (tmp_path / "not-a-skill.txt").write_text("Not a skill", encoding='utf-8')

    loader = SkillLoader(skills_dir=tmp_path)
    skills = loader.list_skills()

    assert len(skills) == 2
    assert "skill1" in skills
    assert "skill2" in skills
    assert "not-a-skill" not in skills
