package com.huawei.mall.service;

import com.huawei.mall.document.ProductDocument;
import com.huawei.mall.dto.SearchResponse.SearchHit;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.util.*;
import java.util.stream.Collectors;

/**
 * 混合搜索服务（RRF 融合）
 * 结合关键字搜索和语义搜索的结果
 */
@Service
public class HybridSearchService {

    private static final Logger logger = LoggerFactory.getLogger(HybridSearchService.class);

    @Autowired
    private KeywordSearchService keywordSearchService;

    @Autowired
    private SemanticSearchService semanticSearchService;

    // RRF 参数：排名常数，用于调节排名的影响
    private static final int RRF_K = 60;

    /**
     * 混合搜索（RRF 算法融合）
     *
     * @param request 搜索请求
     * @return 搜索响应
     */
    public com.huawei.mall.dto.SearchResponse search(com.huawei.mall.dto.SearchRequest request) {
        logger.info("混合搜索: query={}, page={}, size={}",
                    request.getQuery(), request.getPage(), request.getSize());

        long startTime = System.currentTimeMillis();

        try {
            // 1. 同时执行关键字搜索和语义搜索
            // 为了获得更多候选结果用于融合，我们临时增加返回数量
            int originalPage = request.getPage();
            int originalSize = request.getSize();
            int candidateSize = originalSize * 3; // 获取 3 倍的候选结果

            // 临时修改请求参数
            request.setPage(0);
            request.setSize(candidateSize);

            logger.debug("执行关键字搜索...");
            com.huawei.mall.dto.SearchResponse keywordResponse = keywordSearchService.search(request);

            logger.debug("执行语义搜索...");
            com.huawei.mall.dto.SearchResponse semanticResponse = semanticSearchService.search(request);

            // 恢复原始参数
            request.setPage(originalPage);
            request.setSize(originalSize);

            // 2. RRF 融合
            logger.debug("RRF 融合结果...");
            List<SearchHit> fusedHits = rrfFusion(keywordResponse.getHits(), semanticResponse.getHits());

            // 3. 分页
            int from = originalPage * originalSize;
            int to = Math.min(from + originalSize, fusedHits.size());
            List<SearchHit> pagedHits = fusedHits.subList(from, to);

            // 4. 构建响应
            com.huawei.mall.dto.SearchResponse response = new com.huawei.mall.dto.SearchResponse();
            response.setHits(pagedHits);
            response.setTotal((long) fusedHits.size());
            response.setPage(originalPage);
            response.setSize(originalSize);
            response.setTook(System.currentTimeMillis() - startTime);

            logger.info("混合搜索完成，返回 {} 条结果（共 {} 条）",
                        pagedHits.size(), fusedHits.size());

            return response;

        } catch (Exception e) {
            logger.error("混合搜索失败", e);
            throw new RuntimeException("Hybrid search failed", e);
        }
    }

    /**
     * RRF (Reciprocal Rank Fusion) 算法融合多个搜索结果
     *
     * RRF 公式: score(d) = Σ 1 / (k + rank(d))
     * 其中:
     * - d 是文档
     * - k 是常数（通常为 60）
     * - rank(d) 是文档在某个结果列表中的排名（从 1 开始）
     *
     * @param keywordHits 关键字搜索结果
     * @param semanticHits 语义搜索结果
     * @return 融合后的结果列表
     */
    private List<SearchHit> rrfFusion(List<SearchHit> keywordHits, List<SearchHit> semanticHits) {
        // 用于存储每个文档的 RRF 分数
        Map<Integer, Double> rrfScores = new HashMap<>();
        // 用于存储文档对象
        Map<Integer, SearchHit> documents = new HashMap<>();
        // 用于存储高亮信息（来自关键字搜索）
        Map<Integer, Map<String, List<String>>> highlights = new HashMap<>();

        // 1. 计算关键字搜索的 RRF 分数
        for (int i = 0; i < keywordHits.size(); i++) {
            SearchHit hit = keywordHits.get(i);
            Integer productId = hit.getSource().getProductId();
            int rank = i + 1; // 排名从 1 开始

            double score = 1.0 / (RRF_K + rank);
            rrfScores.put(productId, rrfScores.getOrDefault(productId, 0.0) + score);
            documents.put(productId, hit);

            // 保存高亮信息
            if (hit.getHighlight() != null) {
                highlights.put(productId, hit.getHighlight());
            }

            logger.trace("关键字搜索 - 商品 {}, 排名 {}, RRF分数: {}",
                         productId, rank, score);
        }

        // 2. 计算语义搜索的 RRF 分数
        for (int i = 0; i < semanticHits.size(); i++) {
            SearchHit hit = semanticHits.get(i);
            Integer productId = hit.getSource().getProductId();
            int rank = i + 1;

            double score = 1.0 / (RRF_K + rank);
            rrfScores.put(productId, rrfScores.getOrDefault(productId, 0.0) + score);

            // 如果关键字搜索没有这个文档，添加它
            if (!documents.containsKey(productId)) {
                documents.put(productId, hit);
            }

            logger.trace("语义搜索 - 商品 {}, 排名 {}, RRF分数: {}",
                         productId, rank, score);
        }

        // 3. 按 RRF 分数排序
        List<SearchHit> fusedResults = rrfScores.entrySet().stream()
            .sorted(Map.Entry.<Integer, Double>comparingByValue().reversed())
            .map(entry -> {
                Integer productId = entry.getKey();
                Double rrfScore = entry.getValue();

                SearchHit hit = documents.get(productId);
                // 更新分数为 RRF 分数
                hit.setScore(rrfScore.floatValue());

                // 恢复高亮信息
                if (highlights.containsKey(productId)) {
                    hit.setHighlight(highlights.get(productId));
                }

                logger.trace("融合结果 - 商品 {}, 最终 RRF 分数: {}",
                             productId, rrfScore);

                return hit;
            })
            .collect(Collectors.toList());

        logger.debug("RRF 融合完成，关键字结果: {}, 语义结果: {}, 融合结果: {}",
                     keywordHits.size(), semanticHits.size(), fusedResults.size());

        return fusedResults;
    }

    /**
     * 智能搜索路由
     * 根据查询特征自动选择最合适的搜索方式
     *
     * @param request 搜索请求
     * @return 搜索响应
     */
    public com.huawei.mall.dto.SearchResponse smartSearch(com.huawei.mall.dto.SearchRequest request) {
        String query = request.getQuery();

        // 如果查询为空，使用关键字搜索（匹配所有）
        if (query == null || query.trim().isEmpty()) {
            logger.info("空查询，使用关键字搜索");
            return keywordSearchService.search(request);
        }

        // 如果查询包含特殊字符或操作符，使用关键字搜索
        if (containsSearchOperators(query)) {
            logger.info("查询包含操作符，使用关键字搜索");
            return keywordSearchService.search(request);
        }

        // 如果查询很短（< 3 个字符），使用关键字搜索
        if (query.length() < 3) {
            logger.info("查询太短，使用关键字搜索");
            return keywordSearchService.search(request);
        }

        // 如果查询是精确的产品名称或型号，使用关键字搜索
        if (looksLikeExactMatch(query)) {
            logger.info("查询看起来像精确匹配，使用关键字搜索");
            return keywordSearchService.search(request);
        }

        // 默认使用混合搜索
        logger.info("使用混合搜索");
        return search(request);
    }

    /**
     * 检查查询是否包含搜索操作符
     */
    private boolean containsSearchOperators(String query) {
        return query.contains("\"") || query.contains("*") ||
               query.contains("AND") || query.contains("OR") || query.contains("NOT");
    }

    /**
     * 检查查询是否看起来像精确匹配
     */
    private boolean looksLikeExactMatch(String query) {
        // 包含型号模式（如 P60, Mate 50）
        return query.matches(".*[A-Z]+\\d+.*") || query.matches(".*Mate\\s+\\d+.*");
    }
}
