import csv
from pathlib import Path

from .models import Invoice


def generate_report(invoices: list[Invoice], output_path: Path) -> None:
    """Write a CSV summary of all collected invoices."""
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Service", "Invoice ID", "Date", "Amount", "Currency", "Description", "PDF File"
        ])
        for inv in invoices:
            writer.writerow([
                inv.service,
                inv.invoice_id,
                inv.date.isoformat(),
                str(inv.amount),
                inv.currency,
                inv.description,
                inv.pdf_path or "",
            ])

    # Print a quick summary to the terminal
    total_by_currency: dict[str, float] = {}
    for inv in invoices:
        total_by_currency[inv.currency] = (
            total_by_currency.get(inv.currency, 0) + float(inv.amount)
        )

    print(f"\n--- Summary: {len(invoices)} invoice(s) ---")
    for currency, total in sorted(total_by_currency.items()):
        print(f"  {currency}: {total:,.2f}")
    print(f"Report saved to: {output_path}")
