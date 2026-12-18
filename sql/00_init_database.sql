-- =============================================================
-- 00_init_database.sql
-- 用途：创建分析库、专用账号、字符集设置
-- 执行：mysql -u root -P 3307 -h 127.0.0.1 --protocol=TCP < sql/00_init_database.sql
-- 说明：密码仅用于本地演示环境，生产环境必须改为强密码并从配置读取
-- =============================================================

CREATE DATABASE IF NOT EXISTS churn_analytics
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_general_ci;

-- 应用专用账号（避免业务代码直接用 root）
CREATE USER IF NOT EXISTS 'churn_app'@'127.0.0.1' IDENTIFIED BY 'Churn@2026';
CREATE USER IF NOT EXISTS 'churn_app'@'localhost' IDENTIFIED BY 'Churn@2026';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, CREATE VIEW, SHOW VIEW
    ON churn_analytics.* TO 'churn_app'@'127.0.0.1';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, CREATE VIEW, SHOW VIEW
    ON churn_analytics.* TO 'churn_app'@'localhost';

FLUSH PRIVILEGES;
