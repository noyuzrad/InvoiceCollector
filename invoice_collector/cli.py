from pathlib import Path

import click

from .collector import Collector, save_credentials
from .models import BillingPeriod
from .storage import Storage


@click.group()
def main():
    """InvoiceCollector - Collect receipts and invoices from online services."""
    pass


@main.command()
@click.argument("service")
@click.argument("period")
@click.option(
    "--output", "-o",
    default="./output",
    help="Output directory for PDFs and reports (default: ./output)",
)
def collect(service: str, period: str, output: str):
    """Collect invoices from SERVICE for PERIOD.

    PERIOD is in the format YYYY-P where P is 1-6:

    \b
      1 = Jan-Feb    4 = Jul-Aug
      2 = Mar-Apr    5 = Sep-Oct
      3 = May-Jun    6 = Nov-Dec

    Examples:
      invoice-collector collect paypal 2026-1
      invoice-collector collect paypal 2026-3 --output ./receipts
    """
    try:
        bp = BillingPeriod.parse(period)
    except ValueError as e:
        raise click.BadParameter(str(e), param_hint="'PERIOD'")

    try:
        from .plugins import get_plugin
        plugin = get_plugin(service)
    except ValueError as e:
        raise click.BadParameter(str(e), param_hint="'SERVICE'")

    storage = Storage(Path(output))
    collector = Collector(storage)
    collector.run(plugin, bp)


@main.command()
@click.argument("service")
def configure(service: str):
    """Set up API credentials for a SERVICE.

    This stores your API keys locally in credentials.json so you
    don't have to enter them every time.

    Example:
      invoice-collector configure paypal
    """
    from .plugins import get_plugin

    try:
        get_plugin(service)
    except ValueError as e:
        raise click.BadParameter(str(e), param_hint="'SERVICE'")

    if service.lower() == "paypal":
        click.echo("PayPal API Setup")
        click.echo("=" * 40)
        click.echo()
        click.echo("To get your API credentials:")
        click.echo("  1. Go to https://developer.paypal.com")
        click.echo("  2. Log in with your PayPal account")
        click.echo("  3. Go to 'Apps & Credentials'")
        click.echo("  4. Select 'Live' (not Sandbox)")
        click.echo("  5. Click 'Create App', name it 'InvoiceCollector'")
        click.echo("  6. Copy the Client ID and Secret")
        click.echo()

        client_id = click.prompt("Client ID")
        client_secret = click.prompt("Client Secret", hide_input=True)
        sandbox = click.confirm("Use Sandbox mode? (for testing)", default=False)

        save_credentials("paypal", {
            "client_id": client_id,
            "client_secret": client_secret,
            "sandbox": sandbox,
        })

        click.echo()
        click.echo("Credentials saved! You can now run:")
        click.echo("  invoice-collector collect paypal 2026-1")
    else:
        click.echo(f"Configuration for '{service}' is not yet implemented.")


@main.command()
def services():
    """List available services."""
    from .plugins import PLUGINS

    click.echo("Available services:")
    for name in sorted(PLUGINS):
        click.echo(f"  - {name}")
