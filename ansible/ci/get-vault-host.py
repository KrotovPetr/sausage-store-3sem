import base64
import ipaddress
import json
import os
import urllib.request


def main():
    api_url = os.environ["CI_API_V4_URL"]
    project_id = os.environ["CI_PROJECT_ID"]
    credentials = f"gitlab-ci-token:{os.environ['CI_JOB_TOKEN']}"
    authorization = base64.b64encode(credentials.encode()).decode()
    request = urllib.request.Request(
        f"{api_url}/projects/{project_id}/terraform/state/tfstate",
        headers={"Authorization": f"Basic {authorization}"},
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        outputs = json.load(response)["outputs"]

    if outputs["vm_dev_name"]["value"] != "vm-dev":
        raise SystemExit("Unexpected dev VM name in state")

    if outputs["ssh_user"]["value"] != "ubuntu":
        raise SystemExit("Unexpected SSH user in state")

    address = ipaddress.IPv4Address(outputs["vm_dev_address"]["value"])

    if not address.is_global:
        raise SystemExit("Expected a public dev VM address")

    print(address)


if __name__ == "__main__":
    main()
