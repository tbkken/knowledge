"""
主流程编排器
"""
import logging
import time
from typing import Optional
from ..models import (
    PerceptionRequest,
    PerceptionResponse,
    PerceptionStatus,
    SpeechAct,
    ExecutionScenario,
    SlotSourceInfo,
    SlotSource,
    EntityStatus,
    ErrorInfo,
    ErrorCode,
    TraceInfo,
    PipelineStage,
    ContextSnapshot
)
from ..services import RedisClient, MySQLClient, Neo4jClient, LLMClient
from ..processors import (
    InputPreprocessor,
    ContextLoader,
    NLUProcessor,
    EntityLinker,
    Validator,
    Clarifier
)
from .config import Config

logger = logging.getLogger(__name__)


class PerceptionPipeline:
    """感知输入流水线"""

    def __init__(self, config: Optional[Config] = None):
        """
        初始化流水线

        Args:
            config: 配置对象
        """
        if config is None:
            config = Config()

        self.config = config

        # 初始化外部服务客户端
        self.redis_client = RedisClient(
            host=config.get("redis.host"),
            port=config.get("redis.port"),
            password=config.get("redis.password"),
            db=config.get("redis.db")
        )

        self.mysql_client = MySQLClient(
            host=config.get("mysql.host"),
            port=config.get("mysql.port"),
            user=config.get("mysql.user"),
            password=config.get("mysql.password"),
            database=config.get("mysql.database")
        )

        self.neo4j_client = Neo4jClient(
            uri=config.get("neo4j.uri"),
            user=config.get("neo4j.user"),
            password=config.get("neo4j.password"),
            database=config.get("neo4j.database")
        )

        self.llm_client = LLMClient(
            base_url=config.get("llm.base_url"),
            api_key=config.get("llm.api_key"),
            model=config.get("llm.model"),
            timeout=config.get("llm.timeout")
        )

        # 初始化处理器
        self.preprocessor = InputPreprocessor()
        self.context_loader = ContextLoader(
            self.redis_client,
            self.mysql_client,
            self.llm_client
        )
        self.nlu_processor = NLUProcessor(
            self.llm_client,
            config.get_scenarios(),
            config.get("perception.confidence_threshold", 0.7)
        )
        self.entity_linker = EntityLinker(
            self.neo4j_client,
            config.get("perception.fuzzy_match_threshold", 0.8)
        )
        self.validator = Validator()
        self.clarifier = Clarifier()

        logger.info("Perception pipeline initialized")

    def process(self, request: PerceptionRequest) -> PerceptionResponse:
        """
        处理感知请求

        Args:
            request: 感知请求

        Returns:
            感知响应
        """
        start_time = time.time()
        pipeline_stages = []
        errors = []
        warnings = []
        llm_calls = 0
        kg_queries = 0

        try:
            logger.info(f"[Pipeline] ===== START PROCESSING ===== request_id={request.request_id}, session_id={request.session_id}, user_id={request.user_id}")
            logger.debug(f"[Pipeline] Input text: {request.input.content.text[:100]}...")

            # 阶段1: 输入预处理
            logger.info(f"[Pipeline] Stage 1: Input Preprocessing")
            stage_start = time.time()
            passed, normalized_text, error_msg = self.preprocessor.process(
                request.input.content.text,
                request.user_id,
                request.session_id
            )
            stage_duration = int((time.time() - stage_start) * 1000)
            pipeline_stages.append(PipelineStage(
                stage="input_preprocessing",
                duration_ms=stage_duration,
                success=passed
            ))
            logger.info(f"[Pipeline] Stage 1 completed - success={passed}, duration={stage_duration}ms")

            if not passed:
                logger.warning(f"[Pipeline] Input preprocessing failed - error={error_msg}")
                return self._create_error_response(
                    request,
                    ErrorCode.SENSITIVE_CONTENT_DETECTED if "敏感" in error_msg else ErrorCode.INPUT_TOO_LONG,
                    error_msg,
                    pipeline_stages
                )

            # 阶段2: 上下文装载
            logger.info(f"[Pipeline] Stage 2: Context Loading")
            stage_start = time.time()
            blackboard = self.context_loader.load_blackboard(
                request.session_id,
                request.user_id
            )
            user_profile = self.context_loader.load_user_profile(request.user_id)
            stage_duration = int((time.time() - stage_start) * 1000)
            pipeline_stages.append(PipelineStage(
                stage="context_loading",
                duration_ms=stage_duration
            ))
            logger.info(f"[Pipeline] Stage 2 completed - duration={stage_duration}ms, history_turns={len(blackboard.history)}")

            # 阶段3: Speech Act判断
            logger.info(f"[Pipeline] Stage 3: Speech Act Detection")
            stage_start = time.time()
            speech_act = self.context_loader.detect_speech_act(
                normalized_text,
                blackboard
            )
            llm_calls += 1
            stage_duration = int((time.time() - stage_start) * 1000)
            pipeline_stages.append(PipelineStage(
                stage="speech_act_detection",
                duration_ms=stage_duration
            ))
            logger.info(f"[Pipeline] Stage 3 completed - speech_act={speech_act.value}, duration={stage_duration}ms")

            # 处理特殊Speech Act
            if speech_act == SpeechAct.CANCELLATION:
                logger.info(f"[Pipeline] Special handling: CANCELLATION detected")
                # 取消当前会话
                self.redis_client.delete_blackboard(request.session_id)
                return self._create_simple_response(
                    request,
                    PerceptionStatus.READY,
                    "已取消",
                    pipeline_stages,
                    llm_calls,
                    kg_queries
                )

            if speech_act == SpeechAct.CHIT_CHAT:
                # 转闲聊模块
                return self._create_error_response(
                    request,
                    ErrorCode.NO_INTENT_MATCHED,
                    "抱歉，我没有理解您的需求",
                    pipeline_stages
                )

            # 阶段4: NLU处理
            logger.info(f"[Pipeline] Stage 4: NLU Processing")
            stage_start = time.time()
            scenario_results = self.nlu_processor.process(
                normalized_text,
                blackboard,
                user_profile
            )
            llm_calls += 1
            stage_duration = int((time.time() - stage_start) * 1000)
            pipeline_stages.append(PipelineStage(
                stage="nlu",
                duration_ms=stage_duration
            ))
            logger.info(f"[Pipeline] Stage 4 completed - scenarios_found={len(scenario_results)}, duration={stage_duration}ms")
            if scenario_results:
                for sr in scenario_results:
                    logger.debug(f"[Pipeline]   - Scenario: {sr.scenario.scenario_id} (confidence={sr.confidence:.2f}, slots={len(sr.slots)})")

            if not scenario_results:
                logger.warning(f"[Pipeline] No intent matched")
                return self._create_error_response(
                    request,
                    ErrorCode.NO_INTENT_MATCHED,
                    "无法识别意图",
                    pipeline_stages
                )

            # 阶段5: 实体对齐
            logger.info(f"[Pipeline] Stage 5: Entity Linking")
            stage_start = time.time()
            entity_linking_count = 0
            for scenario_result in scenario_results:
                logger.debug(f"[Pipeline] Processing entity linking for scenario: {scenario_result.scenario.scenario_id}")
                for slot_name, slot_result in list(scenario_result.slots.items()):
                    slot_def = scenario_result.scenario.get_slot(slot_name)
                    if slot_def and slot_def.type.startswith("entity_"):
                        entity_type = slot_def.type.replace("entity_", "")
                        logger.debug(f"[Pipeline]   - Linking slot: {slot_name} (value={slot_result.value}, type={entity_type})")
                        linking_result = self.entity_linker.link_entity(
                            str(slot_result.value),
                            entity_type,
                            blackboard,
                            user_profile
                        )
                        kg_queries += 1
                        entity_linking_count += 1

                        # 更新槽位值
                        if linking_result.status == EntityStatus.RESOLVED:
                            logger.info(f"[Pipeline]   - Entity linked: {slot_name}={slot_result.value} -> entity_id={linking_result.entity_id} (confidence={linking_result.confidence:.2f})")
                            slot_result.value = linking_result.entity_id
                            slot_result.confidence = linking_result.confidence
                        else:
                            logger.warning(f"[Pipeline]   - Entity linking failed: {slot_name}={slot_result.value}, status={linking_result.status.value}")
                        # 保存对齐结果用于后续校验
                        scenario_result.slots[f"_linking_{slot_name}"] = linking_result

            stage_duration = int((time.time() - stage_start) * 1000)
            pipeline_stages.append(PipelineStage(
                stage="entity_linking",
                duration_ms=stage_duration
            ))
            logger.info(f"[Pipeline] Stage 5 completed - entities_linked={entity_linking_count}, kg_queries={kg_queries}, duration={stage_duration}ms")

            # 阶段6: 业务逻辑校验
            stage_start = time.time()
            all_valid = True
            clarification_context = None

            for scenario_result in scenario_results:
                # 准备实体对齐结果
                entity_linking_results = {
                    k.replace("_linking_", ""): v
                    for k, v in scenario_result.slots.items()
                    if k.startswith("_linking_")
                }

                # 校验
                validation_result = self.validator.validate(
                    scenario_result.scenario,
                    {k: v.value for k, v in scenario_result.slots.items() if not k.startswith("_linking_")},
                    entity_linking_results
                )

                if not validation_result.is_valid:
                    all_valid = False
                    # 生成澄清
                    clarification_context = self.clarifier.generate_clarification(
                        scenario_result.scenario,
                        validation_result,
                        entity_linking_results
                    )
                    break

            pipeline_stages.append(PipelineStage(
                stage="validation",
                duration_ms=int((time.time() - stage_start) * 1000)
            ))

            # 如果需要澄清
            if clarification_context:
                # 检查澄清次数限制
                if blackboard.should_stop_clarification(clarification_context.slot_name):
                    # 超过澄清次数限制，使用默认值或跳过
                    logger.warning(f"Clarification limit exceeded: {clarification_context.slot_name}")
                else:
                    # 更新黑板
                    blackboard.context.pending_clarification = clarification_context.model_dump()
                    blackboard.increment_clarification(clarification_context.slot_name)
                    self.context_loader.save_blackboard(blackboard)

                    return self._create_clarification_response(
                        request,
                        clarification_context,
                        blackboard,
                        pipeline_stages,
                        llm_calls,
                        kg_queries
                    )

            # 阶段7: 构建执行计划
            execution_plan = []
            for i, scenario_result in enumerate(scenario_results):
                # 清理内部字段
                clean_slots = {
                    k: v.value
                    for k, v in scenario_result.slots.items()
                    if not k.startswith("_linking_")
                }

                slot_sources = {
                    k: SlotSourceInfo(
                        source=v.source,
                        confidence=v.confidence,
                        original_text=v.original_text
                    )
                    for k, v in scenario_result.slots.items()
                    if not k.startswith("_linking_")
                }

                execution_plan.append(ExecutionScenario(
                    sequence=i + 1,
                    scenario_id=scenario_result.scenario.scenario_id,
                    scenario_name=scenario_result.scenario.name,
                    priority=scenario_result.scenario.metadata.priority,
                    slots=clean_slots,
                    slot_sources=slot_sources
                ))

            # 更新黑板
            blackboard.add_history(
                normalized_text,
                speech_act,
                [s.scenario.scenario_id for s in scenario_results]
            )
            # 更新实体到黑板
            for scenario_result in scenario_results:
                for slot_name, slot_result in scenario_result.slots.items():
                    if not slot_name.startswith("_linking_"):
                        blackboard.add_entity(
                            slot_name,
                            slot_result.value,
                            slot_result.confidence,
                            slot_result.source.value,
                            len(blackboard.history)
                        )
            self.context_loader.save_blackboard(blackboard)

            # 构建响应
            total_latency = int((time.time() - start_time) * 1000)

            logger.info(f"[Pipeline] ===== PROCESSING COMPLETED ===== status=READY, total_latency={total_latency}ms, llm_calls={llm_calls}, kg_queries={kg_queries}")
            logger.info(f"[Pipeline] Execution plan: {len(execution_plan)} scenarios")
            for plan in execution_plan:
                logger.debug(f"[Pipeline]   - Scenario {plan.sequence}: {plan.scenario_id} (priority={plan.priority}, slots={len(plan.slots)})")

            return PerceptionResponse(
                request_id=request.request_id,
                session_id=request.session_id,
                user_id=request.user_id,
                status=PerceptionStatus.READY,
                execution_plan=execution_plan,
                context_snapshot=ContextSnapshot(
                    blackboard=blackboard.model_dump(),
                    turn_number=len(blackboard.history),
                    last_speech_act=speech_act.value
                ),
                trace=TraceInfo(
                    perception_latency_ms=total_latency,
                    llm_calls=llm_calls,
                    kg_queries=kg_queries,
                    pipeline_stages=pipeline_stages
                ),
                errors=errors,
                warnings=warnings
            )

        except Exception as e:
            logger.error(f"Pipeline processing failed: {e}", exc_info=True)
            return self._create_error_response(
                request,
                ErrorCode.LLM_CALL_TIMEOUT,
                f"系统错误：{str(e)}",
                pipeline_stages
            )

    def _create_error_response(
        self,
        request: PerceptionRequest,
        error_code: ErrorCode,
        error_message: str,
        pipeline_stages: list
    ) -> PerceptionResponse:
        """创建错误响应"""
        return PerceptionResponse(
            request_id=request.request_id,
            session_id=request.session_id,
            user_id=request.user_id,
            status=PerceptionStatus.ERROR,
            trace=TraceInfo(
                perception_latency_ms=sum(s.duration_ms for s in pipeline_stages),
                llm_calls=0,
                kg_queries=0,
                pipeline_stages=pipeline_stages
            ),
            errors=[ErrorInfo(
                code=error_code.value,
                type=error_code.name,
                message=error_message,
                user_message=error_message
            )]
        )

    def _create_simple_response(
        self,
        request: PerceptionRequest,
        status: PerceptionStatus,
        message: str,
        pipeline_stages: list,
        llm_calls: int,
        kg_queries: int
    ) -> PerceptionResponse:
        """创建简单响应"""
        return PerceptionResponse(
            request_id=request.request_id,
            session_id=request.session_id,
            user_id=request.user_id,
            status=status,
            clarification_msg=message,
            trace=TraceInfo(
                perception_latency_ms=sum(s.duration_ms for s in pipeline_stages),
                llm_calls=llm_calls,
                kg_queries=kg_queries,
                pipeline_stages=pipeline_stages
            )
        )

    def _create_clarification_response(
        self,
        request: PerceptionRequest,
        clarification_context,
        blackboard,
        pipeline_stages: list,
        llm_calls: int,
        kg_queries: int
    ) -> PerceptionResponse:
        """创建澄清响应"""
        return PerceptionResponse(
            request_id=request.request_id,
            session_id=request.session_id,
            user_id=request.user_id,
            status=PerceptionStatus.NEED_CLARIFICATION,
            clarification_msg=clarification_context.message,
            clarification_context=clarification_context,
            context_snapshot=ContextSnapshot(
                blackboard=blackboard.model_dump(),
                turn_number=len(blackboard.history),
                last_speech_act=SpeechAct.REQUEST.value
            ),
            trace=TraceInfo(
                perception_latency_ms=sum(s.duration_ms for s in pipeline_stages),
                llm_calls=llm_calls,
                kg_queries=kg_queries,
                pipeline_stages=pipeline_stages
            )
        )

    def close(self):
        """关闭资源"""
        self.redis_client.close()
        self.neo4j_client.close()
        logger.info("Pipeline closed")
