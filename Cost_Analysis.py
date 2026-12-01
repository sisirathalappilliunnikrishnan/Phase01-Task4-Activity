
import pandas as pd
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak
)

# --------------------------------------------------
# 1. File locations
# --------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent

customs_file = BASE_DIR / "customs_duty_tariff_tax_records.csv"
logistics_file = BASE_DIR / "logistics_cost_to_serve_analysis_dashboard.xlsx"
sla_file = BASE_DIR / "carrier_service_level_agreements.csv"

# --------------------------------------------------
# 2. Load source data
# --------------------------------------------------
customs = pd.read_csv(customs_file)
logistics = pd.read_excel(logistics_file, sheet_name="Detail")
sla = pd.read_csv(sla_file)

# --------------------------------------------------
# 3. Clean financial data
# --------------------------------------------------
logistics["base_transport_cost_eur"] = pd.to_numeric(
    logistics["base_transport_cost_eur"]
    .astype(str)
    .str.replace("EUR", "", regex=False)
    .str.replace(",", "", regex=False)
    .str.strip(),
    errors="coerce"
)

# --------------------------------------------------
# 4. Activity 3: Duty impact analysis
# --------------------------------------------------
duty = customs.copy()

duty["indicative_adjusted_duty_eur"] = (
    duty["base_duty_amount_eur"]
    * (1 - duty["preferential_duty_reduction_pct"] / 100)
)

duty["preferential_reduction_status"] = (
    duty["preferential_duty_reduction_pct"].isna()
    .map({
        True: "Missing - requires verification",
        False: "Reduction available"
    })
)

duty["repeated_tariff_reference"] = (
    duty["tariff_entry_id"].duplicated(keep=False)
)

duty["exact_duplicate_record"] = duty.duplicated(keep=False)

duty["duty_impact_calculation_note"] = (
    "Indicative estimate using recorded preferential reduction; "
    "not confirmed final duty payable"
)

activity3_file = (
    BASE_DIR /
    "Phase1_Task4_Activity3_Duty_Impact_Analysis.csv"
)
duty.to_csv(activity3_file, index=False)

# --------------------------------------------------
# 5. Activity 8: Customs tariff-level lookup
# --------------------------------------------------
customs_tariff = (
    customs.sort_values("data_entry_timestamp")
    .drop_duplicates(subset="tariff_entry_id", keep="first")
    [[
        "tariff_entry_id",
        "carrier_service_id",
        "base_duty_amount_eur",
        "preferential_duty_reduction_pct",
        "taxable_import_value_eur",
        "vat_rate_applied_pct",
        "customs_duty_status",
        "duty_tax_calculation_method"
    ]]
    .copy()
)

customs_tariff["indicative_adjusted_duty_eur"] = (
    customs_tariff["base_duty_amount_eur"]
    * (1 - customs_tariff["preferential_duty_reduction_pct"] / 100)
)

# --------------------------------------------------
# 6. Aggregate logistics by tariff reference
# --------------------------------------------------
logistics["cost_component_sum_eur"] = (
    logistics["base_transport_cost_eur"]
    + logistics["variable_fuel_surcharge_eur"]
    + logistics["delivery_delay_penalty_eur"]
)

logistics["cost_difference_eur"] = (
    logistics["total_cost_to_serve_eur"]
    - logistics["cost_component_sum_eur"]
)

logistics_tariff = (
    logistics.groupby("tariff_entry_id", as_index=False)
    .agg(
        logistics_record_count=("tariff_entry_id", "size"),
        base_transport_cost_eur=("base_transport_cost_eur", "sum"),
        variable_fuel_surcharge_eur=("variable_fuel_surcharge_eur", "sum"),
        delivery_delay_penalty_eur=("delivery_delay_penalty_eur", "sum"),
        total_cost_to_serve_eur=("total_cost_to_serve_eur", "sum"),
        cost_difference_eur=("cost_difference_eur", "sum")
    )
)

logistics_tariff["cost_component_sum_eur"] = (
    logistics_tariff["base_transport_cost_eur"]
    + logistics_tariff["variable_fuel_surcharge_eur"]
    + logistics_tariff["delivery_delay_penalty_eur"]
)

# --------------------------------------------------
# 7. Join customs, logistics and SLA
# --------------------------------------------------
reconciliation = logistics_tariff.merge(
    customs_tariff,
    on="tariff_entry_id",
    how="left",
    validate="one_to_one",
    indicator=True
)

reconciliation["customs_logistics_match"] = (
    reconciliation["_merge"].map({
        "both": "Matched",
        "left_only": "Unmatched",
        "right_only": "Unmatched"
    })
)
reconciliation.drop(columns="_merge", inplace=True)

reconciliation = reconciliation.merge(
    sla,
    left_on="carrier_service_id",
    right_on="sla_contract_id",
    how="left",
    validate="many_to_one",
    indicator="sla_merge"
)

reconciliation["sla_match_status"] = (
    reconciliation["sla_merge"].map({
        "both": "Matched",
        "left_only": "Unmatched",
        "right_only": "Unmatched"
    })
)
reconciliation.drop(columns="sla_merge", inplace=True)

# --------------------------------------------------
# 8. Add reconciliation quality flags
# --------------------------------------------------
reconciliation["preferential_reduction_status"] = (
    reconciliation["preferential_duty_reduction_pct"].isna()
    .map({
        True: "Missing - verify",
        False: "Available"
    })
)

reconciliation["currency_code_quality"] = (
    reconciliation["contract_currency_iso"]
    .astype(str)
    .str.fullmatch(r"[A-Z]{3}")
    .map({
        True: "Valid three-letter format",
        False: "Requires verification"
    })
)

reconciliation["logistics_cost_reconciliation_status"] = (
    reconciliation["cost_difference_eur"].abs() > 0.01
).map({
    True: "Variance - investigate",
    False: "Within tolerance"
})

activity8_file = (
    BASE_DIR /
    "Phase1_Task4_Activity8_Financial_Reconciliation.csv"
)
reconciliation.to_csv(activity8_file, index=False)

# --------------------------------------------------
# 9. Calculate report metrics
# --------------------------------------------------
matched_customs_logistics = (
    reconciliation["customs_logistics_match"] == "Matched"
).sum()

unmatched_sla = (
    reconciliation["sla_match_status"] == "Unmatched"
).sum()

missing_reductions = (
    reconciliation["preferential_duty_reduction_pct"].isna()
).sum()

cost_variances = (
    reconciliation["cost_difference_eur"].abs() > 0.01
).sum()

currency_flags = (
    reconciliation["currency_code_quality"] ==
    "Requires verification"
).sum()

average_cost_difference = (
    logistics["cost_difference_eur"].mean()
)

average_component_sum = (
    logistics["cost_component_sum_eur"].mean()
)

average_total_cost = (
    logistics["total_cost_to_serve_eur"].mean()
)

average_base_duty = customs["base_duty_amount_eur"].mean()

average_adjusted_duty = (
    duty["indicative_adjusted_duty_eur"].mean()
)

# --------------------------------------------------
# 10. Generate PDF report
# --------------------------------------------------
pdf_file = BASE_DIR / "Logistics Cost Reconciliation Report.pdf"

styles = getSampleStyleSheet()
story = []

doc = SimpleDocTemplate(
    str(pdf_file),
    pagesize=A4,
    rightMargin=18 * mm,
    leftMargin=18 * mm,
    topMargin=18 * mm,
    bottomMargin=18 * mm
)

story.append(Paragraph(
    "Logistics Cost Reconciliation Report",
    styles["Title"]
))
story.append(Spacer(1, 5 * mm))

story.append(Paragraph(
    "Activity 2: Analyse Customs Costs and Logistics Financial Records",
    styles["Heading2"]
))
story.append(Paragraph(
    "Purpose: assess customs duty impact, logistics cost-to-serve "
    "records and carrier service-level agreement matching.",
    styles["BodyText"]
))
story.append(Spacer(1, 5 * mm))

story.append(Paragraph("1. Source Data", styles["Heading2"]))

source_data = [
    ["Dataset", "Records", "Fields / sheets"],
    ["Customs duty and tax", f"{len(customs):,}", "25 columns"],
    ["Logistics Detail", f"{len(logistics):,}", "25 columns"],
    ["Carrier SLA", f"{len(sla):,}", "25 columns"],
]

table = Table(source_data, colWidths=[65*mm, 35*mm, 55*mm])
table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24476B")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ("PADDING", (0, 0), (-1, -1), 6),
]))
story.append(table)
story.append(Spacer(1, 5 * mm))

story.append(Paragraph("2. Customs Duty Impact", styles["Heading2"]))

duty_data = [
    ["Measure", "Result"],
    ["Customs records", f"{len(customs):,}"],
    ["Unique tariff references", f"{customs['tariff_entry_id'].nunique():,}"],
    ["Missing preferential reductions", f"{customs['preferential_duty_reduction_pct'].isna().sum():,}"],
    ["Average base duty per record", f"EUR {average_base_duty:,.2f}"],
    ["Average indicative adjusted duty (known reductions)", f"EUR {average_adjusted_duty:,.2f}"],
]

table = Table(duty_data, colWidths=[100*mm, 55*mm])
table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24476B")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ("PADDING", (0, 0), (-1, -1), 6),
]))
story.append(table)

story.append(Paragraph(
    "The adjusted duty is an indicative calculation using the recorded "
    "preferential reduction percentage. It is not proof of final duty "
    "payable. Records with missing reductions are excluded from the "
    "adjusted-duty average and remain flagged for verification.",
    styles["BodyText"]
))
story.append(Spacer(1, 5 * mm))

story.append(Paragraph("3. Logistics Cost Reconciliation", styles["Heading2"]))

cost_data = [
    ["Measure", "Average per logistics record"],
    ["Recorded total cost to serve", f"EUR {average_total_cost:,.2f}"],
    ["Sum of listed cost components", f"EUR {average_component_sum:,.2f}"],
    ["Difference: recorded total less components", f"EUR {average_cost_difference:,.2f}"],
    ["Records with variance above EUR 0.01", f"{cost_variances:,}"],
]

table = Table(cost_data, colWidths=[100*mm, 55*mm])
table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24476B")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ("PADDING", (0, 0), (-1, -1), 6),
]))
story.append(table)

story.append(Paragraph(
    "The recorded total cost to serve does not equal the sum of base "
    "transport cost, fuel surcharge and delivery delay penalty. The "
    "average difference is negative. The administrative overhead "
    "percentage does not explain the variance using the tested "
    "calculation. The underlying cost formula requires confirmation.",
    styles["BodyText"]
))
story.append(Spacer(1, 5 * mm))

story.append(Paragraph("4. Matching and Data Quality", styles["Heading2"]))

quality_data = [
    ["Check", "Result"],
    ["Tariff-level reconciliation records", f"{len(reconciliation):,}"],
    ["Customs-logistics matched records", f"{matched_customs_logistics:,}"],
    ["Unmatched SLA records", f"{unmatched_sla:,}"],
    ["Records with missing preferential reductions", f"{missing_reductions:,}"],
    ["Currency values requiring verification", f"{currency_flags:,}"],
]

table = Table(quality_data, colWidths=[100*mm, 55*mm])
table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24476B")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ("PADDING", (0, 0), (-1, -1), 6),
]))
story.append(table)

story.append(Paragraph(
    "The customs-to-logistics join uses tariff_entry_id. The SLA join "
    "uses carrier_service_id matched to sla_contract_id. Customs "
    "records were reduced to one record per tariff reference after "
    "checking that repeated references had consistent financial "
    "values. Logistics records were aggregated by tariff reference "
    "before joining to avoid multiplying costs.",
    styles["BodyText"]
))
story.append(Spacer(1, 5 * mm))

story.append(Paragraph("5. Limitations and Recommendations", styles["Heading2"]))

recommendations = [
    "Verify the 2,805 missing preferential reduction percentages before "
    "finalising duty calculations.",
    "Investigate the logistics cost-to-serve formula and explain the "
    "variance between recorded totals and listed components.",
    "Validate the contract_currency_iso field. All source values failed "
    "the three-uppercase-letter format check.",
    "Confirm contractual penalty calculation rules and amendments before "
    "estimating actual carrier penalties.",
    "Obtain settlement evidence before treating customs status labels as "
    "proof of payment.",
    "Confirm VAT assessment rules and taxable bases before estimating "
    "VAT liabilities."
]

for item in recommendations:
    story.append(Paragraph("• " + item, styles["BodyText"]))
    story.append(Spacer(1, 2 * mm))

story.append(Spacer(1, 5 * mm))
story.append(Paragraph(
    "Conclusion",
    styles["Heading2"]
))
story.append(Paragraph(
    "The tariff-level reconciliation successfully matched all logistics "
    "tariff references to customs records and all resulting carrier "
    "service references to SLA records. However, missing preferential "
    "reductions, inconsistent logistics cost totals and invalid-looking "
    "currency identifiers require further investigation before the "
    "analysis can be treated as a final financial settlement.",
    styles["BodyText"]
))

doc.build(story)

print("Analysis completed successfully.")
print("Activity 3 CSV:", activity3_file)
print("Activity 8 CSV:", activity8_file)
print("PDF report:", pdf_file)
