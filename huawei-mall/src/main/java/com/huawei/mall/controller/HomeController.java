package com.huawei.mall.controller;

import com.huawei.mall.entity.Product;
import com.huawei.mall.service.ProductService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;

import java.util.List;
import java.util.Map;

@Controller
public class HomeController {

    @Autowired
    private ProductService productService;

    /**
     * Home page
     */
    @GetMapping("/")
    public String home(Model model) {
        // Get products for all categories
        Map<String, List<Product>> categoryProducts = productService.getProductsForHomePage();

        // Add to model
        model.addAttribute("categoryProducts", categoryProducts);

        return "index";
    }
}
