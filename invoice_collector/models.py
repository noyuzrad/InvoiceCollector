from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Optional
import calendar


@dataclass
class BillingPeriod:
    """A 2-month billing window.

    Periods are numbered 1-6:
        1 = Jan-Feb, 2 = Mar-Apr, 3 = May-Jun,
        4 = Jul-Aug, 5 = Sep-Oct, 6 = Nov-Dec

    Specified on the CLI as "YYYY-P", e.g. "2026-1" for Jan-Feb 2026.
    """

    year: int
    period: int  # 1-6

    @property
    def start_date(self) -> date:
        month = (self.period - 1) * 2 + 1  # 1, 3, 5, 7, 9, 11
        return date(self.year, month, 1)

    @property
    def end_date(self) -> date:
        month = self.period * 2  # 2, 4, 6, 8, 10, 12
        last_day = calendar.monthrange(self.year, month)[1]
        return date(self.year, month, last_day)

    @property
    def label(self) -> str:
        """Folder-friendly label like '2026_01-02'."""
        start_month = (self.period - 1) * 2 + 1
        end_month = self.period * 2
        return f"{self.year}_{start_month:02d}-{end_month:02d}"

    @classmethod
    def parse(cls, spec: str) -> "BillingPeriod":
        """Parse a string like '2026-1' into a BillingPeriod."""
        try:
            year_str, period_str = spec.split("-")
            year = int(year_str)
            period = int(period_str)
        except ValueError:
            raise ValueError(
                f"Invalid period '{spec}'. Expected format: YYYY-P (e.g. 2026-1)"
            )

        if period < 1 or period > 6:
            raise ValueError(
                f"Period must be 1-6, got {period}. "
                "(1=Jan-Feb, 2=Mar-Apr, 3=May-Jun, 4=Jul-Aug, 5=Sep-Oct, 6=Nov-Dec)"
            )

        return cls(year=year, period=period)

    def __str__(self) -> str:
        months = [
            "Jan-Feb", "Mar-Apr", "May-Jun",
            "Jul-Aug", "Sep-Oct", "Nov-Dec",
        ]
        return f"{months[self.period - 1]} {self.year}"


@dataclass
class Invoice:
    """One downloaded invoice/receipt."""

    service: str        # e.g. "paypal"
    invoice_id: str     # service-specific identifier
    date: date
    amount: Decimal
    currency: str       # e.g. "USD", "EUR", "JPY"
    description: str
    pdf_path: Optional[str] = None  # filled after saving the PDF
