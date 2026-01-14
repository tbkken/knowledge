package com.huawei.mall.repository;

import com.huawei.mall.entity.QA;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
public interface QARepository extends JpaRepository<QA, Integer> {

    /**
     * Find QA by product ID
     */
    List<QA> findByProductId(Integer productId);

    /**
     * Find QA by product ID with pagination
     */
    Page<QA> findByProductId(Integer productId, Pageable pageable);

    /**
     * Count QA by product ID
     */
    long countByProductId(Integer productId);
}
