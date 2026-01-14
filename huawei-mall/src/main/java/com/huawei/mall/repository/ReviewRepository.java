package com.huawei.mall.repository;

import com.huawei.mall.entity.Review;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
public interface ReviewRepository extends JpaRepository<Review, Integer> {

    /**
     * Find reviews by product ID
     */
    List<Review> findByProductId(Integer productId);

    /**
     * Find reviews by product ID with pagination
     */
    Page<Review> findByProductId(Integer productId, Pageable pageable);

    /**
     * Count reviews by product ID
     */
    long countByProductId(Integer productId);
}
