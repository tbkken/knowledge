"""
实体对齐与标准化模块
"""
import logging
from typing import Optional, List, Tuple
from Levenshtein import distance as levenshtein_distance
from ..models import EntityStatus, Blackboard, UserProfile
from ..services import Neo4jClient, EntityCandidate

logger = logging.getLogger(__name__)


class EntityLinkingResult:
    """实体对齐结果"""

    def __init__(
        self,
        original_text: str,
        status: EntityStatus,
        entity_id: Optional[str] = None,
        entity_name: Optional[str] = None,
        confidence: float = 0.0,
        candidates: Optional[List[EntityCandidate]] = None,
        error_message: Optional[str] = None
    ):
        self.original_text = original_text
        self.status = status
        self.entity_id = entity_id
        self.entity_name = entity_name
        self.confidence = confidence
        self.candidates = candidates or []
        self.error_message = error_message


class EntityLinker:
    """实体对齐器"""

    def __init__(
        self,
        neo4j_client: Neo4jClient,
        fuzzy_match_threshold: float = 0.8,
        kg_query_timeout: float = 0.5
    ):
        self.neo4j_client = neo4j_client
        self.fuzzy_match_threshold = fuzzy_match_threshold
        self.kg_query_timeout = kg_query_timeout

    def link_entity(
        self,
        text: str,
        entity_type: Optional[str] = None,
        blackboard: Optional[Blackboard] = None,
        user_profile: Optional[UserProfile] = None
    ) -> EntityLinkingResult:
        """
        实体对齐

        Args:
            text: 原始文本
            entity_type: 实体类型
            blackboard: 会话状态（用于消歧）
            user_profile: 用户画像（用于消歧）

        Returns:
            实体对齐结果
        """
        try:
            # 1. 知识图谱查询
            candidates = self.neo4j_client.search_entity(
                query=text,
                entity_type=entity_type,
                limit=5
            )

            if not candidates:
                # 2. 降级到模糊匹配
                logger.info(f"KG search returned no results, trying fuzzy match: {text}")
                return self._fuzzy_match_fallback(text, entity_type)

            # 3. 如果只有一个候选，且置信度足够高，直接返回
            if len(candidates) == 1 and candidates[0].confidence >= 0.9:
                candidate = candidates[0]
                return EntityLinkingResult(
                    original_text=text,
                    status=EntityStatus.RESOLVED,
                    entity_id=candidate.entity_id,
                    entity_name=candidate.name,
                    confidence=candidate.confidence
                )

            # 4. 多个候选，需要消歧
            disambiguated = self._disambiguate(
                candidates,
                blackboard,
                user_profile
            )

            if disambiguated:
                return EntityLinkingResult(
                    original_text=text,
                    status=EntityStatus.RESOLVED,
                    entity_id=disambiguated.entity_id,
                    entity_name=disambiguated.name,
                    confidence=disambiguated.confidence
                )
            else:
                # 无法消歧，返回歧义状态
                return EntityLinkingResult(
                    original_text=text,
                    status=EntityStatus.AMBIGUOUS,
                    candidates=candidates,
                    error_message=f"找到{len(candidates)}个可能的匹配"
                )

        except Exception as e:
            logger.error(f"Entity linking failed: {e}")
            # 降级到保留原始文本
            return EntityLinkingResult(
                original_text=text,
                status=EntityStatus.UNRESOLVED,
                error_message=str(e)
            )

    def _disambiguate(
        self,
        candidates: List[EntityCandidate],
        blackboard: Optional[Blackboard],
        user_profile: Optional[UserProfile]
    ) -> Optional[EntityCandidate]:
        """
        消歧策略

        优先级：
        1. 上下文过滤
        2. 画像过滤
        3. 最热门实体
        """
        # 策略1: 上下文过滤
        if blackboard and blackboard.context.entities:
            filtered = self._filter_by_context(candidates, blackboard)
            if len(filtered) == 1:
                return filtered[0]
            if filtered:
                candidates = filtered

        # 策略2: 画像过滤
        if user_profile:
            filtered = self._filter_by_profile(candidates, user_profile)
            if len(filtered) == 1:
                return filtered[0]
            if filtered:
                candidates = filtered

        # 策略3: 最热门实体
        if candidates:
            # 按热度排序
            sorted_candidates = sorted(
                candidates,
                key=lambda c: c.metadata.get("popularity", 0),
                reverse=True
            )
            return sorted_candidates[0]

        return None

    def _filter_by_context(
        self,
        candidates: List[EntityCandidate],
        blackboard: Blackboard
    ) -> List[EntityCandidate]:
        """根据上下文过滤候选"""
        # 检查上下文中是否提到了品牌
        brand_entity = blackboard.get_entity("brand")
        if brand_entity:
            brand_value = str(brand_entity.value).lower()
            filtered = [
                c for c in candidates
                if c.metadata.get("brand", "").lower() == brand_value
            ]
            if filtered:
                logger.debug(f"Context filter by brand: {len(filtered)} candidates")
                return filtered

        return candidates

    def _filter_by_profile(
        self,
        candidates: List[EntityCandidate],
        user_profile: UserProfile
    ) -> List[EntityCandidate]:
        """根据用户画像过滤候选"""
        # 检查用户偏好品牌
        if user_profile.preferences.favorite_brands:
            favorite_brands = [b.lower() for b in user_profile.preferences.favorite_brands]
            filtered = [
                c for c in candidates
                if c.metadata.get("brand", "").lower() in favorite_brands
            ]
            if filtered:
                logger.debug(f"Profile filter by brands: {len(filtered)} candidates")
                return filtered

        return candidates

    def _fuzzy_match_fallback(
        self,
        text: str,
        entity_type: Optional[str]
    ) -> EntityLinkingResult:
        """模糊匹配降级方案"""
        # TODO: 实现基于编辑距离的模糊匹配
        # 这里简化处理，直接返回未解析状态
        logger.warning(f"Fuzzy match not implemented, keeping original text: {text}")
        return EntityLinkingResult(
            original_text=text,
            status=EntityStatus.UNRESOLVED,
            error_message="知识图谱查询失败，保留原始文本"
        )

    def calculate_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度（基于编辑距离）"""
        if not text1 or not text2:
            return 0.0

        max_len = max(len(text1), len(text2))
        if max_len == 0:
            return 1.0

        dist = levenshtein_distance(text1.lower(), text2.lower())
        similarity = 1.0 - (dist / max_len)
        return similarity
