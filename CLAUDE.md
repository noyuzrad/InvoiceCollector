# InvoiceCollector

## What is this project?
A Python CLI tool that automates collecting receipts/invoices from online services (PayPal, etc.), saves them locally, and generates summary reports. Built for personal use to streamline sending expense reports to an accountant.

## Architecture
- **Plugin-based**: Each service (PayPal, Stripe, etc.) is a plugin implementing a base class
- **API-first**: Plugins use service APIs (not browser automation) for reliability
- **CLI**: Click-based command line interface
- **Browser automation kept as optional** for future services without APIs

## Project structure
```
invoice_collector/
├── cli.py              # Click CLI entry point (collect, configure, services)
├── collector.py        # Orchestrator + credential management
├── base_plugin.py      # Abstract base class for service plugins
├── browser.py          # Playwright browser (optional, for non-API services)
├── models.py           # BillingPeriod, Invoice dataclasses
├── report.py           # CSV summary report generation
├── storage.py          # File saving, folder organization
└── plugins/
    ├── __init__.py     # Plugin registry
    └── paypal.py       # PayPal plugin (uses REST API)
```

## Key decisions
- Billing periods are 2-month windows (Jan-Feb, Mar-Apr, etc.), specified as `YYYY-P` (e.g., `2026-1` = Jan-Feb 2026)
- Output saved to `output/<service>/<year>_<months>/`
- Credentials stored in `credentials.json` (gitignored) - plain text for now, encryption planned
- PayPal uses OAuth2 REST API (Transaction Search API) instead of browser automation
- Summary CSV report generated alongside downloaded data

## Commands
```bash
pip install -e .                              # Install in dev mode
invoice-collector configure paypal            # Set up PayPal API credentials
invoice-collector collect paypal 2026-1       # Collect PayPal invoices for Jan-Feb 2026
invoice-collector services                    # List available services
```

## Tech stack
- Python 3.10+
- Click (CLI framework)
- requests (HTTP client for APIs)
- Playwright (optional, for browser-based plugins)

## Development guidelines
- Keep it simple - personal tool, not over-engineered
- Each new service = new file in plugins/ + one line in registry
- Prefer API-based plugins over browser automation when possible
- Explain concepts when asked - user is learning the tooling
