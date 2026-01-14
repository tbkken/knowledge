package com.huawei.mall.service;

import co.elastic.clients.elasticsearch.ElasticsearchClient;
import co.elastic.clients.elasticsearch._types.SortOrder;
import co.elastic.clients.elasticsearch._types.query_dsl.BoolQuery;
import co.elastic.clients.elasticsearch._types.query_dsl.Query;
import co.elastic.clients.elasticsearch.core.SearchRequest;
import co.elastic.clients.elasticsearch.core.SearchResponse;
import co.elastic.clients.elasticsearch.core.search.Hit;
import co.elastic.clients.json.JsonData;
import com.huawei.mall.document.ProductDocument;
import com.huawei.mall.dto.SearchResponse.SearchHit;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 语义搜索服务（基于向量相似度）
 */
@Service
public class SemanticSearchService {

    private static final Logger logger = LoggerFactory.getLogger(SemanticSearchService.class);

    @Autowired
    private ElasticsearchClient esClient;

    @Autowired
    private EmbeddingService embeddingService;

    @Value("${elasticsearch.index.product}")
    private String productIndex;

    /**
     * 语义搜索
     *
     * @param request 搜索请求
     * @return 搜索响应
     */
    public com.huawei.mall.dto.SearchResponse search(com.huawei.mall.dto.SearchRequest request) {
        logger.info("语义搜索: query={}, page={}, size={}",
                    request.getQuery(), request.getPage(), request.getSize());

        try {
            // 1. 生成查询向量
            List<Float> queryVector = embeddingService.getQueryEmbedding(request.getQuery());
            logger.debug("查询向量维度: {}", queryVector.size());

            // 2. 构建 kNN 查询
            Query knnQuery = buildKnnQuery(queryVector, request);

            // 3. 构建搜索请求
            SearchRequest.Builder searchBuilder = new SearchRequest.Builder()
                .index(productIndex)
                .query(knnQuery)
                .from(request.getPage() * request.getSize())
                .size(request.getSize());

            // 4. 添加排序（如果指定）
            if (request.getSortBy() != null) {
                addSorting(searchBuilder, request.getSortBy(), request.getSortOrder());
            }

            // 5. 执行搜索
            SearchResponse<ProductDocument> response = esClient.search(
                searchBuilder.build(),
                ProductDocument.class
            );

            // 6. 转换结果
            return convertResponse(response, request);

        } catch (Exception e) {
            logger.error("语义搜索失败", e);
            throw new RuntimeException("Semantic search failed", e);
        }
    }

    /**
     * 构建 kNN 查询
     */
    private Query buildKnnQuery(List<Float> queryVector, com.huawei.mall.dto.SearchRequest request) {
        BoolQuery.Builder boolBuilder = new BoolQuery.Builder();

        // 使用脚本评分进行向量相似度计算
        // 这里我们对 name_vector 和 description_vector 都进行搜索，取最大相似度
        Map<String, Object> params = new HashMap<>();
        params.put("query_vector", queryVector);

        String script = """
            double maxScore = 0.0;

            // 计算与 name_vector 的余弦相似度（权重 3.0）
            if (doc['name_vector'].size() > 0) {
                double nameScore = cosineSimilarity(params.query_vector, 'name_vector') + 1.0;
                maxScore = Math.max(maxScore, nameScore * 3.0);
            }

            // 计算与 description_vector 的余弦相似度（权重 1.0）
            if (doc['description_vector'].size() > 0) {
                double descScore = cosineSimilarity(params.query_vector, 'description_vector') + 1.0;
                maxScore = Math.max(maxScore, descScore);
            }

            return maxScore;
            """;

        // 基础查询（匹配所有或应用过滤条件）
        BoolQuery.Builder filterBuilder = new BoolQuery.Builder();
        filterBuilder.must(m -> m.matchAll(ma -> ma));

        // 添加过滤条件
        applyFilters(filterBuilder, request);

        boolBuilder.must(filterBuilder.build()._toQuery());

        // 添加脚本评分
        Query scriptScoreQuery = Query.of(q -> q.scriptScore(ss -> ss
            .query(boolBuilder.build()._toQuery())
            .script(sc -> sc
                .inline(i -> i
                    .source(script)
                    .params(params.entrySet().stream()
                        .collect(HashMap::new, (m, e) -> m.put(e.getKey(), JsonData.of(e.getValue())), HashMap::putAll))
                )
            )
        ));

        return scriptScoreQuery;
    }

    /**
     * 应用过滤条件
     */
    private void applyFilters(BoolQuery.Builder builder, com.huawei.mall.dto.SearchRequest request) {
        // 过滤条件：分类
        if (request.getCategories() != null && !request.getCategories().isEmpty()) {
            builder.filter(f -> f.terms(t -> t
                .field("category")
                .terms(ts -> ts.value(request.getCategories().stream()
                    .map(c -> co.elastic.clients.elasticsearch._types.FieldValue.of(c))
                    .toList()))
            ));
        }

        // 过滤条件：品牌
        if (request.getBrand() != null && !request.getBrand().isEmpty()) {
            builder.filter(f -> f.term(t -> t
                .field("brand")
                .value(request.getBrand())
            ));
        }

        // 过滤条件：价格范围
        if (request.getMinPrice() != null || request.getMaxPrice() != null) {
            builder.filter(f -> f.range(r -> {
                var rangeBuilder = r.field("price");
                if (request.getMinPrice() != null) {
                    rangeBuilder.gte(JsonData.of(request.getMinPrice()));
                }
                if (request.getMaxPrice() != null) {
                    rangeBuilder.lte(JsonData.of(request.getMaxPrice()));
                }
                return rangeBuilder;
            }));
        }
    }

    /**
     * 添加排序
     */
    private void addSorting(SearchRequest.Builder builder, String sortBy, String sortOrder) {
        SortOrder order = "desc".equalsIgnoreCase(sortOrder) ? SortOrder.Desc : SortOrder.Asc;

        switch (sortBy) {
            case "price":
                builder.sort(s -> s.field(f -> f.field("price").order(order)));
                break;
            case "sales":
                builder.sort(s -> s.field(f -> f.field("sales_count").order(order)));
                break;
            case "rating":
                builder.sort(s -> s.field(f -> f.field("rating").order(order)));
                break;
            default:
                // 默认按相关度排序
                builder.sort(s -> s.score(sc -> sc.order(SortOrder.Desc)));
        }
    }

    /**
     * 转换搜索响应
     */
    private com.huawei.mall.dto.SearchResponse convertResponse(
            SearchResponse<ProductDocument> esResponse,
            com.huawei.mall.dto.SearchRequest request) {

        com.huawei.mall.dto.SearchResponse response = new com.huawei.mall.dto.SearchResponse();

        List<SearchHit> hits = new ArrayList<>();
        for (Hit<ProductDocument> hit : esResponse.hits().hits()) {
            SearchHit searchHit = new SearchHit();
            searchHit.setSource(hit.source());
            searchHit.setScore(hit.score() != null ? hit.score().floatValue() : 0f);
            hits.add(searchHit);
        }

        response.setHits(hits);
        response.setTotal(esResponse.hits().total() != null ? esResponse.hits().total().value() : 0L);
        response.setPage(request.getPage());
        response.setSize(request.getSize());
        response.setTook(esResponse.took());

        return response;
    }
}
