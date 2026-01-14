package com.huawei.mall.service;

import co.elastic.clients.elasticsearch.ElasticsearchClient;
import co.elastic.clients.elasticsearch._types.SortOrder;
import co.elastic.clients.elasticsearch._types.aggregations.Aggregation;
import co.elastic.clients.elasticsearch.core.SearchResponse;
import co.elastic.clients.elasticsearch.core.search.PhraseSuggestOption;
import co.elastic.clients.json.JsonData;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.*;

/**
 * 搜索分析和推荐服务
 */
@Service
public class SearchAnalyticsService {

    private static final Logger logger = LoggerFactory.getLogger(SearchAnalyticsService.class);

    @Autowired
    private ElasticsearchClient esClient;

    @Value("${elasticsearch.index.search_log}")
    private String searchLogIndex;

    @Value("${elasticsearch.index.product}")
    private String productIndex;

    /**
     * 记录搜索日志
     *
     * @param query 查询词
     * @param resultCount 结果数量
     * @param searchType 搜索类型
     * @param executionTime 执行时间（毫秒）
     */
    public void logSearch(String query, long resultCount, String searchType, long executionTime) {
        try {
            Map<String, Object> log = new HashMap<>();
            log.put("query", query);
            log.put("query_text", query);
            log.put("result_count", resultCount);
            log.put("search_type", searchType);
            log.put("timestamp", LocalDateTime.now().format(DateTimeFormatter.ISO_DATE_TIME));
            log.put("execution_time", executionTime);

            esClient.index(i -> i
                .index(searchLogIndex)
                .document(log)
            );

            logger.debug("记录搜索日志: query={}, type={}, results={}, time={}ms",
                        query, searchType, resultCount, executionTime);

        } catch (Exception e) {
            logger.error("记录搜索日志失败", e);
            // 不抛出异常，避免影响搜索主流程
        }
    }

    /**
     * 获取热门搜索词
     *
     * @param size 返回数量
     * @param days 统计最近多少天
     * @return 热门搜索词列表
     */
    public List<String> getHotSearches(int size, int days) {
        logger.debug("获取热门搜索词: size={}, days={}", size, days);

        try {
            // 计算时间范围
            String fromDate = LocalDateTime.now().minusDays(days)
                .format(DateTimeFormatter.ISO_DATE_TIME);

            // 聚合查询
            SearchResponse<ObjectNode> response = esClient.search(s -> s
                .index(searchLogIndex)
                .size(0)
                .query(q -> q.range(r -> r
                    .field("timestamp")
                    .gte(JsonData.of(fromDate))
                ))
                .aggregations("hot_queries", a -> a
                    .terms(t -> t
                        .field("query")
                        .size(size)
                        .order(co.elastic.clients.util.NamedValue.of("_count", SortOrder.Desc))
                    )
                ),
                ObjectNode.class
            );

            List<String> hotSearches = new ArrayList<>();
            if (response.aggregations() != null) {
                var termsAgg = response.aggregations().get("hot_queries");
                if (termsAgg != null && termsAgg.isSterms()) {
                    termsAgg.sterms().buckets().array().forEach(bucket -> {
                        hotSearches.add(bucket.key().stringValue());
                    });
                }
            }

            logger.info("返回 {} 个热门搜索词", hotSearches.size());
            return hotSearches;

        } catch (Exception e) {
            logger.error("获取热门搜索词失败", e);
            return new ArrayList<>();
        }
    }

    /**
     * 智能纠错（拼写建议）
     * 使用模糊搜索获取相似的产品名称作为建议
     *
     * @param query 查询词
     * @return 纠错建议列表
     */
    public List<String> getSpellSuggestions(String query) {
        logger.debug("获取拼写建议: query={}", query);

        try {
            // 使用 multi_match 查询和聚合来获取建议
            SearchResponse<ObjectNode> response = esClient.search(s -> s
                .index(productIndex)
                .size(0)
                .query(q -> q
                    .bool(b -> b
                        .should(sh -> sh
                            .match(m -> m
                                .field("product_name")
                                .query(query)
                                .fuzziness("AUTO")
                            )
                        )
                        .should(sh -> sh
                            .wildcard(w -> w
                                .field("product_name")
                                .value("*" + query + "*")
                            )
                        )
                        .should(sh -> sh
                            .match(m -> m
                                .field("product_name.ngram")
                                .query(query)
                            )
                        )
                        .minimumShouldMatch("1")
                    )
                )
                .aggregations("suggestions", a -> a
                    .terms(t -> t
                        .field("product_name.keyword")
                        .size(5)
                    )
                ),
                ObjectNode.class
            );

            List<String> suggestions = new ArrayList<>();
            if (response.aggregations() != null) {
                var termsAgg = response.aggregations().get("suggestions");
                if (termsAgg != null && termsAgg.isSterms()) {
                    termsAgg.sterms().buckets().array().forEach(bucket -> {
                        String suggestion = bucket.key().stringValue();
                        if (!suggestion.equals(query)) {
                            suggestions.add(suggestion);
                        }
                    });
                }
            }

            logger.debug("返回 {} 个拼写建议", suggestions.size());
            return suggestions;

        } catch (Exception e) {
            logger.error("获取拼写建议失败", e);
            return new ArrayList<>();
        }
    }

    /**
     * 获取搜索趋势
     *
     * @param days 统计天数
     * @return 每天的搜索量统计
     */
    public Map<String, Long> getSearchTrends(int days) {
        logger.debug("获取搜索趋势: days={}", days);

        try {
            String fromDate = LocalDateTime.now().minusDays(days)
                .format(DateTimeFormatter.ISO_DATE_TIME);

            SearchResponse<ObjectNode> response = esClient.search(s -> s
                .index(searchLogIndex)
                .size(0)
                .query(q -> q.range(r -> r
                    .field("timestamp")
                    .gte(JsonData.of(fromDate))
                ))
                .aggregations("daily_searches", a -> a
                    .dateHistogram(dh -> dh
                        .field("timestamp")
                        .calendarInterval(co.elastic.clients.elasticsearch._types.aggregations.CalendarInterval.Day)
                    )
                ),
                ObjectNode.class
            );

            Map<String, Long> trends = new LinkedHashMap<>();
            if (response.aggregations() != null) {
                var dateHistAgg = response.aggregations().get("daily_searches");
                if (dateHistAgg != null && dateHistAgg.isDateHistogram()) {
                    dateHistAgg.dateHistogram().buckets().array().forEach(bucket -> {
                        trends.put(bucket.keyAsString(), bucket.docCount());
                    });
                }
            }

            logger.info("返回 {} 天的搜索趋势", trends.size());
            return trends;

        } catch (Exception e) {
            logger.error("获取搜索趋势失败", e);
            return new LinkedHashMap<>();
        }
    }

    /**
     * 获取搜索统计
     *
     * @return 搜索统计信息
     */
    public Map<String, Object> getSearchStatistics() {
        logger.debug("获取搜索统计");

        try {
            Map<String, Object> stats = new HashMap<>();

            // 总搜索次数
            SearchResponse<ObjectNode> countResponse = esClient.search(s -> s
                .index(searchLogIndex)
                .size(0)
                .query(q -> q.matchAll(m -> m)),
                ObjectNode.class
            );
            long totalSearches = countResponse.hits().total() != null ?
                countResponse.hits().total().value() : 0;
            stats.put("total_searches", totalSearches);

            // 今天的搜索次数
            String today = LocalDateTime.now().toLocalDate()
                .format(DateTimeFormatter.ISO_DATE);
            SearchResponse<ObjectNode> todayResponse = esClient.search(s -> s
                .index(searchLogIndex)
                .size(0)
                .query(q -> q.range(r -> r
                    .field("timestamp")
                    .gte(JsonData.of(today))
                )),
                ObjectNode.class
            );
            long todaySearches = todayResponse.hits().total() != null ?
                todayResponse.hits().total().value() : 0;
            stats.put("today_searches", todaySearches);

            // 平均执行时间
            SearchResponse<ObjectNode> avgResponse = esClient.search(s -> s
                .index(searchLogIndex)
                .size(0)
                .aggregations("avg_time", a -> a
                    .avg(avg -> avg.field("execution_time"))
                ),
                ObjectNode.class
            );
            double avgTime = 0;
            if (avgResponse.aggregations() != null) {
                var avgAgg = avgResponse.aggregations().get("avg_time");
                if (avgAgg != null && avgAgg.isAvg()) {
                    avgTime = avgAgg.avg().value();
                }
            }
            stats.put("avg_execution_time", avgTime);

            // 搜索类型分布
            SearchResponse<ObjectNode> typeResponse = esClient.search(s -> s
                .index(searchLogIndex)
                .size(0)
                .aggregations("search_types", a -> a
                    .terms(t -> t.field("search_type"))
                ),
                ObjectNode.class
            );
            Map<String, Long> typeDistribution = new HashMap<>();
            if (typeResponse.aggregations() != null) {
                var termsAgg = typeResponse.aggregations().get("search_types");
                if (termsAgg != null && termsAgg.isSterms()) {
                    termsAgg.sterms().buckets().array().forEach(bucket -> {
                        typeDistribution.put(bucket.key().stringValue(), bucket.docCount());
                    });
                }
            }
            stats.put("search_type_distribution", typeDistribution);

            logger.info("搜索统计: 总数={}, 今日={}, 平均耗时={}ms",
                       totalSearches, todaySearches, avgTime);

            return stats;

        } catch (Exception e) {
            logger.error("获取搜索统计失败", e);
            return new HashMap<>();
        }
    }

    /**
     * 获取相关搜索（查询相同商品的其他查询词）
     *
     * @param query 当前查询词
     * @param size 返回数量
     * @return 相关搜索词列表
     */
    public List<String> getRelatedSearches(String query, int size) {
        logger.debug("获取相关搜索: query={}, size={}", query, size);

        try {
            // 这里可以实现基于用户行为的相关搜索
            // 简化版本：返回热门搜索中与当前查询相关的
            List<String> hotSearches = getHotSearches(size * 3, 7);

            List<String> relatedSearches = hotSearches.stream()
                .filter(hot -> !hot.equals(query))
                .filter(hot -> isRelated(query, hot))
                .limit(size)
                .toList();

            logger.debug("返回 {} 个相关搜索", relatedSearches.size());
            return relatedSearches;

        } catch (Exception e) {
            logger.error("获取相关搜索失败", e);
            return new ArrayList<>();
        }
    }

    /**
     * 判断两个查询是否相关
     */
    private boolean isRelated(String query1, String query2) {
        // 简单的相关性判断：包含相同的词
        String[] words1 = query1.toLowerCase().split("\\s+");
        String[] words2 = query2.toLowerCase().split("\\s+");

        for (String word1 : words1) {
            for (String word2 : words2) {
                if (word1.equals(word2) && word1.length() > 1) {
                    return true;
                }
            }
        }
        return false;
    }
}
