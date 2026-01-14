package com.huawei.mall.controller;

import com.huawei.mall.dto.SearchRequest;
import com.huawei.mall.dto.SearchResponse;
import com.huawei.mall.service.*;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.*;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 搜索控制器
 */
@Controller
@RequestMapping("/search")
public class SearchController {

    private static final Logger logger = LoggerFactory.getLogger(SearchController.class);

    @Autowired
    private KeywordSearchService keywordSearchService;

    @Autowired
    private SemanticSearchService semanticSearchService;

    @Autowired
    private HybridSearchService hybridSearchService;

    @Autowired
    private SearchAnalyticsService analyticsService;

    @Autowired
    private ProductSyncService productSyncService;

    /**
     * 搜索页面
     */
    @GetMapping("")
    public String searchPage(
            @RequestParam(required = false) String q,
            @RequestParam(required = false, defaultValue = "hybrid") String type,
            @RequestParam(required = false, defaultValue = "0") Integer page,
            @RequestParam(required = false, defaultValue = "20") Integer size,
            Model model) {

        logger.info("搜索页面: query={}, type={}, page={}", q, type, page);

        // 构建搜索请求
        SearchRequest request = new SearchRequest();
        request.setQuery(q);
        request.setSearchType(type);
        request.setPage(page);
        request.setSize(size);

        SearchResponse response = null;
        if (q != null && !q.trim().isEmpty()) {
            long startTime = System.currentTimeMillis();

            // 根据类型执行搜索
            switch (type) {
                case "keyword":
                    response = keywordSearchService.search(request);
                    break;
                case "semantic":
                    response = semanticSearchService.search(request);
                    break;
                case "hybrid":
                default:
                    response = hybridSearchService.search(request);
            }

            long executionTime = System.currentTimeMillis() - startTime;

            // 记录搜索日志
            analyticsService.logSearch(q, response.getTotal(), type, executionTime);
        }

        // 获取热门搜索
        List<String> hotSearches = analyticsService.getHotSearches(10, 7);

        // 传递数据到页面
        model.addAttribute("query", q);
        model.addAttribute("searchType", type);
        model.addAttribute("page", page);
        model.addAttribute("size", size);
        model.addAttribute("response", response);
        model.addAttribute("hotSearches", hotSearches);

        return "search";
    }

    /**
     * API: 统一搜索接口
     */
    @PostMapping("/api")
    @ResponseBody
    public ResponseEntity<SearchResponse> search(@RequestBody SearchRequest request) {
        logger.info("API搜索: query={}, type={}", request.getQuery(), request.getSearchType());

        long startTime = System.currentTimeMillis();
        SearchResponse response;

        String searchType = request.getSearchType() != null ? request.getSearchType() : "hybrid";

        switch (searchType) {
            case "keyword":
                response = keywordSearchService.search(request);
                break;
            case "semantic":
                response = semanticSearchService.search(request);
                break;
            case "hybrid":
            default:
                response = hybridSearchService.search(request);
        }

        long executionTime = System.currentTimeMillis() - startTime;

        // 记录搜索日志
        if (request.getQuery() != null) {
            analyticsService.logSearch(
                request.getQuery(),
                response.getTotal(),
                searchType,
                executionTime
            );
        }

        return ResponseEntity.ok(response);
    }

    /**
     * API: 搜索建议（自动补全）
     */
    @GetMapping("/api/suggestions")
    @ResponseBody
    public ResponseEntity<List<String>> getSuggestions(
            @RequestParam String q,
            @RequestParam(defaultValue = "10") Integer size) {

        logger.debug("获取搜索建议: q={}", q);
        List<String> suggestions = keywordSearchService.getSuggestions(q, size);
        return ResponseEntity.ok(suggestions);
    }

    /**
     * API: 拼写纠错
     */
    @GetMapping("/api/spell-check")
    @ResponseBody
    public ResponseEntity<List<String>> getSpellSuggestions(@RequestParam String q) {
        logger.debug("拼写检查: q={}", q);
        List<String> suggestions = analyticsService.getSpellSuggestions(q);
        return ResponseEntity.ok(suggestions);
    }

    /**
     * API: 热门搜索
     */
    @GetMapping("/api/hot")
    @ResponseBody
    public ResponseEntity<List<String>> getHotSearches(
            @RequestParam(defaultValue = "10") Integer size,
            @RequestParam(defaultValue = "7") Integer days) {

        logger.debug("获取热门搜索: size={}, days={}", size, days);
        List<String> hotSearches = analyticsService.getHotSearches(size, days);
        return ResponseEntity.ok(hotSearches);
    }

    /**
     * API: 相关搜索
     */
    @GetMapping("/api/related")
    @ResponseBody
    public ResponseEntity<List<String>> getRelatedSearches(
            @RequestParam String q,
            @RequestParam(defaultValue = "5") Integer size) {

        logger.debug("获取相关搜索: q={}, size={}", q, size);
        List<String> relatedSearches = analyticsService.getRelatedSearches(q, size);
        return ResponseEntity.ok(relatedSearches);
    }

    /**
     * API: 搜索统计
     */
    @GetMapping("/api/statistics")
    @ResponseBody
    public ResponseEntity<Map<String, Object>> getStatistics() {
        logger.debug("获取搜索统计");
        Map<String, Object> stats = analyticsService.getSearchStatistics();
        return ResponseEntity.ok(stats);
    }

    /**
     * API: 搜索趋势
     */
    @GetMapping("/api/trends")
    @ResponseBody
    public ResponseEntity<Map<String, Long>> getSearchTrends(
            @RequestParam(defaultValue = "30") Integer days) {

        logger.debug("获取搜索趋势: days={}", days);
        Map<String, Long> trends = analyticsService.getSearchTrends(days);
        return ResponseEntity.ok(trends);
    }

    /**
     * 管理接口: 同步所有商品
     */
    @PostMapping("/admin/sync-all")
    @ResponseBody
    public ResponseEntity<Map<String, Object>> syncAllProducts() {
        logger.info("管理员触发：同步所有商品");

        try {
            int count = productSyncService.syncAllProducts();

            Map<String, Object> result = new HashMap<>();
            result.put("success", true);
            result.put("synced_count", count);
            result.put("message", "成功同步 " + count + " 个商品");

            return ResponseEntity.ok(result);

        } catch (Exception e) {
            logger.error("同步商品失败", e);

            Map<String, Object> result = new HashMap<>();
            result.put("success", false);
            result.put("message", "同步失败: " + e.getMessage());

            return ResponseEntity.status(500).body(result);
        }
    }

    /**
     * 管理接口: 同步单个商品
     */
    @PostMapping("/admin/sync/{productId}")
    @ResponseBody
    public ResponseEntity<Map<String, Object>> syncProduct(@PathVariable Integer productId) {
        logger.info("管理员触发：同步商品 {}", productId);

        try {
            productSyncService.syncProduct(productId);

            Map<String, Object> result = new HashMap<>();
            result.put("success", true);
            result.put("message", "商品 " + productId + " 同步成功");

            return ResponseEntity.ok(result);

        } catch (Exception e) {
            logger.error("同步商品失败", e);

            Map<String, Object> result = new HashMap<>();
            result.put("success", false);
            result.put("message", "同步失败: " + e.getMessage());

            return ResponseEntity.status(500).body(result);
        }
    }

    /**
     * 管理接口: 清空索引
     */
    @DeleteMapping("/admin/clear-index")
    @ResponseBody
    public ResponseEntity<Map<String, Object>> clearIndex() {
        logger.warn("管理员触发：清空索引");

        try {
            productSyncService.clearIndex();

            Map<String, Object> result = new HashMap<>();
            result.put("success", true);
            result.put("message", "索引已清空");

            return ResponseEntity.ok(result);

        } catch (Exception e) {
            logger.error("清空索引失败", e);

            Map<String, Object> result = new HashMap<>();
            result.put("success", false);
            result.put("message", "清空失败: " + e.getMessage());

            return ResponseEntity.status(500).body(result);
        }
    }
}
