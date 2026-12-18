-- =============================================================
-- 04_powerbi_views.sql
-- Power BI 专用语义层：把宽表整理成「一张事实 + 四张维度」的星型结构，
-- BI 端只做拖拽，不再二次计算口径。
--
-- 与 v_customer_360 的区别：
--   1. 维度表带排序键（sort_key），避免 BI 里按字母排序导致"0-6月"排在"49-72月"后面；
--   2. 事实表显式给出流失标记与月费，度量口径全部集中到 DAX，不在这里做聚合；
--   3. 额外提供 bi_kpi_overview 单行视图，方便做卡片图与验收对账。
--
-- 执行：python -m src.data.init_database --file sql/04_powerbi_views.sql
-- =============================================================

USE churn_analytics;

-- ---------- 维度：合同类型 ----------
CREATE OR REPLACE VIEW bi_dim_contract AS
SELECT
    contract                                   AS contract_type,
    contract_months                            AS sort_key,
    CASE contract
        WHEN 'Month-to-month' THEN '月付'
        WHEN 'One year'       THEN '一年合约'
        WHEN 'Two year'       THEN '两年合约'
        ELSE contract
    END                                        AS contract_label
FROM (SELECT DISTINCT contract, contract_months FROM billing) t;

-- ---------- 维度：网络服务 ----------
CREATE OR REPLACE VIEW bi_dim_internet AS
SELECT
    internet_service                           AS internet_type,
    CASE internet_service
        WHEN 'Fiber optic' THEN 1
        WHEN 'DSL'         THEN 2
        ELSE 3
    END                                        AS sort_key,
    CASE internet_service
        WHEN 'Fiber optic' THEN '光纤'
        WHEN 'DSL'         THEN 'DSL'
        ELSE '无网络服务'
    END                                        AS internet_label
FROM (SELECT DISTINCT internet_service FROM services) t;

-- ---------- 维度：付款方式 ----------
CREATE OR REPLACE VIEW bi_dim_payment AS
SELECT
    payment_method                             AS payment_type,
    CASE WHEN payment_method LIKE '%automatic%' THEN 1 ELSE 2 END AS sort_key,
    CASE payment_method
        WHEN 'Electronic check'        THEN '电子支票'
        WHEN 'Mailed check'            THEN '邮寄支票'
        WHEN 'Bank transfer (automatic)' THEN '银行转账（自动）'
        WHEN 'Credit card (automatic)'  THEN '信用卡（自动）'
        ELSE payment_method
    END                                        AS payment_label
FROM (SELECT DISTINCT payment_method FROM billing) t;

-- ---------- 维度：在网时长区间 ----------
CREATE OR REPLACE VIEW bi_dim_tenure AS
SELECT
    tenure_bucket                              AS tenure_range,
    CASE tenure_bucket
        WHEN '0-6'   THEN 1
        WHEN '7-12'  THEN 2
        WHEN '13-24' THEN 3
        WHEN '25-36' THEN 4
        WHEN '37-48' THEN 5
        WHEN '49-72' THEN 6
        ELSE 9
    END                                        AS sort_key
FROM (SELECT DISTINCT tenure_bucket FROM customers) t;

-- ---------- 事实：客户粒度 ----------
CREATE OR REPLACE VIEW bi_fact_customer AS
SELECT
    c.customer_id                              AS customer_id,
    c.gender                                   AS gender,
    c.senior_label                             AS senior_label,
    c.partner                                  AS partner,
    c.dependents                               AS dependents,
    c.tenure                                   AS tenure,
    c.tenure_bucket                            AS tenure_range,
    s.internet_service                         AS internet_type,
    s.service_count                            AS service_count,
    b.contract                                 AS contract_type,
    b.payment_method                           AS payment_type,
    b.paperless_billing                        AS paperless_billing,
    b.monthly_charges                          AS monthly_charges,
    b.total_charges                            AS total_charges,
    b.avg_monthly_value                        AS avg_monthly_value,
    l.churn_flag                               AS churn_flag,
    CASE WHEN b.total_charges >= 4000 THEN 'A-高价值'
         WHEN b.total_charges >= 1000 THEN 'B-中价值'
         ELSE 'C-低价值'
    END                                        AS value_segment,
    CASE WHEN b.total_charges >= 4000 THEN 1
         WHEN b.total_charges >= 1000 THEN 2
         ELSE 3
    END                                        AS value_sort_key
FROM customers c
JOIN services  s ON s.customer_id = c.customer_id
JOIN billing   b ON b.customer_id = c.customer_id
JOIN churn_labels l ON l.customer_id = c.customer_id;

-- ---------- 单行 KPI：给卡片图与验收对账用 ----------
CREATE OR REPLACE VIEW bi_kpi_overview AS
SELECT
    COUNT(*)                                                AS total_customers,
    SUM(churn_flag)                                         AS churned_customers,
    ROUND(AVG(churn_flag) * 100, 2)                         AS churn_rate_pct,
    ROUND(SUM(monthly_charges), 2)                          AS monthly_revenue,
    ROUND(SUM(CASE WHEN churn_flag = 1 THEN monthly_charges ELSE 0 END), 2) AS churned_monthly_revenue,
    ROUND(AVG(tenure), 2)                                   AS avg_tenure,
    ROUND(AVG(monthly_charges), 2)                          AS arpu,
    ROUND(AVG(total_charges), 2)                            AS avg_ltv
FROM bi_fact_customer;
