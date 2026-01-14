package com.huawei.mall.controller;

import com.huawei.mall.entity.Product;
import com.huawei.mall.entity.ProductDetail;
import com.huawei.mall.entity.Review;
import com.huawei.mall.entity.QA;
import com.huawei.mall.service.ProductService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;

import java.util.List;
import java.util.Optional;

@Controller
@RequestMapping("/product")
public class ProductController {

    @Autowired
    private ProductService productService;

    /**
     * Product detail page
     */
    @GetMapping("/{productId}")
    public String productDetail(@PathVariable Integer productId, Model model) {
        // Get product
        Product product = productService.getProductById(productId);
        if (product == null) {
            return "error/404";
        }

        // Get product detail
        Optional<ProductDetail> detailOpt = productService.getProductDetail(productId);

        // Get reviews
        List<Review> reviews = productService.getReviewsByProductId(productId);
        long reviewCount = productService.getReviewCount(productId);

        // Get QA
        List<QA> qaList = productService.getQAByProductId(productId);
        long qaCount = productService.getQACount(productId);

        // Add to model
        model.addAttribute("product", product);
        model.addAttribute("productDetail", detailOpt.orElse(null));
        model.addAttribute("reviews", reviews);
        model.addAttribute("reviewCount", reviewCount);
        model.addAttribute("qaList", qaList);
        model.addAttribute("qaCount", qaCount);

        return "product-detail";
    }
}
