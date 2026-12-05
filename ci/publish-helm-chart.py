import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import yaml


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def required(name):
    value = os.environ.get(name, "")

    if not value:
        raise SystemExit(f"Missing CI variable: {name}")

    return value


def fetch(request, missing_ok=False):
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=30) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        if missing_ok and error.code == 404:
            return error.code, b""

        raise SystemExit(f"HTTP {error.code} for {request.get_method()} {request.full_url}") from None
    except urllib.error.URLError:
        raise SystemExit(f"Connection failed: {request.full_url}") from None


def prepare_chart(docker_user, image_tag, version):
    for service in ("backend", "frontend", "backend-report"):
        url = f"https://hub.docker.com/v2/repositories/{docker_user}/sausage-{service}/tags/{image_tag}"
        _, body = fetch(urllib.request.Request(url))
        metadata = json.loads(body)

        if metadata.get("tag_status") != "active":
            raise SystemExit(f"The image tag is not active: sausage-{service}:{image_tag}")

        print(f"Found image: {docker_user}/sausage-{service}:{image_tag}", flush=True)

    vault_host = subprocess.check_output(
        [sys.executable, "ansible/ci/get-vault-host.py"], text=True
    ).strip()

    workspace = Path(".helm-ci")
    workspace.mkdir(exist_ok=True)
    chart = workspace / "sausage-store-chart"
    shutil.copytree("sausage-store-chart", chart, dirs_exist_ok=True)
    values_path = chart / "values.yaml"
    values = yaml.safe_load(values_path.read_text())

    for service in ("backend", "frontend", "backend-report"):
        values[service]["image"] = f"{docker_user}/sausage-{service}:{image_tag}"

    values["global"]["vault"]["host"] = vault_host
    values["global"]["vault"]["vaultToken"] = ""
    values_path.write_text(yaml.safe_dump(values, sort_keys=False, allow_unicode=True))

    for chart_path in [chart / "Chart.yaml", *sorted((chart / "charts").glob("*/Chart.yaml"))]:
        metadata = yaml.safe_load(chart_path.read_text())
        metadata["appVersion"] = image_tag

        if chart_path == chart / "Chart.yaml":
            metadata["version"] = version

        chart_path.write_text(yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True))

    subprocess.run(["helm", "lint", str(chart)], check=True)
    rendered = subprocess.check_output(
        ["helm", "template", "sausage-store-s14239774", str(chart)], text=True
    )
    subprocess.run(
        [sys.executable, "ci/check-pod-security.py"],
        input=rendered,
        text=True,
        check=True,
    )

    packages = workspace / "packages"
    packages.mkdir(exist_ok=True)
    subprocess.run(["helm", "package", str(chart), "--destination", str(packages)], check=True)
    return packages / f"sausage-store-{version}.tgz"


def publish(package, version):
    repository_url = required("NEXUS_HELM_REPO")
    parsed = urllib.parse.urlsplit(repository_url)

    if (
        parsed.scheme != "https"
        or parsed.netloc != "nexus.infra.students-projects.ru"
        or not re.fullmatch(r"/repository/[^/]+/?", parsed.path)
        or parsed.query
        or parsed.fragment
    ):
        raise SystemExit("NEXUS_HELM_REPO must be the direct HTTPS repository URL")

    repository_url = repository_url.rstrip("/") + "/"
    credentials = f"{required('NEXUS_HELM_REPO_USER')}:{required('NEXUS_HELM_REPO_PASSWORD')}"
    authorization = base64.b64encode(credentials.encode()).decode()
    headers = {"Authorization": f"Basic {authorization}"}
    payload = package.read_bytes()
    url = repository_url + urllib.parse.quote(package.name)
    status, _ = fetch(
        urllib.request.Request(
            url,
            data=payload,
            method="PUT",
            headers={**headers, "Content-Type": "application/gzip"},
        )
    )

    if status not in (200, 201, 204):
        raise SystemExit(f"Unexpected upload status: {status}")

    _, downloaded = fetch(urllib.request.Request(url, headers=headers))

    if hashlib.sha256(downloaded).digest() != hashlib.sha256(payload).digest():
        raise SystemExit("Downloaded chart differs from uploaded chart")

    for attempt in range(10):
        status, body = fetch(
            urllib.request.Request(repository_url + "index.yaml", headers=headers), missing_ok=True
        )
        index = yaml.safe_load(body) if status == 200 else {}

        if not isinstance(index, dict):
            raise SystemExit("Nexus did not return a valid Helm index")

        versions = index.get("entries", {}).get("sausage-store", [])

        if any(str(entry.get("version")) == version for entry in versions):
            print(f"Published chart: {url}", flush=True)
            print(f"ArgoCD targetRevision: {version}", flush=True)
            return

        if attempt < 9:
            time.sleep(3)

    raise SystemExit("Uploaded chart did not appear in the Nexus index")


def main():
    docker_user = required("DOCKER_USER")
    image_tag = required("IMAGE_TAG")
    pipeline_id = required("CI_PIPELINE_IID")

    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", docker_user):
        raise SystemExit("Invalid DOCKER_USER")

    if not re.fullmatch(r"[0-9a-f]{40}", image_tag):
        raise SystemExit("IMAGE_TAG must be the full commit SHA from a successful image build")

    if not pipeline_id.isdigit():
        raise SystemExit("Invalid CI_PIPELINE_IID")

    version = f"1.0.{pipeline_id}"
    package = prepare_chart(docker_user, image_tag, version)
    publish(package, version)


if __name__ == "__main__":
    main()
