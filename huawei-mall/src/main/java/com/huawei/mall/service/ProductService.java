package com.huawei.mall.service;

import com.huawei.mall.entity.Product;
import com.huawei.mall.entity.ProductDetail;
import com.huawei.mall.entity.Review;
import com.huawei.mall.entity.QA;
import com.huawei.mall.repository.ProductRepository;
import com.huawei.mall.repository.ProductDetailRepository;
import com.huawei.mall.repository.ReviewRepository;
import com.huawei.mall.repository.QARepository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

@Service
public class ProductService {

    @Autowired
    private ProductRepository productRepository;

    @Autowired
    private ProductDetailRepository productDetailRepository;

    @Autowired
    private ReviewRepository reviewRepository;

    @Autowired
    private QARepository qaRepository;

    /**
     * Get products by category with limit
     */
    public List<Product> getProductsByCategory(String category, int limit) {
        Pageable pageable = PageRequest.of(0, limit, Sort.by("salesCount").descending());
        return productRepository.findByCategory(category, pageable).getContent();
    }

    /**
     * Get products for home page (all categories)
     */
    public Map<String, List<Product>> getProductsForHomePage() {
        Map<String, List<Product>> categoryProducts = new HashMap<>();

        // Define categories to display on home page
        String[] categories = {"手机", "平板", "手表", "耳机", "笔记本", "路由器", "智慧屏", "配件"};

        for (String category : categories) {
            List<Product> products = getProductsByCategory(category, 10);
            if (!products.isEmpty()) {
                categoryProducts.put(category, products);
            }
        }

        return categoryProducts;
    }

    /**
     * Get all products
     */
    public List<Product> getAllProducts() {
        return productRepository.findAll();
    }

    /**
     * Get product by ID
     */
    public Product getProductById(Integer productId) {
        return productRepository.findById(productId).orElse(null);
    }

    /**
     * Get product detail by product ID
     */
    public Optional<ProductDetail> getProductDetail(Integer productId) {
        return productDetailRepository.findByProductId(productId);
    }

    /**
     * Get reviews by product ID
     */
    public List<Review> getReviewsByProductId(Integer productId) {
        Pageable pageable = PageRequest.of(0, 20, Sort.by("createdAt").descending());
        return reviewRepository.findByProductId(productId, pageable).getContent();
    }

    /**
     * Get QA by product ID
     */
    public List<QA> getQAByProductId(Integer productId) {
        Pageable pageable = PageRequest.of(0, 10, Sort.by("helpfulCount").descending());
        return qaRepository.findByProductId(productId, pageable).getContent();
    }

    /**
     * Get review count by product ID
     */
    public long getReviewCount(Integer productId) {
        return reviewRepository.countByProductId(productId);
    }

    /**
     * Get QA count by product ID
     */
    public long getQACount(Integer productId) {
        return qaRepository.countByProductId(productId);
    }
}
