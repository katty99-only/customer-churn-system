-- =============================================================
-- 02_customer_analysis.sql  —— 客户结构 / 收入贡献分析
-- 每个查询以 "-- @query: 名称" 开头，由 scripts/run_sql_analysis.py 自动执行并保存结果
-- =============================================================

-- @query: 01_客户总数与基础结构
SELECT
    COUNT(*)                                                   AS 客户总数,
    SUM(CASE WHEN gender = 'Male' THEN 1 ELSE 0 END)           AS 男性客户,
    SUM(CASE WHEN gender = 'Female' THEN 1 ELSE 0 END)         AS 女性客户,
    SUM(senior_citizen)                                        AS 老年客户,
    ROUND(AVG(tenure), 2)                                      AS 平均在网月数,
    ROUND(AVG(b.monthly_charges), 2)                           AS 平均月费,
    ROUND(SUM(b.total_charges), 2)                             AS 累计费用总额,
    ROUND(SUM(b.monthly_charges), 2)                           AS 当前月费总额
FROM customers c
JOIN billing b ON b.customer_id = c.customer_id;


-- @query: 02_合同类型客户结构
SELECT
    b.contract                                     AS 合同类型,
    b.contract_months                              AS 合同月数,
    COUNT(*)                                       AS 客户数,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM billing), 2) AS 客户占比,
    ROUND(AVG(c.tenure), 1)                        AS 平均在网月数,
    ROUND(AVG(b.monthly_charges), 2)               AS 平均月费,
    ROUND(SUM(b.total_charges), 2)                 AS 累计费用合计
FROM billing b
JOIN customers c ON c.customer_id = b.customer_id
GROUP BY b.contract, b.contract_months
ORDER BY b.contract_months;


-- @query: 03_付款方式客户结构
SELECT
    payment_method                                 AS 付款方式,
    COUNT(*)                                       AS 客户数,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM billing), 2) AS 客户占比,
    ROUND(AVG(monthly_charges), 2)                 AS 平均月费,
    ROUND(SUM(total_charges), 2)                   AS 累计费用合计
FROM billing
GROUP BY payment_method
ORDER BY 客户数 DESC;


-- @query: 04_在网时长分布
SELECT
    c.tenure_bucket                                AS 在网时长,
    COUNT(*)                                       AS 客户数,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM customers), 2) AS 客户占比,
    ROUND(AVG(b.monthly_charges), 2)               AS 平均月费,
    ROUND(SUM(b.total_charges), 2)                 AS 累计费用合计
FROM customers c
JOIN billing b ON b.customer_id = c.customer_id
GROUP BY c.tenure_bucket
ORDER BY MIN(c.tenure);


-- @query: 05_月费价格带分布
SELECT
    CASE
        WHEN monthly_charges < 35  THEN 'A-低档(<35)'
        WHEN monthly_charges < 70  THEN 'B-中低档(35-70)'
        WHEN monthly_charges < 90  THEN 'C-中高档(70-90)'
        ELSE 'D-高档(>=90)'
    END                                            AS 月费区间,
    COUNT(*)                                       AS 客户数,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM billing), 2) AS 客户占比,
    ROUND(AVG(monthly_charges), 2)                 AS 平均月费,
    ROUND(SUM(monthly_charges), 2)                 AS 月费合计
FROM billing
GROUP BY 月费区间
ORDER BY 月费区间;


-- @query: 06_服务渗透率
SELECT 'PhoneService'    AS 服务项, ROUND(AVG(phone_service = 'Yes') * 100, 2)     AS 渗透率百分比 FROM services
UNION ALL SELECT 'MultipleLines',   ROUND(AVG(multiple_lines = 'Yes') * 100, 2)    FROM services
UNION ALL SELECT 'InternetService', ROUND(AVG(has_internet = 1) * 100, 2)          FROM services
UNION ALL SELECT 'OnlineSecurity',  ROUND(AVG(online_security = 'Yes') * 100, 2)   FROM services
UNION ALL SELECT 'OnlineBackup',    ROUND(AVG(online_backup = 'Yes') * 100, 2)     FROM services
UNION ALL SELECT 'DeviceProtection',ROUND(AVG(device_protection = 'Yes') * 100, 2) FROM services
UNION ALL SELECT 'TechSupport',     ROUND(AVG(tech_support = 'Yes') * 100, 2)      FROM services
UNION ALL SELECT 'StreamingTV',     ROUND(AVG(streaming_tv = 'Yes') * 100, 2)      FROM services
UNION ALL SELECT 'StreamingMovies', ROUND(AVG(streaming_movies = 'Yes') * 100, 2)  FROM services
ORDER BY 渗透率百分比 DESC;


-- @query: 07_收入贡献_按合同类型
SELECT
    b.contract                                     AS 合同类型,
    ROUND(SUM(b.total_charges), 2)                 AS 累计费用,
    ROUND(SUM(b.total_charges) * 100.0 / (SELECT SUM(total_charges) FROM billing), 2) AS 收入占比,
    ROUND(SUM(b.total_charges) / COUNT(*), 2)      AS 单客平均贡献
FROM billing b
GROUP BY b.contract
ORDER BY 累计费用 DESC;


-- @query: 08_收入贡献_按客户价值分层
SELECT
    CASE
        WHEN total_charges >= 4000 THEN 'A-高价值(>=4000)'
        WHEN total_charges >= 1500 THEN 'B-中价值(1500-4000)'
        ELSE 'C-低价值(<1500)'
    END                                            AS 价值分层,
    COUNT(*)                                       AS 客户数,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM billing), 2) AS 客户占比,
    ROUND(SUM(total_charges), 2)                   AS 累计费用,
    ROUND(SUM(total_charges) * 100.0 / (SELECT SUM(total_charges) FROM billing), 2) AS 收入占比,
    ROUND(AVG(monthly_charges), 2)                 AS 平均月费,
    ROUND(AVG(avg_monthly_value), 2)               AS 平均历史月均付费
FROM billing
GROUP BY 价值分层
ORDER BY 价值分层;


-- @query: 09_高价值客户画像
SELECT
    b.contract                                     AS 合同类型,
    s.internet_service                             AS 网络类型,
    COUNT(*)                                       AS 高价值客户数,
    ROUND(AVG(c.tenure), 1)                        AS 平均在网月数,
    ROUND(AVG(b.monthly_charges), 2)               AS 平均月费,
    ROUND(AVG(s.service_count), 2)                 AS 平均服务数
FROM billing b
JOIN customers c ON c.customer_id = b.customer_id
JOIN services  s ON s.customer_id = b.customer_id
WHERE b.total_charges >= 4000
GROUP BY b.contract, s.internet_service
ORDER BY 高价值客户数 DESC
LIMIT 12;


-- @query: 10_收入集中度_Top20客户贡献
WITH ranked AS (
    SELECT
        customer_id,
        total_charges,
        NTILE(5) OVER (ORDER BY total_charges DESC) AS 五分位
    FROM billing
)
SELECT
    CASE 五分位
        WHEN 1 THEN 'Top 20 分位（最高）'
        WHEN 2 THEN '20-40%'
        WHEN 3 THEN '40-60%'
        WHEN 4 THEN '60-80%'
        ELSE 'Bottom 20 分位（最低）'
    END                                            AS 客户分层,
    COUNT(*)                                       AS 客户数,
    ROUND(SUM(total_charges), 2)                   AS 累计费用,
    ROUND(SUM(total_charges) * 100.0 / (SELECT SUM(total_charges) FROM billing), 2) AS 收入占比
FROM ranked
GROUP BY 五分位
ORDER BY 五分位;


-- @query: 11_ARPU_按网络类型与服务数
SELECT
    s.internet_service                             AS 网络类型,
    s.service_count                                AS 服务数,
    COUNT(*)                                       AS 客户数,
    ROUND(AVG(b.monthly_charges), 2)               AS 平均月费,
    ROUND(AVG(b.total_charges), 2)                 AS 平均累计费用
FROM services s
JOIN billing b ON b.customer_id = s.customer_id
GROUP BY s.internet_service, s.service_count
HAVING COUNT(*) >= 20
ORDER BY s.internet_service, s.service_count;
