# Phase 1 – Task 4: Logistics Operations Project

## Project Overview

This project contains logistics and supply-chain analysis, inventory audit outputs, escalation documentation, carrier integration specifications, operational reports and automated data validation.

## Project Structure

- Activity_6: Inventory audit CSV and SQL queries
- Activity_7: Escalation email template
- Activity_9: Carrier API specification and workflow diagram
- Activity_10: Monthly operational report and management presentation PDFs
- Activity_11: Python integrity validator and validation results CSV
- Activity_12: Repository audit summary
- Input_Files: Empty at the time of audit

## Main Source Files

- logistics_cost_to_serve_analysis_dashboard.xlsx
- supplier_purchase_order_backlogs.csv
- carrier_service_level_agreements.csv
- Warehouse_Inventory_Safety_Stock_Threshold_Alert.pdf
- carrier_api_tracking_event_stream.json
- Carrier_Disruption_Escalation_Management_Guidelines.docx
- WMS_Warehouse_Inventory_Workflow_Architecture.png

## Running the Data Validator

Open a terminal in the project root and run:

python Activity_11/Phase1_Task4_Activity11_Integrity_Validator.py

Required Python packages: pandas and openpyxl.

The validator reads source files from the project root and saves its results in Activity_11.

## Key Operational Findings

- 15,000 logistics route records analysed.
- Total recorded cost to serve: €46.76 million.
- Late delivery rate: 48.45%.
- SLA transit-time breach rate: 45.31%.
- Average supplier backlog: 81.03 days.
- Unique purchase-order to SLA match rate: 62.98%.

## Data Validation Results

- 7 PASS results.
- 9 WARNING results.
- 1 FAIL result.

Important issues include inconsistent purchase-order dates, duplicate SLA references, unmatched purchase orders, repeated exception identifiers, missing driver safety ratings and unresolved cost reconciliation.

The provisional cost formula has not been confirmed. Differences require investigation before being treated as definitive errors.

## Data Limitations

The SKU-level safety-stock CSV was not supplied. SKU-level stock-outs, stock cover, reorder quantities and safety-stock gaps could not be calculated.

The source datasets did not specify a reporting month. The Activity 10 report is therefore presented as an operational status report rather than being assigned an invented month.

## Execution Environment

Analysis and validation were prepared using Python and Jupyter Notebook. The validator uses pandas and openpyxl. PDF reports were created using ReportLab.

## Recommended Next Steps

1. Verify purchase-order date inconsistencies.
2. Resolve duplicate and unmatched SLA references.
3. Investigate cost differences with Finance.
4. Obtain the missing SKU-level safety-stock data.
5. Review carrier performance and supplier backlog priorities.
6. Confirm whether Git version control is required.

## Audit Status

The inspected project deliverables are organised in their respective activity folders. Data-quality findings remain open and require review before the source data can be considered fully reliable.