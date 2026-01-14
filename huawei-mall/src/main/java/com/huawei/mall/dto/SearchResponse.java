package com.huawei.mall.dto;

import com.huawei.mall.document.ProductDocument;
import java.util.List;
import java.util.Map;

/**
 * 搜索响应 DTO
 */
public class SearchResponse {

    private List<SearchHit> hits;
    private Long total;
    private Integer page;
    private Integer size;
    private Long took;  // 搜索耗时（毫秒）
    private Map<String, Object> aggregations;  // 聚合结果
    private List<String> suggestions;  // 搜索建议

    // 构造函数
    public SearchResponse() {
    }

    // Getters and Setters
    public List<SearchHit> getHits() {
        return hits;
    }

    public void setHits(List<SearchHit> hits) {
        this.hits = hits;
    }

    public Long getTotal() {
        return total;
    }

    public void setTotal(Long total) {
        this.total = total;
    }

    public Integer getPage() {
        return page;
    }

    public void setPage(Integer page) {
        this.page = page;
    }

    public Integer getSize() {
        return size;
    }

    public void setSize(Integer size) {
        this.size = size;
    }

    public Long getTook() {
        return took;
    }

    public void setTook(Long took) {
        this.took = took;
    }

    public Map<String, Object> getAggregations() {
        return aggregations;
    }

    public void setAggregations(Map<String, Object> aggregations) {
        this.aggregations = aggregations;
    }

    public List<String> getSuggestions() {
        return suggestions;
    }

    public void setSuggestions(List<String> suggestions) {
        this.suggestions = suggestions;
    }

    /**
     * 搜索命中结果
     */
    public static class SearchHit {
        private ProductDocument source;
        private Float score;
        private Map<String, List<String>> highlight;

        public SearchHit() {
        }

        public ProductDocument getSource() {
            return source;
        }

        public void setSource(ProductDocument source) {
            this.source = source;
        }

        public Float getScore() {
            return score;
        }

        public void setScore(Float score) {
            this.score = score;
        }

        public Map<String, List<String>> getHighlight() {
            return highlight;
        }

        public void setHighlight(Map<String, List<String>> highlight) {
            this.highlight = highlight;
        }
    }
}
