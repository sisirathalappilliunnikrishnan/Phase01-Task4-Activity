
from pathlib import Path
import pandas as pd
import hashlib

# Locate the project and output folder
project_folder = Path(__file__).resolve().parent.parent
output_folder = project_folder / "Activity_11"
output_folder.mkdir(exist_ok=True)

results = []

def add_result(file_name, check_name, status, affected, details):
    results.append({
        "file": file_name,
        "check": check_name,
        "status": status,
        "affected_count": int(affected),
        "details": details
    })

def file_hash(path):
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

# Expected source files
source_files = [
    "logistics_cost_to_serve_analysis_dashboard.xlsx",
    "Warehouse_Inventory_Safety_Stock_Threshold_Alert.pdf",
    "supplier_purchase_order_backlogs.csv",
    "carrier_service_level_agreements.csv"
]

for name in source_files:
    path = project_folder / name
    if path.exists():
        add_result(name, "File availability", "PASS", 0,
                   f"Found; SHA-256: {file_hash(path)}")
    else:
        add_result(name, "File availability", "FAIL", 1,
                   "Expected source file was not found.")

# Load source data
backlog_path = project_folder / source_files[2]
sla_path = project_folder / source_files[3]
excel_path = project_folder / source_files[0]

if not all(p.exists() for p in [backlog_path, sla_path, excel_path]):
    raise FileNotFoundError(
        "One or more required CSV or Excel source files are missing."
    )

po = pd.read_csv(backlog_path)
sla = pd.read_csv(sla_path)
detail = pd.read_excel(excel_path, sheet_name="Detail")
exceptions = pd.read_excel(excel_path, sheet_name="Exceptions")

# Purchase-order checks
po_ref = po["purchase_order_reference_number"].astype("string").str.strip().str.upper()
po_duplicates = po_ref.duplicated().sum()

add_result(source_files[2], "Duplicate purchase-order references",
           "PASS" if po_duplicates == 0 else "FAIL",
           po_duplicates, "Purchase-order references should be unique.")

order_dates = pd.to_datetime(po["order_placement_date"], errors="coerce")
delivery_dates = pd.to_datetime(po["requested_delivery_date"], errors="coerce")

bad_dates = (delivery_dates < order_dates).sum()
unparseable_dates = (order_dates.isna() | delivery_dates.isna()).sum()

add_result(source_files[2], "Requested date before order date",
           "PASS" if bad_dates == 0 else "FAIL",
           bad_dates, "Requested delivery date should not precede order placement.")

add_result(source_files[2], "Missing or unparseable order/delivery dates",
           "PASS" if unparseable_dates == 0 else "WARNING",
           unparseable_dates, "Dates could not be interpreted or are missing.")

# SLA checks
sla_ref = sla["procurement_reference_code"].astype("string").str.strip().str.upper()
sla_duplicates = sla_ref.duplicated().sum()

add_result(source_files[3], "Duplicate SLA procurement references",
           "PASS" if sla_duplicates == 0 else "WARNING",
           sla_duplicates, "Repeated SLA references require investigation.")

po_refs = set(po_ref.dropna().unique())
sla_refs = set(sla_ref.dropna().unique())
unmatched_po = len(po_refs - sla_refs)

add_result(source_files[3], "Purchase orders without an SLA reference",
           "PASS" if unmatched_po == 0 else "WARNING",
           unmatched_po, "Count is based on unique purchase-order references.")

# Detail sheet checks
route_duplicates = detail["route_code"].duplicated().sum()

add_result(source_files[0], "Duplicate Detail route codes",
           "PASS" if route_duplicates == 0 else "FAIL",
           route_duplicates, "Route codes should be unique.")

detail_exception_duplicates = detail["route_exception_id"].duplicated().sum()

add_result(source_files[0], "Repeated Detail exception ID occurrences",
           "PASS" if detail_exception_duplicates == 0 else "WARNING",
           detail_exception_duplicates,
           "Repeated references are flagged; rows are not deleted.")

# Missing driver ratings
missing_detail_ratings = detail["driver_safety_rating"].isna().sum()
missing_exception_ratings = exceptions["driver_safety_rating"].isna().sum()

add_result(source_files[0], "Missing Detail driver safety ratings",
           "PASS" if missing_detail_ratings == 0 else "WARNING",
           missing_detail_ratings, "Missing ratings require source-data review.")

add_result(source_files[0], "Missing Exception driver safety ratings",
           "PASS" if missing_exception_ratings == 0 else "WARNING",
           missing_exception_ratings, "Missing ratings require source-data review.")

# Exceptions sheet duplicate identifiers
exception_id_duplicates = exceptions["route_exception_id"].duplicated().sum()

add_result(source_files[0], "Duplicate Exceptions IDs",
           "PASS" if exception_id_duplicates == 0 else "WARNING",
           exception_id_duplicates, "Duplicate identifiers require review.")

# Exception-to-route link check
detail_routes = set(detail["route_code"].dropna().astype(str))
exception_routes = set(exceptions["route_code"].dropna().astype(str))
unmatched_exception_routes = len(exception_routes - detail_routes)

add_result(source_files[0], "Exception routes missing from Detail",
           "PASS" if unmatched_exception_routes == 0 else "FAIL",
           unmatched_exception_routes,
           "Every exception route should exist in the Detail sheet.")

# Cost reconciliation check
cost_columns = [
    "base_transport_cost_eur",
    "variable_fuel_surcharge_eur",
    "delivery_delay_penalty_eur",
    "administrative_overhead_pct",
    "total_cost_to_serve_eur"
]

cost_data = detail[cost_columns].apply(pd.to_numeric, errors="coerce")
missing_cost_rows = cost_data.isna().any(axis=1).sum()

component_total = (
    cost_data["base_transport_cost_eur"]
    + cost_data["variable_fuel_surcharge_eur"]
    + cost_data["delivery_delay_penalty_eur"]
)

expected_total = component_total * (
    1 + cost_data["administrative_overhead_pct"] / 100
)

valid_cost_rows = cost_data.notna().all(axis=1)
mismatches = (
    (cost_data["total_cost_to_serve_eur"] - expected_total).abs() > 0.02
) & valid_cost_rows

add_result(source_files[0], "Missing cost component values",
           "PASS" if missing_cost_rows == 0 else "WARNING",
           missing_cost_rows, "At least one selected cost field is missing.")

add_result(source_files[0], "Cost formula reconciliation",
           "PASS" if mismatches.sum() == 0 else "WARNING",
           mismatches.sum(),
           "Tests a provisional percentage-overhead formula; source formula is unconfirmed.")

# Save results
results_df = pd.DataFrame(results)
output_file = output_folder / "Phase1_Task4_Activity11_Validation_Results.csv"
results_df.to_csv(output_file, index=False)

print("Validation results saved to:")
print(output_file)
print("\nValidation summary:")
print(results_df["status"].value_counts())
print("\nDetailed results:")
print(results_df.to_string(index=False))
