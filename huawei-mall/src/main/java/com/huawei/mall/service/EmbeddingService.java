package com.huawei.mall.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * BGE Embedding 客户端服务
 * 与 Python FastAPI 服务通信，获取文本向量
 */
@Service
public class EmbeddingService {

    private static final Logger logger = LoggerFactory.getLogger(EmbeddingService.class);

    @Value("${embedding.service.url}")
    private String embeddingServiceUrl;

    @Value("${embedding.service.timeout}")
    private int timeout;

    private final ObjectMapper objectMapper = new ObjectMapper();
    private final HttpClient httpClient = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(30))
            .build();

    /**
     * 批量获取文本向量
     *
     * @param texts      文本列表
     * @param normalize  是否归一化
     * @return 向量列表
     */
    public List<List<Float>> getEmbeddings(List<String> texts, boolean normalize) {
        try {
            // 构建请求体
            Map<String, Object> requestBody = new HashMap<>();
            requestBody.put("texts", texts);
            requestBody.put("normalize", normalize);

            String jsonBody = objectMapper.writeValueAsString(requestBody);

            // 发送 HTTP 请求
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(embeddingServiceUrl + "/embed"))
                    .header("Content-Type", "application/json")
                    .timeout(Duration.ofMillis(timeout))
                    .POST(HttpRequest.BodyPublishers.ofString(jsonBody))
                    .build();

            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());

            if (response.statusCode() == 200) {
                JsonNode root = objectMapper.readTree(response.body());
                JsonNode embeddingsNode = root.get("embeddings");

                List<List<Float>> embeddings = new ArrayList<>();
                for (JsonNode embeddingNode : embeddingsNode) {
                    List<Float> embedding = new ArrayList<>();
                    for (JsonNode value : embeddingNode) {
                        embedding.add(value.floatValue());
                    }
                    embeddings.add(embedding);
                }

                logger.debug("成功获取 {} 个文本的向量，维度: {}", texts.size(), embeddings.get(0).size());
                return embeddings;
            } else {
                logger.error("Embedding 服务返回错误: {}", response.body());
                throw new RuntimeException("Failed to get embeddings: " + response.body());
            }

        } catch (Exception e) {
            logger.error("调用 Embedding 服务失败", e);
            throw new RuntimeException("Failed to call embedding service", e);
        }
    }

    /**
     * 获取单个文本的向量
     *
     * @param text 文本
     * @return 向量
     */
    public List<Float> getEmbedding(String text) {
        List<String> texts = new ArrayList<>();
        texts.add(text);
        List<List<Float>> embeddings = getEmbeddings(texts, true);
        return embeddings.isEmpty() ? new ArrayList<>() : embeddings.get(0);
    }

    /**
     * 获取查询文本的向量（带查询前缀优化）
     *
     * @param queryText 查询文本
     * @return 向量
     */
    public List<Float> getQueryEmbedding(String queryText) {
        try {
            // 发送 HTTP 请求
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(embeddingServiceUrl + "/embed/query?text=" +
                         java.net.URLEncoder.encode(queryText, "UTF-8")))
                    .header("Content-Type", "application/json")
                    .timeout(Duration.ofMillis(timeout))
                    .POST(HttpRequest.BodyPublishers.noBody())
                    .build();

            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());

            if (response.statusCode() == 200) {
                JsonNode root = objectMapper.readTree(response.body());
                JsonNode embeddingNode = root.get("embedding");

                List<Float> embedding = new ArrayList<>();
                for (JsonNode value : embeddingNode) {
                    embedding.add(value.floatValue());
                }

                logger.debug("成功获取查询文本向量，维度: {}", embedding.size());
                return embedding;
            } else {
                logger.error("Embedding 服务返回错误: {}", response.body());
                throw new RuntimeException("Failed to get query embedding: " + response.body());
            }

        } catch (Exception e) {
            logger.error("调用 Embedding 服务失败", e);
            throw new RuntimeException("Failed to call embedding service", e);
        }
    }

    /**
     * 检查 Embedding 服务健康状态
     *
     * @return 是否健康
     */
    public boolean healthCheck() {
        try {
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(embeddingServiceUrl + "/"))
                    .timeout(Duration.ofSeconds(5))
                    .GET()
                    .build();

            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());

            boolean healthy = response.statusCode() == 200;
            if (healthy) {
                logger.info("Embedding 服务健康检查通过");
            } else {
                logger.warn("Embedding 服务健康检查失败: {}", response.statusCode());
            }
            return healthy;

        } catch (Exception e) {
            logger.error("Embedding 服务健康检查异常", e);
            return false;
        }
    }
}
