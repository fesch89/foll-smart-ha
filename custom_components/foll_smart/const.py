"""Constants for Foll smart."""

from datetime import timedelta

DOMAIN = "foll_smart"
BASE_URL = "https://verwaltung.foll-smart.de"
# Same interval the dashboard itself polls with.
SCAN_INTERVAL = timedelta(minutes=5)
MAX_PARALLEL_REQUESTS = 4

CONF_CATEGORIES = "categories"
CATEGORIES = ["waste", "temperature", "green_area", "parking", "lighting", "traffic"]

# Level of service of the TEU traffic counters (values from the dashboard frontend).
TRAFFIC_STATES = {0: "free", 1: "slow", 3: "jam", 5: "unknown"}
