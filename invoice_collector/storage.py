from pathlib import Path

from .models import BillingPeriod


class Storage:
    """Manages the output folder structure and PDF file paths."""

    def __init__(self, base_dir: Path):
        self.base_dir = base_dir

    def get_invoice_dir(self, service: str, period: BillingPeriod) -> Path:
        """Get (and create) the directory for a service + period.

        Example: output/paypal/2026_01-02/
        """
        path = self.base_dir / service / period.label
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_pdf_path(self, service: str, period: BillingPeriod, invoice_id: str) -> Path:
        """Get the full file path for a specific invoice PDF."""
        directory = self.get_invoice_dir(service, period)
        # Sanitize invoice_id for use as filename
        safe_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in invoice_id)
        return directory / f"invoice_{safe_id}.pdf"

    def invoice_exists(self, service: str, period: BillingPeriod, invoice_id: str) -> bool:
        """Check if an invoice PDF was already downloaded."""
        return self.get_pdf_path(service, period, invoice_id).exists()
