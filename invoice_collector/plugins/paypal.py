import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

import requests

from ..base_plugin import BasePlugin
from ..models import BillingPeriod, Invoice
from ..storage import Storage


# PayPal API base URLs
SANDBOX_URL = "https://api-m.sandbox.paypal.com"
LIVE_URL = "https://api-m.paypal.com"


class PayPalPlugin(BasePlugin):
    name = "paypal"
    login_url = "https://www.paypal.com/signin"

    def __init__(self):
        self.client_id: str | None = None
        self.client_secret: str | None = None
        self.sandbox: bool = False
        self._access_token: str | None = None

    @property
    def base_url(self) -> str:
        return SANDBOX_URL if self.sandbox else LIVE_URL

    def configure(self, client_id: str, client_secret: str, sandbox: bool = False):
        """Set API credentials. Called by the collector before collect()."""
        self.client_id = client_id
        self.client_secret = client_secret
        self.sandbox = sandbox

    def _authenticate(self) -> str:
        """Get an OAuth2 access token from PayPal."""
        if not self.client_id or not self.client_secret:
            raise RuntimeError(
                "PayPal API credentials not configured.\n"
                "Run: invoice-collector configure paypal"
            )

        response = requests.post(
            f"{self.base_url}/v1/oauth2/token",
            auth=(self.client_id, self.client_secret),
            headers={"Accept": "application/json"},
            data={"grant_type": "client_credentials"},
        )

        if response.status_code != 200:
            raise RuntimeError(
                f"PayPal authentication failed ({response.status_code}):\n"
                f"{response.text}"
            )

        self._access_token = response.json()["access_token"]
        return self._access_token

    def _api_get(self, path: str, params: dict = None) -> dict:
        """Make an authenticated GET request to the PayPal API."""
        if not self._access_token:
            self._authenticate()

        response = requests.get(
            f"{self.base_url}{path}",
            headers={
                "Authorization": f"Bearer {self._access_token}",
                "Content-Type": "application/json",
            },
            params=params,
        )

        if response.status_code == 401:
            # Token expired, refresh and retry
            self._authenticate()
            response = requests.get(
                f"{self.base_url}{path}",
                headers={
                    "Authorization": f"Bearer {self._access_token}",
                    "Content-Type": "application/json",
                },
                params=params,
            )

        if response.status_code != 200:
            raise RuntimeError(
                f"PayPal API error ({response.status_code}):\n{response.text}"
            )

        return response.json()

    def collect(self, page, period: BillingPeriod, storage: Storage) -> list[Invoice]:
        """Collect invoices from PayPal using the Transaction Search API.

        The 'page' parameter is unused (kept for base class compatibility).
        """
        print("Authenticating with PayPal API...")
        self._authenticate()
        print("Authenticated.\n")

        # Fetch all transactions in the billing period
        print(f"Fetching transactions from {period.start_date} to {period.end_date}...")
        transactions = self._fetch_all_transactions(period)
        print(f"Found {len(transactions)} transaction(s).\n")

        invoices: list[Invoice] = []
        for i, tx in enumerate(transactions):
            try:
                invoice = self._transaction_to_invoice(tx)
                if not invoice:
                    continue

                # Save transaction details as a JSON receipt
                if not storage.invoice_exists(self.name, period, invoice.invoice_id):
                    pdf_path = storage.get_pdf_path(self.name, period, invoice.invoice_id)
                    # Save transaction detail as JSON (we'll add PDF generation later)
                    json_path = pdf_path.with_suffix(".json")
                    json_path.write_text(
                        json.dumps(tx, indent=2, default=str), encoding="utf-8"
                    )
                    invoice.pdf_path = str(json_path)
                    print(f"  [{i + 1}] {invoice.description} - "
                          f"{invoice.currency} {invoice.amount} - Saved")
                else:
                    print(f"  [{i + 1}] {invoice.description} - Already downloaded")

                invoices.append(invoice)

            except Exception as e:
                print(f"  [{i + 1}] Skipping transaction: {e}")
                continue

        return invoices

    def _fetch_all_transactions(self, period: BillingPeriod) -> list[dict]:
        """Fetch all transactions in the date range, handling pagination."""
        all_transactions = []
        page_num = 1
        page_size = 100

        while True:
            data = self._api_get("/v1/reporting/transactions", params={
                "start_date": f"{period.start_date.isoformat()}T00:00:00Z",
                "end_date": f"{period.end_date.isoformat()}T23:59:59Z",
                "page_size": page_size,
                "page": page_num,
                "fields": "all",
            })

            transactions = data.get("transaction_details", [])
            all_transactions.extend(transactions)

            total_pages = data.get("total_pages", 1)
            if page_num >= total_pages:
                break
            page_num += 1

        return all_transactions

    def _transaction_to_invoice(self, tx: dict) -> Invoice | None:
        """Convert a PayPal API transaction to an Invoice object."""
        info = tx.get("transaction_info", {})

        # Get transaction ID
        tx_id = info.get("transaction_id")
        if not tx_id:
            return None

        # Get amount and currency
        amount_data = info.get("transaction_amount", {})
        try:
            amount = Decimal(amount_data.get("value", "0"))
        except InvalidOperation:
            amount = Decimal("0")
        currency = amount_data.get("currency_code", "USD")

        # Get date
        date_str = info.get("transaction_initiation_date", "")
        try:
            tx_date = date.fromisoformat(date_str[:10]) if date_str else date.today()
        except ValueError:
            tx_date = date.today()

        # Get description from payer info or transaction subject
        payer = tx.get("payer_info", {})
        payer_name = payer.get("payer_name", {})
        description = (
            info.get("transaction_subject")
            or f"{payer_name.get('given_name', '')} {payer_name.get('surname', '')}".strip()
            or info.get("transaction_note", "")
            or "Unknown"
        )

        return Invoice(
            service=self.name,
            invoice_id=tx_id,
            date=tx_date,
            amount=abs(amount),
            currency=currency,
            description=description,
        )
