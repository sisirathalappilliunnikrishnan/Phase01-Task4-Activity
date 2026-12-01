
-- PHASE 1 - TASK 4 - ACTIVITY 1
-- PO and SLA Reconciliation Investigation
-- Adapt table names and column names to your database schema.

-- QUERY 1: Identify POs without matching SLA records
SELECT
    po.purchase_order_reference_number,
    po.supplier_id,
    po.current_backlog_status,
    po.total_order_value_eur
FROM supplier_purchase_order_backlogs AS po
LEFT JOIN carrier_service_level_agreements AS sla
    ON TRIM(po.purchase_order_reference_number)
       = TRIM(sla.procurement_reference_code)
WHERE sla.procurement_reference_code IS NULL;


-- QUERY 2: Count PO reference matching coverage
SELECT
    COUNT(DISTINCT po.purchase_order_reference_number)
        AS total_purchase_orders,
    COUNT(DISTINCT CASE
        WHEN sla.procurement_reference_code IS NOT NULL
        THEN po.purchase_order_reference_number
    END) AS matched_purchase_orders,
    COUNT(DISTINCT CASE
        WHEN sla.procurement_reference_code IS NULL
        THEN po.purchase_order_reference_number
    END) AS unmatched_purchase_orders
FROM supplier_purchase_order_backlogs AS po
LEFT JOIN carrier_service_level_agreements AS sla
    ON TRIM(po.purchase_order_reference_number)
       = TRIM(sla.procurement_reference_code);


-- QUERY 3: Count SLA records per PO reference
SELECT
    procurement_reference_code,
    COUNT(*) AS sla_record_count,
    COUNT(DISTINCT carrier_id) AS unique_carrier_count
FROM carrier_service_level_agreements
GROUP BY procurement_reference_code
ORDER BY sla_record_count DESC;


-- QUERY 4: Identify high-priority critical POs without SLA matches
SELECT
    po.purchase_order_reference_number,
    po.supplier_id,
    po.current_backlog_status,
    po.fulfillment_priority_level,
    po.is_critical_supply_chain_item,
    po.total_order_value_eur
FROM supplier_purchase_order_backlogs AS po
LEFT JOIN carrier_service_level_agreements AS sla
    ON TRIM(po.purchase_order_reference_number)
       = TRIM(sla.procurement_reference_code)
WHERE sla.procurement_reference_code IS NULL
  AND UPPER(TRIM(po.fulfillment_priority_level))
      IN ('CRITICAL', 'HIGH')
  AND UPPER(TRIM(po.is_critical_supply_chain_item)) = 'YES'
ORDER BY po.total_order_value_eur DESC;


-- QUERY 5: Identify SLA references appearing more than once
SELECT
    procurement_reference_code,
    COUNT(*) AS record_count
FROM carrier_service_level_agreements
GROUP BY procurement_reference_code
HAVING COUNT(*) > 1
ORDER BY record_count DESC;


-- QUERY 6: Identify SLA transit target breaches
SELECT
    sla_contract_id,
    procurement_reference_code,
    carrier_id,
    agreed_max_transit_days,
    actual_transit_days
FROM carrier_service_level_agreements
WHERE actual_transit_days > agreed_max_transit_days;


-- WMS LOG INVESTIGATION NOTES
-- These checks require the WMS log to be parsed or loaded into a
-- database table named wms_integration_log.
--
-- Search for:
-- Invalid Customs Classification Code
-- Latency spike
-- Inbound API timeout
-- Deadlock detected
-- schema mismatch
-- NORTH-BAY-4
-- manual reconciliation required
