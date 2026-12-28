import subprocess
import sys

import yaml
from jinja2 import Environment, FileSystemLoader

with open("data.yml") as f:
    data = yaml.safe_load(f)

template = Environment(loader=FileSystemLoader(".")).get_template("template.j2")
failed = False

for router in data["routers"]:
    config = template.render(router)
    print(f"\n{'=' * 20} Deploying to {router['name']} {'=' * 20}")
    print(config)

    command = ["docker", "exec", "-i", router["name"], "vtysh", "-c", "configure terminal"]
    for line in config.splitlines():
        if line.strip():
            command += ["-c", line.strip()]

    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"Successfully configured {router['name']}")
    else:
        failed = True
        print(f"Error configuring {router['name']}:\n{result.stdout}{result.stderr}")

sys.exit(1 if failed else 0)
