import polars as pl

NAME = "Employee IBAN matches a vendor bank IBAN"
DESCRIPTION = (
    "HRMS employee bank IBANs that are identical to a Business Central vendor "
    "bank IBAN, indicating a shared account between a staff member and a supplier."
)
DATASOURCES = ["hr_employees", "bc_vendors"]

# Maximum number of matched employee/vendor IBAN pairs reported as evidence.
MAX_ROWS = 100


def run(ctx) -> dict:
    employees = ctx.table("hr_employees")
    vendors = ctx.table("bc_vendors")

    if employees.height == 0 or vendors.height == 0:
        return {
            "status": "success",
            "error_message": None,
            "summary": (
                "No HRMS employee or vendor bank data staged for "
                f"{ctx.date}; nothing to compare."
            ),
            "metrics": {
                "employees": employees.height,
                "vendors": vendors.height,
            },
            "rows": [],
        }

    matched = (
        employees.join(
            vendors,
            left_on="bank_iban",
            right_on="vendor_bank_iban",
            how="inner",
        )
        .select(
            "employee_id",
            "full_name",
            "department",
            "designation",
            "home_store",
            "employment_status",
            "bank_iban",
            "bank_account_name",
            "vendor_id",
            "vendor_name",
            "vendor_account_name",
        )
        .sort("employee_id")
        .head(MAX_ROWS)
        .to_dicts()
    )

    if matched:
        summary = (
            f"Found {len(matched)} employee(s) whose bank IBAN matches a vendor "
            f"bank IBAN, out of {employees.height} employees and "
            f"{vendors.height} vendors."
        )
    else:
        summary = (
            "No employee bank IBAN matches a vendor bank IBAN "
            f"({employees.height} employees, {vendors.height} vendors)."
        )

    return {
        "status": "success",
        "error_message": None,
        "summary": summary,
        "metrics": {
            "matched_pairs": len(matched),
            "employees_checked": employees.height,
            "vendors_checked": vendors.height,
        },
        "rows": matched,
    }