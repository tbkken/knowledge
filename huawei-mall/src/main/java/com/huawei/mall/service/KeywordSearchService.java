package com.huawei.mall.service;

import co.elastic.clients.elasticsearch.ElasticsearchClient;
import co.elastic.clients.elasticsearch._types.SortOrder;
import co.elastic.clients.elasticsearch._types.query_dsl.BoolQuery;
import co.elastic.clients.elasticsearch._types.query_dsl.Query;
import co.elastic.clients.elasticsearch.core.SearchRequest;
import co.elastic.clients.elasticsearch.core.SearchResponse;
import co.elastic.clients.elasticsearch.core.search.Hit;
import co.elastic.clients.elasticsearch.core.search.Highlight;
import co.elastic.clients.elasticsearch.core.search.HighlightField;
import com.huawei.mall.document.ProductDocument;
import com.huawei.mall.dto.SearchResponse.SearchHit;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.util.*;

/**
 * 关键字搜索服务
 */
@Service
public class KeywordSearchService {

    private static final Logger logger = LoggerFactory.getLogger(KeywordSearchService.class);

    @Autowired
    private ElasticsearchClient esClient;

    @Value("${elasticsearch.index.product}")
    private String productIndex;

    /**
     * 关键字搜索
     *
     * @param request 搜索请求
     * @return 搜索响应
     */
    public com.huawei.mall.dto.SearchResponse search(com.huawei.mall.dto.SearchRequest request) {
        logger.info("关键字搜索: query={}, page={}, size={}",
                    request.getQuery(), request.getPage(), request.getSize());

        try {
            // 构建查询
            Query query = buildQuery(request);

            // 构建高亮
            Highlight highlight = null;
            if (Boolean.TRUE.equals(request.getHighlight())) {
                highlight = buildHighlight();
            }

            // 构建搜索请求
            SearchRequest.Builder searchBuilder = new SearchRequest.Builder()
                .index(productIndex)
                .query(query)
                .from(request.getPage() * request.getSize())
                .size(request.getSize());

            // 添加高亮
            if (highlight != null) {
                searchBuilder.highlight(highlight);
            }

            // 添加排序
            if (request.getSortBy() != null) {
                addSorting(searchBuilder, request.getSortBy(), request.getSortOrder());
            }

            // 执行搜索
            SearchResponse<ProductDocument> response = esClient.search(
                searchBuilder.build(),
                ProductDocument.class
            );

            // 转换结果
            return convertResponse(response, request);

        } catch (Exception e) {
            logger.error("关键字搜索失败", e);
            throw new RuntimeException("Keyword search failed", e);
        }
    }

    /**
     * 构建查询
     */
    private Query buildQuery(com.huawei.mall.dto.SearchRequest request) {
        BoolQuery.Builder boolBuilder = new BoolQuery.Builder();

        // 主查询：产品名称和描述的 multi_match
        if (request.getQuery() != null && !request.getQuery().trim().isEmpty()) {
            boolBuilder.must(m -> m.multiMatch(mm -> mm
                .query(request.getQuery())
                .fields("product_name^3", "product_name.ngram^2", "description^1", "category.text^2")
                .type(co.elastic.clients.elasticsearch._types.query_dsl.TextQueryType.BestFields)
                .fuzziness("AUTO")
            ));
        } else {
            // 如果没有查询词，匹配所有
            boolBuilder.must(m -> m.matchAll(ma -> ma));
        }

        // 过滤条件：分类
        if (request.getCategories() != null && !request.getCategories().isEmpty()) {
            boolBuilder.filter(f -> f.terms(t -> t
                .field("category")
                .terms(ts -> ts.value(request.getCategories().stream()
                    .map(c -> co.elastic.clients.elasticsearch._types.FieldValue.of(c))
                    .toList()))
            ));
        }

        // 过滤条件：品牌
        if (request.getBrand() != null && !request.getBrand().isEmpty()) {
            boolBuilder.filter(f -> f.term(t -> t
                .field("brand")
                .value(request.getBrand())
            ));
        }

        // 过滤条件：价格范围
        if (request.getMinPrice() != null || request.getMaxPrice() != null) {
            boolBuilder.filter(f -> f.range(r -> {
                var rangeBuilder = r.field("price");
                if (request.getMinPrice() != null) {
                    rangeBuilder.gte(co.elastic.clients.json.JsonData.of(request.getMinPrice()));
                }
                if (request.getMaxPrice() != null) {
                    rangeBuilder.lte(co.elastic.clients.json.JsonData.of(request.getMaxPrice()));
                }
                return rangeBuilder;
            }));
        }

        return boolBuilder.build()._toQuery();
    }

    /**
     * 构建高亮配置
     */
    private Highlight buildHighlight() {
        Map<String, HighlightField> fields = new HashMap<>();

        fields.put("product_name", HighlightField.of(f -> f
            .preTags("<em class=\"highlight\">")
            .postTags("</em>")
            .numberOfFragments(0)
        ));

        fields.put("description", HighlightField.of(f -> f
            .preTags("<em class=\"highlight\">")
            .postTags("</em>")
            .fragmentSize(200)
            .numberOfFragments(1)
        ));

        return Highlight.of(h -> h.fields(fields));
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

            // 设置高亮
            if (hit.highlight() != null && !hit.highlight().isEmpty()) {
                searchHit.setHighlight(hit.highlight());
            }

            hits.add(searchHit);
        }

        response.setHits(hits);
        response.setTotal(esResponse.hits().total() != null ? esResponse.hits().total().value() : 0L);
        response.setPage(request.getPage());
        response.setSize(request.getSize());
        response.setTook(esResponse.took());

        return response;
    }

    /**
     * 搜索建议（自动补全）
     *
     * @param prefix 前缀
     * @param size   返回数量
     * @return 建议列表
     */
    public List<String> getSuggestions(String prefix, int size) {
        logger.debug("获取搜索建议: prefix={}", prefix);

        try {
            SearchResponse<ProductDocument> response = esClient.search(s -> s
                .index(productIndex)
                .suggest(sg -> sg
                    .suggesters("product_suggest", ss -> ss
                        .prefix(prefix)
                        .completion(c -> c
                            .field("product_name.suggest")
                            .size(size)
                            .skipDuplicates(true)
                        )
                    )
                ),
                ProductDocument.class
            );

            List<String> suggestions = new ArrayList<>();
            if (response.suggest() != null) {
                var suggest = response.suggest().get("product_suggest");
                if (suggest != null && !suggest.isEmpty()) {
                    suggest.get(0).completion().options().forEach(option -> {
                        suggestions.add(option.text());
                    });
                }
            }

            logger.debug("返回 {} 个搜索建议", suggestions.size());
            return suggestions;

        } catch (Exception e) {
            logger.error("获取搜索建议失败", e);
            return new ArrayList<>();
        }
    }
}
