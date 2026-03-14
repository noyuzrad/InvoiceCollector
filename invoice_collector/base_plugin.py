from abc import ABC, abstractmethod

from .models import BillingPeriod, Invoice
from .storage import Storage


class BasePlugin(ABC):
    """Abstract base class that every service plugin must implement.

    To create a new service plugin:
    1. Create a new file in plugins/ (e.g. plugins/stripe.py)
    2. Create a class that inherits from BasePlugin
    3. Set the 'name' attribute
    4. Implement the 'collect' method
    5. Register it in plugins/__init__.py
    """

    name: str  # e.g. "paypal"

    @abstractmethod
    def collect(
        self, page, period: BillingPeriod, storage: Storage
    ) -> list[Invoice]:
        """Collect invoices for the given billing period.

        The 'page' parameter is a browser page for plugins that need it,
        or None for API-based plugins.
        """
        ...
