-- =============================================================
-- 01_schema.sql
-- 用途：四张业务表 + 索引 + 客户 360 视图
-- 设计说明：
--   1. 按业务语义拆分为 客户 / 服务 / 计费 / 流失标签 四张表，主键统一为 customer_id
--   2. 金额使用 DECIMAL 而非 FLOAT，避免浮点误差影响汇总
--   3. 用外键保证引用完整性；用索引支撑高频分组（合同、付款方式、网络、流失标志）
-- =============================================================

USE churn_analytics;

DROP VIEW IF EXISTS v_customer_360;
DROP TABLE IF EXISTS churn_labels;
DROP TABLE IF EXISTS billing;
DROP TABLE IF EXISTS services;
DROP TABLE IF EXISTS customers;

-- ---------- 1. 客户基本信息 ----------
CREATE TABLE customers (
    customer_id        VARCHAR(20)  NOT NULL COMMENT '客户编号（业务主键）',
    gender             VARCHAR(10)  NOT NULL COMMENT '性别 Female/Male',
    senior_citizen     TINYINT      NOT NULL COMMENT '是否老年客户 1/0',
    senior_label       VARCHAR(5)   NOT NULL COMMENT '老年客户 Yes/No',
    partner            VARCHAR(5)   NOT NULL COMMENT '是否有伴侣',
    dependents         VARCHAR(5)   NOT NULL COMMENT '是否有家属',
    tenure             SMALLINT     NOT NULL COMMENT '在网月数 0-72',
    tenure_bucket      VARCHAR(20)  NOT NULL COMMENT '在网时长分箱',
    created_at         TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '入库时间',
    PRIMARY KEY (customer_id),
    KEY idx_tenure (tenure),
    KEY idx_tenure_bucket (tenure_bucket),
    CONSTRAINT chk_tenure CHECK (tenure BETWEEN 0 AND 72)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客户基本信息表';

-- ---------- 2. 客户服务订阅 ----------
CREATE TABLE services (
    customer_id        VARCHAR(20)  NOT NULL,
    phone_service      VARCHAR(5)   NOT NULL,
    multiple_lines     VARCHAR(25)  NOT NULL COMMENT '含 No phone service 三态',
    internet_service   VARCHAR(20)  NOT NULL COMMENT 'DSL / Fiber optic / No',
    has_internet       TINYINT      NOT NULL COMMENT '是否有网络服务 1/0',
    online_security    VARCHAR(25)  NOT NULL COMMENT '含 No internet service 三态',
    online_backup      VARCHAR(25)  NOT NULL,
    device_protection  VARCHAR(25)  NOT NULL,
    tech_support       VARCHAR(25)  NOT NULL,
    streaming_tv       VARCHAR(25)  NOT NULL,
    streaming_movies   VARCHAR(25)  NOT NULL,
    service_count      TINYINT      NOT NULL COMMENT '已开通服务项数（0-8）',
    PRIMARY KEY (customer_id),
    KEY idx_internet (internet_service),
    KEY idx_service_count (service_count),
    CONSTRAINT fk_services_customer FOREIGN KEY (customer_id)
        REFERENCES customers (customer_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客户服务订阅表';

-- ---------- 3. 合约与计费 ----------
CREATE TABLE billing (
    customer_id        VARCHAR(20)   NOT NULL,
    contract           VARCHAR(20)   NOT NULL COMMENT 'Month-to-month / One year / Two year',
    contract_months    SMALLINT      NOT NULL COMMENT '合同期月数 1/12/24',
    paperless_billing  VARCHAR(5)    NOT NULL,
    payment_method     VARCHAR(30)   NOT NULL,
    monthly_charges    DECIMAL(10,2) NOT NULL COMMENT '当前月费',
    total_charges      DECIMAL(12,2) NOT NULL COMMENT '历史累计费用',
    avg_monthly_value  DECIMAL(10,4) NOT NULL COMMENT '累计费用/在网月数',
    PRIMARY KEY (customer_id),
    KEY idx_contract (contract),
    KEY idx_payment (payment_method),
    KEY idx_monthly (monthly_charges),
    KEY idx_total (total_charges),
    CONSTRAINT fk_billing_customer FOREIGN KEY (customer_id)
        REFERENCES customers (customer_id) ON DELETE CASCADE,
    CONSTRAINT chk_monthly_positive CHECK (monthly_charges > 0),
    CONSTRAINT chk_total_non_negative CHECK (total_charges >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='合约与计费表';

-- ---------- 4. 流失标签 ----------
CREATE TABLE churn_labels (
    customer_id        VARCHAR(20) NOT NULL,
    churn_status       VARCHAR(3)  NOT NULL COMMENT '流失原值 Yes/No',
    churn_flag         TINYINT     NOT NULL COMMENT '1=流失 0=留存',
    is_new_customer    TINYINT     NOT NULL COMMENT '是否本月新入网',
    labeled_at         TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (customer_id),
    KEY idx_churn_flag (churn_flag),
    KEY idx_new_customer (is_new_customer),
    CONSTRAINT fk_churn_customer FOREIGN KEY (customer_id)
        REFERENCES customers (customer_id) ON DELETE CASCADE,
    CONSTRAINT chk_churn_flag CHECK (churn_flag IN (0, 1)),
    CONSTRAINT chk_churn_status CHECK (churn_status IN ('Yes','No'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客户流失标签表';

-- ---------- 5. 客户 360 视图（供 SQL 分析与 BI 直接使用） ----------
CREATE VIEW v_customer_360 AS
SELECT
    c.customer_id,
    c.gender,
    c.senior_citizen,
    c.senior_label,
    c.partner,
    c.dependents,
    c.tenure,
    c.tenure_bucket,
    s.phone_service,
    s.multiple_lines,
    s.internet_service,
    s.has_internet,
    s.online_security,
    s.online_backup,
    s.device_protection,
    s.tech_support,
    s.streaming_tv,
    s.streaming_movies,
    s.service_count,
    b.contract,
    b.contract_months,
    b.paperless_billing,
    b.payment_method,
    b.monthly_charges,
    b.total_charges,
    b.avg_monthly_value,
    l.churn_status,
    l.churn_flag,
    l.is_new_customer,
    CASE
        WHEN b.total_charges >= 4000 THEN '高价值'
        WHEN b.total_charges >= 1500 THEN '中价值'
        ELSE '低价值'
    END AS value_segment
FROM customers c
JOIN services s      ON s.customer_id = c.customer_id
JOIN billing  b      ON b.customer_id = c.customer_id
JOIN churn_labels l  ON l.customer_id = c.customer_id;
