#!/bin/sh
set -eu

: "${DOCKER_USER:?Missing DOCKER_USER}"
: "${CI_COMMIT_SHA:?Missing CI_COMMIT_SHA}"
: "${CI_PIPELINE_IID:?Missing CI_PIPELINE_IID}"

app_version="1.0.${CI_PIPELINE_IID}"

for service in backend frontend backend-report; do
    image="${DOCKER_USER}/sausage-${service}"
    printf 'Building %s:%s\n' "${image}" "${CI_COMMIT_SHA}"

    docker build --pull \
        --build-arg "VERSION=${app_version}" \
        --tag "${image}:${CI_COMMIT_SHA}" \
        --tag "${image}:latest" \
        "./${service}"

    docker push "${image}:${CI_COMMIT_SHA}"
    docker push "${image}:latest"
done
