from copy import deepcopy
from getpass import getpass

from django.db import connections

from django.core.management import call_command

### This script creates a superuser in the Render-hosted database.
cloud_host = "dpg-dcbd8aek1f9s73a1s1ag-a.frankfurt-postgres.render.com"
if not cloud_host.endswith(".render.com"):
    raise SystemExit("Enter the full external Render database hostname first.")

cloud_password = getpass("Current Render database password: ")
if not cloud_password:
    raise SystemExit("No password entered. Run the command again.")

cloud_config = deepcopy(connections.databases["default"])
cloud_config.update(
    HOST=cloud_host,
    PORT="5432",
    NAME="campus_accessibility_db",
    USER=input("Current Render database username: ").strip(),
    PASSWORD=cloud_password,
)
cloud_config["OPTIONS"]["sslmode"] = "require"
connections.databases["render_import"] = cloud_config


call_command("createsuperuser", database="render_import")