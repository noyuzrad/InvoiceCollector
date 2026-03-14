import json
from pathlib import Path

from .base_plugin import BasePlugin
from .models import BillingPeriod
from .report import generate_report
from .storage import Storage


# Where API credentials are stored
CREDENTIALS_FILE = Path(__file__).parent.parent / "credentials.json"


def load_credentials(service: str) -> dict | None:
    """Load stored credentials for a service from credentials.json."""
    if not CREDENTIALS_FILE.exists():
        return None
    data = json.loads(CREDENTIALS_FILE.read_text(encoding="utf-8"))
    return data.get(service)


def save_credentials(service: str, credentials: dict) -> None:
    """Save credentials for a service to credentials.json."""
    data = {}
    if CREDENTIALS_FILE.exists():
        data = json.loads(CREDENTIALS_FILE.read_text(encoding="utf-8"))
    data[service] = credentials
    CREDENTIALS_FILE.write_text(
        json.dumps(data, indent=2), encoding="utf-8"
    )


class Collector:
    """Orchestrates the invoice collection flow."""

    def __init__(self, storage: Storage):
        self.storage = storage

    def run(self, plugin: BasePlugin, period: BillingPeriod) -> None:
        print(f"Collecting {plugin.name} invoices for {period}")
        print(f"Date range: {period.start_date} to {period.end_date}")
        print()

        # Load and apply credentials if the plugin supports it
        self._configure_plugin(plugin)

        # Run the plugin's collection logic (no browser needed for API plugins)
        invoices = plugin.collect(None, period, self.storage)

        if not invoices:
            print("\nNo invoices found for this period.")
            return

        # Generate summary report
        report_path = (
            self.storage.get_invoice_dir(plugin.name, period) / "summary.csv"
        )
        generate_report(invoices, report_path)

    def _configure_plugin(self, plugin: BasePlugin) -> None:
        """Load credentials and configure the plugin if needed."""
        creds = load_credentials(plugin.name)
        if creds and hasattr(plugin, "configure"):
            plugin.configure(**creds)
        elif hasattr(plugin, "configure"):
            print(f"No credentials found for {plugin.name}.")
            print(f"Run: invoice-collector configure {plugin.name}\n")
            raise RuntimeError(f"Missing credentials for {plugin.name}")
