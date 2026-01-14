package com.huawei.mall.repository;

import com.huawei.mall.entity.ProductDetail;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.Optional;

@Repository
public interface ProductDetailRepository extends JpaRepository<ProductDetail, Integer> {

    /**
     * Find product detail by product ID
     */
    Optional<ProductDetail> findByProductId(Integer productId);
}
