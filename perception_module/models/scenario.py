"""
场景配置Schema数据模型
"""
from typing import Optional, Any
from pydantic import BaseModel, Field


class SlotValidation(BaseModel):
    """槽位校验规则"""
    pattern: Optional[str] = Field(None, description="正则表达式")
    custom_validator: Optional[str] = Field(None, description="自定义校验函数名")
    min_value: Optional[float] = Field(None, description="最小值")
    max_value: Optional[float] = Field(None, description="最大值")


class SlotDefinition(BaseModel):
    """槽位定义"""
    name: str = Field(..., description="槽位名称")
    type: str = Field(..., description="槽位类型（entity_xxx / enum / string / number等）")
    required: bool = Field(False, description="是否必填")
    extraction_source: list[str] = Field(
        default_factory=lambda: ["user_input"],
        description="提取来源：user_input / context_history / user_profile"
    )
    prompt_on_missing: Optional[str] = Field(None, description="缺失时的澄清话术")
    validation: Optional[SlotValidation] = Field(None, description="槽位级别的校验规则")
    fuzzy_match_threshold: float = Field(0.8, description="模糊匹配阈值（0-1）")
    default_strategy: Optional[str] = Field(None, description="默认值策略")
    multi_value: bool = Field(False, description="是否支持多值")
    options: Optional[list[str]] = Field(None, description="枚举类型的可选值列表")


class BusinessRule(BaseModel):
    """业务规则"""
    rule_id: str = Field(..., description="规则ID")
    rule_type: str = Field(..., description="规则类型: exclusion / dependency / range / pattern / custom")
    condition: str = Field(..., description="规则条件表达式")
    error_message: str = Field(..., description="错误提示信息")
    severity: str = Field("error", description="严重程度: error / warning")


class ScenarioDependencies(BaseModel):
    """场景依赖关系"""
    depends_on: list[str] = Field(default_factory=list, description="依赖的场景列表")
    conditional_trigger: Optional[str] = Field(None, description="条件触发表达式")


class ScenarioMetadata(BaseModel):
    """场景元数据"""
    author: str = Field(..., description="作者")
    created_at: str = Field(..., description="创建日期")
    tags: list[str] = Field(default_factory=list, description="标签列表")
    priority: int = Field(10, description="优先级")


class ScenarioSchema(BaseModel):
    """场景配置Schema"""
    scenario_id: str = Field(..., description="场景唯一标识")
    name: str = Field(..., description="场景名称")
    description: str = Field(..., description="场景描述")
    version: str = Field("1.0.0", description="场景配置版本号")
    enabled: bool = Field(True, description="是否启用该场景")

    slots: list[SlotDefinition] = Field(default_factory=list, description="槽位定义列表")
    business_rules: list[BusinessRule] = Field(default_factory=list, description="业务规则列表")
    dependencies: ScenarioDependencies = Field(
        default_factory=ScenarioDependencies,
        description="场景依赖关系"
    )
    metadata: ScenarioMetadata = Field(..., description="元数据信息")

    # 意图识别相关
    keywords: list[str] = Field(default_factory=list, description="场景关键词")
    examples: list[str] = Field(default_factory=list, description="示例输入")

    def get_slot(self, slot_name: str) -> Optional[SlotDefinition]:
        """获取槽位定义"""
        for slot in self.slots:
            if slot.name == slot_name:
                return slot
        return None

    def get_required_slots(self) -> list[SlotDefinition]:
        """获取所有必填槽位"""
        return [slot for slot in self.slots if slot.required]
