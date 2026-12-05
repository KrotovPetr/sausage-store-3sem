import sys

import yaml


def workload_spec(resource):
    kind = resource.get("kind")
    spec = resource.get("spec", {})

    if kind == "Pod":
        return spec

    if kind in {"Deployment", "StatefulSet", "DaemonSet", "ReplicaSet", "Job"}:
        return spec.get("template", {}).get("spec", {})

    if kind == "CronJob":
        return spec.get("jobTemplate", {}).get("spec", {}).get("template", {}).get("spec", {})

    return None


def main():
    errors = []
    workloads = 0

    for resource in yaml.safe_load_all(sys.stdin):
        if not isinstance(resource, dict):
            continue

        spec = workload_spec(resource)

        if spec is None:
            continue

        workloads += 1
        name = f"{resource['kind']}/{resource.get('metadata', {}).get('name', '?')}"
        pod_security = spec.get("securityContext") or {}
        containers = [*spec.get("containers", []), *spec.get("initContainers", [])]

        if not containers:
            errors.append(f"{name}: no containers")

        for container in containers:
            label = f"{name}/{container.get('name', '?')}"
            security = container.get("securityContext") or {}
            effective = {**pod_security, **security}

            if effective.get("runAsNonRoot") is not True:
                errors.append(f"{label}: runAsNonRoot must be true")

            uid = effective.get("runAsUser")

            if type(uid) is not int or uid <= 0:
                errors.append(f"{label}: runAsUser must be a positive numeric UID")

            if security.get("allowPrivilegeEscalation") is not False:
                errors.append(f"{label}: allowPrivilegeEscalation must be false")

            capabilities = security.get("capabilities") or {}

            if "ALL" not in capabilities.get("drop", []):
                errors.append(f"{label}: capabilities.drop must include ALL")

            if capabilities.get("add"):
                errors.append(f"{label}: added capabilities are not required by this chart")

            if security.get("privileged") is True:
                errors.append(f"{label}: privileged must not be true")

            seccomp = effective.get("seccompProfile") or {}

            if seccomp.get("type") not in {"RuntimeDefault", "Localhost"}:
                errors.append(f"{label}: seccompProfile must be RuntimeDefault or Localhost")

    if workloads == 0:
        errors.append("No Pod workloads found in the rendered chart")

    if errors:
        raise SystemExit("Pod security checks failed:\n" + "\n".join(errors))

    print(f"Pod security checks passed for {workloads} workloads", flush=True)


if __name__ == "__main__":
    main()
