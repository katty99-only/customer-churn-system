-- =============================================================
-- 03_churn_analysis.sql  —— 流失专题分析
-- 每个查询以 "-- @query: 名称" 开头，由 scripts/run_sql_analysis.py 自动执行并保存
-- 说明：本数据集为观测数据（非实验），以下差异只能说明"关联"，不能直接当因果
-- =============================================================

-- @query: 01_整体流失概览
SELECT
    COUNT(*)                                                     AS 客户总数,
    SUM(l.churn_flag)                                            AS 流失客户数,
    COUNT(*) - SUM(l.churn_flag)                                 AS 留存客户数,
    ROUND(SUM(l.churn_flag) * 100.0 / COUNT(*), 2)               AS 流失率百分比,
    ROUND(SUM(CASE WHEN l.churn_flag = 1 THEN b.total_charges ELSE 0 END), 2) AS 流失客户累计费用,
    ROUND(SUM(CASE WHEN l.churn_flag = 1 THEN b.monthly_charges ELSE 0 END), 2) AS 流失客户月费流失额,
    ROUND(SUM(CASE WHEN l.churn_flag = 1 THEN b.monthly_charges ELSE 0 END) * 12, 2) AS 年化收入风险
FROM churn_labels l
JOIN billing b ON b.customer_id = l.customer_id;


-- @query: 02_合同类型流失率
SELECT
    b.contract                                     AS 合同类型,
    COUNT(*)                                       AS 客户数,
    SUM(l.churn_flag)                              AS 流失人数,
    ROUND(SUM(l.churn_flag) * 100.0 / COUNT(*), 2) AS 流失率百分比,
    ROUND(AVG(CASE WHEN l.churn_flag = 1 THEN c.tenure END), 1) AS 流失客户平均在网月数
FROM churn_labels l
JOIN billing b   ON b.customer_id = l.customer_id
JOIN customers c ON c.customer_id = l.customer_id
GROUP BY b.contract
ORDER BY 流失率百分比 DESC;


-- @query: 03_付款方式流失率
SELECT
    b.payment_method                               AS 付款方式,
    COUNT(*)                                       AS 客户数,
    SUM(l.churn_flag)                              AS 流失人数,
    ROUND(SUM(l.churn_flag) * 100.0 / COUNT(*), 2) AS 流失率百分比
FROM churn_labels l
JOIN billing b ON b.customer_id = l.customer_id
GROUP BY b.payment_method
ORDER BY 流失率百分比 DESC;


-- @query: 04_互联网服务流失率
SELECT
    s.internet_service                             AS 网络类型,
    COUNT(*)                                       AS 客户数,
    SUM(l.churn_flag)                              AS 流失人数,
    ROUND(SUM(l.churn_flag) * 100.0 / COUNT(*), 2) AS 流失率百分比,
    ROUND(AVG(b.monthly_charges), 2)               AS 平均月费
FROM churn_labels l
JOIN services s ON s.customer_id = l.customer_id
JOIN billing  b ON b.customer_id = l.customer_id
GROUP BY s.internet_service
ORDER BY 流失率百分比 DESC;


-- @query: 05_在网时长与流失
SELECT
    c.tenure_bucket                                AS 在网时长,
    COUNT(*)                                       AS 客户数,
    SUM(l.churn_flag)                              AS 流失人数,
    ROUND(SUM(l.churn_flag) * 100.0 / COUNT(*), 2) AS 流失率百分比
FROM churn_labels l
JOIN customers c ON c.customer_id = l.customer_id
GROUP BY c.tenure_bucket
ORDER BY MIN(c.tenure);


-- @query: 06_月费区间与流失
SELECT
    CASE
        WHEN b.monthly_charges < 35 THEN 'A-低档(<35)'
        WHEN b.monthly_charges < 70 THEN 'B-中低档(35-70)'
        WHEN b.monthly_charges < 90 THEN 'C-中高档(70-90)'
        ELSE 'D-高档(>=90)'
    END                                            AS 月费区间,
    COUNT(*)                                       AS 客户数,
    SUM(l.churn_flag)                              AS 流失人数,
    ROUND(SUM(l.churn_flag) * 100.0 / COUNT(*), 2) AS 流失率百分比
FROM churn_labels l
JOIN billing b ON b.customer_id = l.customer_id
GROUP BY 月费区间
ORDER BY 月费区间;


-- @query: 07_增值服务与流失
SELECT 'OnlineSecurity'   AS 服务项, online_security   AS 是否开通, COUNT(*) AS 客户数,
       ROUND(AVG(l.churn_flag) * 100, 2) AS 流失率百分比
FROM services s JOIN churn_labels l USING(customer_id) GROUP BY online_security
UNION ALL
SELECT 'TechSupport', tech_support, COUNT(*), ROUND(AVG(l.churn_flag) * 100, 2)
FROM services s JOIN churn_labels l USING(customer_id) GROUP BY tech_support
UNION ALL
SELECT 'OnlineBackup', online_backup, COUNT(*), ROUND(AVG(l.churn_flag) * 100, 2)
FROM services s JOIN churn_labels l USING(customer_id) GROUP BY online_backup
UNION ALL
SELECT 'DeviceProtection', device_protection, COUNT(*), ROUND(AVG(l.churn_flag) * 100, 2)
FROM services s JOIN churn_labels l USING(customer_id) GROUP BY device_protection
UNION ALL
SELECT 'StreamingTV', streaming_tv, COUNT(*), ROUND(AVG(l.churn_flag) * 100, 2)
FROM services s JOIN churn_labels l USING(customer_id) GROUP BY streaming_tv
UNION ALL
SELECT 'StreamingMovies', streaming_movies, COUNT(*), ROUND(AVG(l.churn_flag) * 100, 2)
FROM services s JOIN churn_labels l USING(customer_id) GROUP BY streaming_movies
ORDER BY 服务项, 流失率百分比 DESC;


-- @query: 08_人口属性与账单方式流失率
SELECT 维度, 分组, COUNT(*) AS 客户数, ROUND(AVG(churn_flag) * 100, 2) AS 流失率百分比
FROM (
    SELECT '性别' AS 维度, gender AS 分组, l.churn_flag FROM customers c JOIN churn_labels l USING(customer_id)
    UNION ALL
    SELECT '是否老年', senior_label, l.churn_flag FROM customers c JOIN churn_labels l USING(customer_id)
    UNION ALL
    SELECT '是否有伴侣', partner, l.churn_flag FROM customers c JOIN churn_labels l USING(customer_id)
    UNION ALL
    SELECT '是否有家属', dependents, l.churn_flag FROM customers c JOIN churn_labels l USING(customer_id)
    UNION ALL
    SELECT '电子账单', b.paperless_billing, l.churn_flag FROM billing b JOIN churn_labels l USING(customer_id)
) t
GROUP BY 维度, 分组
ORDER BY 维度, 流失率百分比 DESC;


-- @query: 09_合同类型与网络类型交叉流失率
SELECT
    b.contract                                     AS 合同类型,
    s.internet_service                             AS 网络类型,
    COUNT(*)                                       AS 客户数,
    ROUND(AVG(l.churn_flag) * 100, 2)              AS 流失率百分比
FROM churn_labels l
JOIN billing  b ON b.customer_id = l.customer_id
JOIN services s ON s.customer_id = l.customer_id
GROUP BY b.contract, s.internet_service
ORDER BY 流失率百分比 DESC;


-- @query: 10_服务数与流失
SELECT
    s.service_count                                AS 已开通服务数,
    COUNT(*)                                       AS 客户数,
    SUM(l.churn_flag)                              AS 流失人数,
    ROUND(AVG(l.churn_flag) * 100, 2)              AS 流失率百分比
FROM services s
JOIN churn_labels l ON l.customer_id = s.customer_id
GROUP BY s.service_count
ORDER BY s.service_count;


-- @query: 11_流失客户的收入损失
SELECT
    CASE WHEN l.churn_flag = 1 THEN '已流失' ELSE '留存' END AS 客户状态,
    COUNT(*)                                       AS 客户数,
    ROUND(SUM(b.total_charges), 2)                 AS 历史累计费用,
    ROUND(AVG(b.total_charges), 2)                 AS 人均累计费用,
    ROUND(AVG(b.monthly_charges), 2)               AS 人均月费,
    ROUND(SUM(b.monthly_charges), 2)               AS 月度费用池
FROM churn_labels l
JOIN billing b ON b.customer_id = l.customer_id
GROUP BY l.churn_flag;


-- @query: 12_客户价值分层流失情况
SELECT
    CASE
        WHEN b.total_charges >= 4000 THEN 'A-高价值(>=4000)'
        WHEN b.total_charges >= 1500 THEN 'B-中价值(1500-4000)'
        ELSE 'C-低价值(<1500)'
    END                                            AS 价值分层,
    COUNT(*)                                       AS 客户数,
    SUM(l.churn_flag)                              AS 流失人数,
    ROUND(AVG(l.churn_flag) * 100, 2)              AS 流失率百分比,
    ROUND(SUM(CASE WHEN l.churn_flag = 1 THEN b.monthly_charges ELSE 0 END), 2) AS 流失月费额
FROM churn_labels l
JOIN billing b ON b.customer_id = l.customer_id
GROUP BY 价值分层
ORDER BY 价值分层;


-- @query: 13_风险矩阵_合同类型与在网时长
SELECT
    b.contract                                     AS 合同类型,
    c.tenure_bucket                                AS 在网时长,
    COUNT(*)                                       AS 客户数,
    ROUND(AVG(l.churn_flag) * 100, 2)              AS 流失率百分比
FROM churn_labels l
JOIN billing   b ON b.customer_id = l.customer_id
JOIN customers c ON c.customer_id = l.customer_id
GROUP BY b.contract, c.tenure_bucket
HAVING COUNT(*) >= 30
ORDER BY 流失率百分比 DESC;
