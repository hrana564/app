import polars as pl

NAME = "Top 3 stores by sales value for the day"
DESCRIPTION = (
    "Ranks stores by total settled sales value for the audited day and reports "
    "the top 3 highest-selling stores."
)
DATASOURCES = ["ipos_sales"]

# Number of highest-selling stores to report.
TOP_N_STORES = 3

TS_FORMAT = "%Y-%m-%d %H:%M:%S"


def run(ctx) -> dict:
    sales = ctx.table("ipos_sales").with_columns(
        ts=pl.col("invoice_ts").str.to_datetime(TS_FORMAT, strict=False),
    )

    if sales.height == 0:
        return {
            "status": "success",
            "error_message": None,
            "summary": f"No sales rows staged for {ctx.date}",
            "metrics": {},
            "rows": [],
        }

    valid = sales.filter(pl.col("is_void") == False).filter(  # noqa: E712
        pl.col("ts").dt.date() == ctx.date
    )

    if valid.height == 0:
        return {
            "status": "success",
            "error_message": None,
            "summary": f"No non-void sales invoices dated {ctx.date}",
            "metrics": {},
            "rows": [],
        }

    ranked = (
        valid.group_by("store_id")
        .agg(
            total_value=pl.col("invoice_value").sum(),
            invoice_count=pl.len(),
        )
        .sort("total_value", descending=True)
        .head(TOP_N_STORES)
        .with_columns(rank=pl.int_range(1, pl.len() + 1))
        .select("rank", "store_id", "total_value", "invoice_count")
        .to_dicts()
    )

    top = ranked[0] if ranked else None
    return {
        "status": "success",
        "error_message": None,
        "summary": (
            f"Top {len(ranked)} stores by sales value on {ctx.date}; "
            f"leader {top['store_id']} at {float(top['total_value']):.2f}"
            if top
            else f"No store sales on {ctx.date}"
        ),
        "metrics": {
            "stores_ranked": len(ranked),
            "top_store": str(top["store_id"]) if top else "",
            "top_store_value": float(top["total_value"]) if top else 0.0,
            "top_n": TOP_N_STORES,
            "invoices_considered": int(valid.height),
        },
        "rows": ranked,
    }