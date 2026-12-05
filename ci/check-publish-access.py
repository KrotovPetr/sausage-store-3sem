import base64
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def required(name):
    value = os.environ.get(name, "").strip()

    if not value:
        raise SystemExit(f"Missing CI variable: {name}")

    return value


def request_json(label, request):
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=30) as response:
            if "application/json" not in response.headers.get("Content-Type", ""):
                raise SystemExit(f"{label}: expected JSON, received a different content type")

            return json.load(response)
    except urllib.error.HTTPError as error:
        if 300 <= error.code < 400:
            raise SystemExit(f"{label}: HTTP {error.code}, redirected instead of API authentication") from None

        raise SystemExit(f"{label}: HTTP {error.code}; check the CI credentials and access rights") from None
    except urllib.error.URLError:
        raise SystemExit(f"{label}: connection failed") from None
    except json.JSONDecodeError:
        raise SystemExit(f"{label}: invalid JSON response") from None


def main():
    docker_user = required("DOCKER_USER")
    docker_password = required("DOCKER_PASSWORD")
    nexus_url = required("NEXUS_HELM_REPO")
    nexus_user = required("NEXUS_HELM_REPO_USER")
    nexus_password = required("NEXUS_HELM_REPO_PASSWORD")

    parsed = urllib.parse.urlsplit(nexus_url)
    match = re.fullmatch(r"/repository/([^/]+)/?", parsed.path)

    if (
        parsed.scheme != "https"
        or parsed.netloc != "nexus.infra.students-projects.ru"
        or parsed.query
        or parsed.fragment
        or not match
    ):
        raise SystemExit("NEXUS_HELM_REPO must be the direct HTTPS repository URL without #browse")

    request = urllib.request.Request(
        "https://hub.docker.com/v2/auth/token",
        data=json.dumps({"identifier": docker_user, "secret": docker_password}).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    token = request_json("Docker Hub authentication", request).get("access_token")

    if not token:
        raise SystemExit("Docker Hub did not return an access token")

    print("Docker Hub authentication: OK", flush=True)

    for service in ("backend", "frontend", "backend-report"):
        image = f"{docker_user}/sausage-{service}"
        request = urllib.request.Request(
            f"https://hub.docker.com/v2/repositories/{image}/",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )
        repository = request_json(f"Docker Hub repository {image}", request)

        if repository.get("is_private") is not False:
            raise SystemExit(f"Docker Hub repository {image} must be public for this deployment")

        print(f"Docker Hub repository {image}: OK", flush=True)

    repository_name = match.group(1)
    credentials = base64.b64encode(f"{nexus_user}:{nexus_password}".encode()).decode()
    request = urllib.request.Request(
        f"{parsed.scheme}://{parsed.netloc}/service/rest/v1/repositories/"
        + urllib.parse.quote(repository_name, safe=""),
        headers={"Authorization": f"Basic {credentials}", "Accept": "application/json"},
    )
    repository = request_json("Nexus authentication", request)

    if repository.get("format") != "helm" or repository.get("type") != "hosted":
        raise SystemExit("The Nexus repository must use format helm and type hosted")

    print(f"Nexus repository {repository_name}: OK", flush=True)


if __name__ == "__main__":
    main()
