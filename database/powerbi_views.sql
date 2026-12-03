-- DistributorOS Denormalized Views for Power BI Desktop
-- Apply to MySQL database: distributor_os

USE distributor_os;

-- 1. Sales Summary View (Order + Line Item + Product + Retailer + Salesperson)
CREATE OR REPLACE VIEW vw_sales_summary AS
SELECT
    o.order_id,
    o.order_date,
    DATE_FORMAT(o.order_date, '%Y-%m') AS year_month_label,
    o.status AS order_status,
    r.retailer_id,
    r.business_name AS retailer_name,
    u.user_id AS salesperson_id,
    u.name AS salesperson_name,
    p.product_id,
    p.sku,
    p.name AS product_name,
    p.category,
    oi.quantity,
    oi.unit_price,
    oi.subtotal
FROM orders o
INNER JOIN order_items oi ON oi.order_id = o.order_id
INNER JOIN products p ON p.product_id = oi.product_id
INNER JOIN retailers r ON r.retailer_id = o.retailer_id
INNER JOIN users u ON u.user_id = o.salesperson_id;

-- 2. Invoice Aging Report View
CREATE OR REPLACE VIEW vw_aging_report AS
SELECT
    i.invoice_id,
    i.order_id,
    r.retailer_id,
    r.business_name AS retailer_name,
    r.phone AS retailer_phone,
    u.name AS assigned_salesperson_name,
    i.invoice_date,
    i.due_date,
    i.total_amount,
    i.paid_amount,
    (i.total_amount - i.paid_amount) AS outstanding_amount,
    i.payment_status,
    CASE
        WHEN i.payment_status = 'PAID' THEN 0
        WHEN i.due_date < CURDATE() THEN DATEDIFF(CURDATE(), i.due_date)
        ELSE 0
    END AS days_past_due,
    CASE
        WHEN i.payment_status = 'PAID' THEN 'PAID'
        WHEN i.due_date >= CURDATE() THEN 'CURRENT'
        WHEN DATEDIFF(CURDATE(), i.due_date) <= 30 THEN '0-30'
        WHEN DATEDIFF(CURDATE(), i.due_date) <= 60 THEN '31-60'
        WHEN DATEDIFF(CURDATE(), i.due_date) <= 90 THEN '61-90'
        ELSE '90+'
    END AS aging_bucket
FROM invoices i
INNER JOIN retailers r ON r.retailer_id = i.retailer_id
LEFT JOIN users u ON u.user_id = r.assigned_salesperson_id;

-- 3. Retailer Risk Metrics View
CREATE OR REPLACE VIEW vw_retailer_risk_metrics AS
SELECT
    r.retailer_id,
    r.business_name,
    r.credit_limit,
    r.current_balance,
    ROUND(
        CASE
            WHEN r.credit_limit > 0 THEN r.current_balance / r.credit_limit
            ELSE 0
        END,
        4
    ) AS credit_utilization_ratio,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COALESCE(SUM(CASE WHEN i.payment_status <> 'PAID' AND i.due_date < CURDATE() THEN 1 ELSE 0 END), 0) AS overdue_invoice_count,
    ROUND(
        COALESCE(
            AVG(
                CASE
                    WHEN i.payment_status <> 'PAID' AND i.due_date < CURDATE()
                    THEN DATEDIFF(CURDATE(), i.due_date)
                    ELSE 0
                END
            ),
            0
        ),
        1
    ) AS avg_days_past_due
FROM retailers r
LEFT JOIN orders o ON o.retailer_id = r.retailer_id AND o.status <> 'CANCELLED'
LEFT JOIN invoices i ON i.order_id = o.order_id
GROUP BY r.retailer_id, r.business_name, r.credit_limit, r.current_balance;

-- 4. Salesperson KPI View
CREATE OR REPLACE VIEW vw_salesperson_kpi AS
SELECT
    u.user_id AS salesperson_id,
    u.name AS salesperson_name,
    u.email,
    u.is_active,
    COUNT(DISTINCT r.retailer_id) AS assigned_retailers,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COALESCE(SUM(o.total_amount), 0.00) AS total_sales_amount,
    (
        SELECT COALESCE(SUM(p.amount_paid), 0.00)
        FROM payments p
        WHERE p.recorded_by = u.user_id
    ) AS total_payments_collected,
    (
        SELECT COUNT(*)
        FROM sales_activities sa
        WHERE sa.salesperson_id = u.user_id
    ) AS total_visit_activities
FROM users u
LEFT JOIN retailers r ON r.assigned_salesperson_id = u.user_id
LEFT JOIN orders o ON o.salesperson_id = u.user_id AND o.status <> 'CANCELLED'
WHERE u.role = 'SALESPERSON'
GROUP BY u.user_id, u.name, u.email, u.is_active;
