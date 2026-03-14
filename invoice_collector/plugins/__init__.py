from ..base_plugin import BasePlugin
from .paypal import PayPalPlugin

# Registry of all available service plugins.
# To add a new service: write the plugin class, import it here, add one line.
PLUGINS: dict[str, type[BasePlugin]] = {
    "paypal": PayPalPlugin,
}


def get_plugin(name: str) -> BasePlugin:
    """Get a plugin instance by service name."""
    cls = PLUGINS.get(name.lower())
    if cls is None:
        available = ", ".join(sorted(PLUGINS.keys()))
        raise ValueError(f"Unknown service '{name}'. Available: {available}")
    return cls()
