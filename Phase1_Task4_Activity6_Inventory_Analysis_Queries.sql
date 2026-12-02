
-- Phase 1 Task 4: Inventory and Purchase Order Risk Analysis
-- Database: PostgreSQL
-- Source table: supplier_purchase_order_backlogs

-- 1. Critical and urgent purchase orders requiring review
SELECT
    purchase_order_reference_number,
    supplier_id,
    procurement_category_type,
    current_backlog_status,
    backlog_duration_days,
    line_item_quantity,
    fulfillment_priority_level,
    backlog_resolution_probability
FROM supplier_purchase_order_backlogs
WHERE UPPER(TRIM(is_critical_supply_chain_item)) = 'YES'
  AND UPPER(TRIM(fulfillment_priority_level))
      IN ('CRITICAL', 'HIGH', 'EXPEDITED')
  AND (
      backlog_resolution_probability < 30
      OR backlog_duration_days > 30
  )
ORDER BY backlog_duration_days DESC NULLS LAST;


-- 2. Backlog status summary
SELECT
    current_backlog_status,
    COUNT(*) AS order_count,
    SUM(line_item_quantity) AS total_quantity,
    SUM(total_order_value_eur) AS total_order_value_eur,
    AVG(backlog_duration_days) AS average_backlog_days
FROM supplier_purchase_order_backlogs
GROUP BY current_backlog_status
ORDER BY order_count DESC;


-- 3. Supplier backlog performance
SELECT
    supplier_id,
    COUNT(*) AS outstanding_order_count,
    SUM(line_item_quantity) AS outstanding_quantity,
    SUM(total_order_value_eur) AS outstanding_value_eur,
    AVG(backlog_duration_days) AS average_backlog_days,
    AVG(backlog_resolution_probability) AS average_resolution_probability,
    AVG(supplier_compliance_rating) AS average_compliance_rating
FROM supplier_purchase_order_backlogs
GROUP BY supplier_id
ORDER BY outstanding_order_count DESC;


-- 4. Critical supply exposure by procurement category
SELECT
    procurement_category_type,
    COUNT(*) AS critical_order_count,
    SUM(line_item_quantity) AS critical_quantity,
    SUM(total_order_value_eur) AS critical_order_value_eur
FROM supplier_purchase_order_backlogs
WHERE UPPER(TRIM(is_critical_supply_chain_item)) = 'YES'
GROUP BY procurement_category_type
ORDER BY critical_order_count DESC;


-- 5. Purchase orders with potentially inconsistent dates
SELECT
    purchase_order_reference_number,
    order_placement_date,
    requested_delivery_date,
    current_backlog_status
FROM supplier_purchase_order_backlogs
WHERE requested_delivery_date < order_placement_date;


-- 6. Extreme backlog duration checks
SELECT
    purchase_order_reference_number,
    supplier_id,
    backlog_duration_days,
    current_backlog_status
FROM supplier_purchase_order_backlogs
WHERE backlog_duration_days > 365
ORDER BY backlog_duration_days DESC;


-- 7. Missing order placement dates
SELECT
    COUNT(*) AS missing_order_placement_dates
FROM supplier_purchase_order_backlogs
WHERE order_placement_date IS NULL;


-- 8. Inventory replenishment monitoring
-- Note: This table does not contain stock-on-hand or safety-stock values.
-- Actual stock shortages and reorder quantities cannot be calculated here.
SELECT
    purchase_order_reference_number,
    procurement_category_type,
    line_item_quantity,
    current_backlog_status,
    fulfillment_priority_level,
    is_critical_supply_chain_item
FROM supplier_purchase_order_backlogs
WHERE UPPER(TRIM(is_critical_supply_chain_item)) = 'YES'
ORDER BY
    CASE UPPER(TRIM(fulfillment_priority_level))
        WHEN 'CRITICAL' THEN 1
        WHEN 'HIGH' THEN 2
        WHEN 'EXPEDITED' THEN 3
        ELSE 4
    END,
    backlog_duration_days DESC;
