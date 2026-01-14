package com.huawei.mall.service;

import co.elastic.clients.elasticsearch.ElasticsearchClient;
import co.elastic.clients.elasticsearch.core.BulkRequest;
import co.elastic.clients.elasticsearch.core.BulkResponse;
import co.elastic.clients.elasticsearch.core.bulk.BulkResponseItem;
import com.huawei.mall.document.ProductDocument;
import com.huawei.mall.entity.Product;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

/**
 * 商品数据同步服务（MySQL → Elasticsearch）
 */
@Service
public class ProductSyncService {

    private static final Logger logger = LoggerFactory.getLogger(ProductSyncService.class);

    @Autowired
    private ProductService productService;

    @Autowired
    private EmbeddingService embeddingService;

    @Autowired
    private ElasticsearchClient esClient;

    @Value("${elasticsearch.index.product}")
    private String productIndex;

    /**
     * 同步所有商品到 Elasticsearch
     *
     * @return 同步的商品数量
     */
    public int syncAllProducts() {
        logger.info("开始同步所有商品到 Elasticsearch...");

        try {
            // 1. 从 MySQL 获取所有商品
            List<Product> products = productService.getAllProducts();
            logger.info("从 MySQL 读取到 {} 个商品", products.size());

            if (products.isEmpty()) {
                logger.warn("没有商品需要同步");
                return 0;
            }

            // 2. 批量生成向量
            List<String> productNames = new ArrayList<>();
            List<String> descriptions = new ArrayList<>();

            for (Product product : products) {
                productNames.add(product.getProductName());

                // 从 ProductDetail 获取描述
                String description = productService.getProductDetail(product.getProductId())
                    .map(pd -> pd.getDescription() != null ? pd.getDescription() : "")
                    .orElse("");
                descriptions.add(description);
            }

            logger.info("正在生成商品名称向量...");
            List<List<Float>> nameVectors = embeddingService.getEmbeddings(productNames, true);

            logger.info("正在生成商品描述向量...");
            List<List<Float>> descriptionVectors = embeddingService.getEmbeddings(descriptions, true);

            // 3. 转换为 ProductDocument 并索引
            List<ProductDocument> documents = new ArrayList<>();
            for (int i = 0; i < products.size(); i++) {
                Product product = products.get(i);
                String description = descriptions.get(i);
                ProductDocument doc = convertToDocument(product, description);
                doc.setNameVector(nameVectors.get(i));
                doc.setDescriptionVector(descriptionVectors.get(i));
                documents.add(doc);
            }

            // 4. 批量索引到 Elasticsearch
            int indexed = bulkIndexDocuments(documents);
            logger.info("成功同步 {} 个商品到 Elasticsearch", indexed);

            return indexed;

        } catch (Exception e) {
            logger.error("同步商品失败", e);
            throw new RuntimeException("Failed to sync products", e);
        }
    }

    /**
     * 同步单个商品
     *
     * @param productId 商品ID
     */
    public void syncProduct(Integer productId) {
        logger.info("同步商品: {}", productId);

        try {
            Product product = productService.getProductById(productId);
            if (product == null) {
                logger.warn("商品不存在: {}", productId);
                return;
            }

            // 从 ProductDetail 获取描述
            String description = productService.getProductDetail(productId)
                .map(pd -> pd.getDescription() != null ? pd.getDescription() : "")
                .orElse("");

            // 生成向量
            List<Float> nameVector = embeddingService.getEmbedding(product.getProductName());
            List<Float> descriptionVector = embeddingService.getEmbedding(description);

            // 转换为文档
            ProductDocument doc = convertToDocument(product, description);
            doc.setNameVector(nameVector);
            doc.setDescriptionVector(descriptionVector);

            // 索引到 ES
            indexDocument(doc);
            logger.info("商品 {} 同步成功", productId);

        } catch (Exception e) {
            logger.error("同步商品 {} 失败", productId, e);
            throw new RuntimeException("Failed to sync product " + productId, e);
        }
    }

    /**
     * 删除商品索引
     *
     * @param productId 商品ID
     */
    public void deleteProduct(Integer productId) {
        try {
            esClient.delete(d -> d
                .index(productIndex)
                .id(String.valueOf(productId))
            );
            logger.info("删除商品索引: {}", productId);
        } catch (Exception e) {
            logger.error("删除商品索引失败: {}", productId, e);
            throw new RuntimeException("Failed to delete product " + productId, e);
        }
    }

    /**
     * 将 Product 实体转换为 ProductDocument
     */
    private ProductDocument convertToDocument(Product product, String description) {
        ProductDocument doc = new ProductDocument();
        doc.setProductId(product.getProductId());
        doc.setProductName(product.getProductName());
        doc.setCategory(product.getCategory());
        doc.setBrand(product.getBrand());
        doc.setPrice(product.getPrice() != null ? product.getPrice().doubleValue() : 0.0);
        doc.setStock(product.getStock());
        doc.setSalesCount(product.getSalesCount());
        doc.setRating(product.getRating() != null ? product.getRating().floatValue() : 0.0f);
        doc.setDescription(description);
        doc.setCreatedAt(product.getCreatedAt());
        doc.setUpdatedAt(LocalDateTime.now());
        return doc;
    }

    /**
     * 索引单个文档
     */
    private void indexDocument(ProductDocument doc) {
        try {
            esClient.index(i -> i
                .index(productIndex)
                .id(String.valueOf(doc.getProductId()))
                .document(doc)
            );
        } catch (Exception e) {
            logger.error("索引文档失败: {}", doc.getProductId(), e);
            throw new RuntimeException("Failed to index document", e);
        }
    }

    /**
     * 批量索引文档
     *
     * @param documents 文档列表
     * @return 成功索引的数量
     */
    private int bulkIndexDocuments(List<ProductDocument> documents) {
        try {
            BulkRequest.Builder bulkBuilder = new BulkRequest.Builder();

            for (ProductDocument doc : documents) {
                bulkBuilder.operations(op -> op
                    .index(idx -> idx
                        .index(productIndex)
                        .id(String.valueOf(doc.getProductId()))
                        .document(doc)
                    )
                );
            }

            BulkResponse response = esClient.bulk(bulkBuilder.build());

            if (response.errors()) {
                logger.warn("批量索引存在错误:");
                for (BulkResponseItem item : response.items()) {
                    if (item.error() != null) {
                        logger.error("  商品 {} 索引失败: {}", item.id(), item.error().reason());
                    }
                }
            }

            int successCount = 0;
            for (BulkResponseItem item : response.items()) {
                if (item.error() == null) {
                    successCount++;
                }
            }

            return successCount;

        } catch (Exception e) {
            logger.error("批量索引失败", e);
            throw new RuntimeException("Failed to bulk index documents", e);
        }
    }

    /**
     * 清空索引
     */
    public void clearIndex() {
        try {
            esClient.deleteByQuery(d -> d
                .index(productIndex)
                .query(q -> q.matchAll(m -> m))
            );
            logger.info("清空索引: {}", productIndex);
        } catch (Exception e) {
            logger.error("清空索引失败", e);
            throw new RuntimeException("Failed to clear index", e);
        }
    }
}
