# Sausage Store

Учебный проект: инфраструктура в Yandex Cloud, Vault через Ansible и приложение в Kubernetes через ArgoCD.

Terraform создаёт сеть, подсети, группу безопасности и две ВМ: `vm-dev` и `vm-prod`. На `vm-dev` Ansible устанавливает Docker и запускает Vault. В Kubernetes работают frontend на Angular, backend на Spring Boot, сервис отчётов на Go, PostgreSQL и MongoDB. Backend получает параметры подключения к БД из Vault.

## Ссылки

| Ресурс | Адрес |
| --- | --- |
| Магазин | [front-s14239774.2sem.students-projects.ru](https://front-s14239774.2sem.students-projects.ru/) |
| API товаров | [/api/products](https://front-s14239774.2sem.students-projects.ru/api/products) |
| ArgoCD | [sausage-store-s14239774](https://argocd.infra.students-projects.ru/applications/argocd/sausage-store-s14239774) |
| Vault на vm-dev | [153.51.180.37:8200](http://153.51.180.37:8200/ui/) |
| Helm-репозиторий Nexus | [s14239774-helm](https://nexus.infra.students-projects.ru/repository/s14239774-helm/) |
| GitLab | [sausage-store-3semester](https://cloud-services-engineer.gitlab.students-projects.ru/s14239774/sausage-store-3semester) |

Адрес `vm-prod`: `62.84.113.151`. SSH-пользователь обеих ВМ: `ubuntu`.

## Структура

| Каталог или файл | Содержимое |
| --- | --- |
| `infra/` | Terraform, конфигурация Checkov, собственная политика проверки меток ВМ и тесты Terratest |
| `ansible/` | Inventory, playbook и роли `docker`, `vault` |
| `backend/` | Java-приложение и Dockerfile |
| `backend-report/` | Сервис отчётов и Dockerfile |
| `frontend/` | Angular-приложение и Dockerfile |
| `sausage-store-chart/` | Helm-чарт с дочерними чартами backend, frontend, backend-report и infra |
| `ci/` | Проверка доступов, сборка образов, проверка Pod Security и публикация чарта |
| `.gitlab-ci.yml` | Порядок выполнения CI/CD |

## Запуск CI/CD

В GitLab открыть **Build → Pipelines → New pipeline**, выбрать ветку `main` и параметры из таблицы. Пайплайны запускаются вручную через веб-интерфейс. Runner использует тег `docker`.

| Задача | Параметры | Выполнение |
| --- | --- | --- |
| План инфраструктуры | `OPERATION=terraform`, `TF_ACTION=plan` | Checkov, форматирование, валидация и plan |
| Создание или изменение инфраструктуры | `OPERATION=terraform`, `TF_ACTION=apply` | После проверок и plan вручную запустить `apply`; затем автоматически выполняется Terratest |
| Удаление инфраструктуры | `OPERATION=terraform`, `TF_ACTION=destroy` | После Checkov и `destroy_plan` вручную запустить `destroy` |
| Установка Docker и Vault | `OPERATION=ansible` | Вручную запустить `ansible_deploy` |
| Сборка образов | `OPERATION=k8s`, `K8S_ACTION=build` | После `check_publish_access` вручную запустить `build_and_push_images` |
| Публикация Helm-чарта | `OPERATION=k8s`, `K8S_ACTION=package`, `IMAGE_TAG=<полный SHA сборки>` | После `check_publish_access` вручную запустить `package_helm_chart` |

`destroy` удаляет ВМ и сетевые ресурсы проекта.

Checkov выполняется до развёртывания. Настройка `soft-fail: true` сохраняет успешный статус job при проваленных проверках Checkov. Terratest выполняется после `apply`; ошибка теста завершает пайплайн со статусом Failed.

Terraform State хранится в HTTP backend GitLab под именем `tfstate`. Для доступа используется `CI_JOB_TOKEN`, для одновременных операций включена блокировка state.

Образы публикуются в Docker Hub как `petrkrotov/sausage-backend`, `petrkrotov/sausage-frontend` и `petrkrotov/sausage-backend-report`. Тег образа в чарте содержит полный SHA успешной сборки. Версия публикуемого чарта имеет вид `1.0.<CI_PIPELINE_IID>`. Перед публикацией выполняются `helm lint`, рендеринг шаблонов и проверка Pod Security.

## Переменные GitLab CI

Переменные задаются в **Settings → CI/CD → Variables**. Все переменные имеют тип `Variable`, кроме `SSH_KNOWN_HOSTS` с типом `File`. Для переменных доступа включена защита `Protected`; секреты скрыты и замаскированы.

| Переменная | Назначение |
| --- | --- |
| `AUTHORIZED_KEY` | JSON авторизованного ключа сервисного аккаунта Yandex Cloud в base64 |
| `TF_VAR_cloud_id` | Идентификатор облака |
| `TF_VAR_folder_id` | Идентификатор каталога |
| `TF_VAR_ssh_public_key` | Публичный SSH-ключ для создаваемых ВМ |
| `SSH_PRIVATE_KEY_B64` | Соответствующий приватный SSH-ключ в base64 для Ansible |
| `SSH_KNOWN_HOSTS` | Файл проверенных SSH host keys ВМ с Vault |
| `VAULT_DEV_ROOT_TOKEN` | Root token Vault, не короче 32 символов |
| `DOCKER_USER` | Логин Docker Hub |
| `DOCKER_PASSWORD` | Токен Docker Hub с правом публикации образов |
| `NEXUS_HELM_REPO` | Прямой HTTPS URL Helm-репозитория, указанный в разделе ссылок |
| `NEXUS_HELM_REPO_USER` | Логин Nexus |
| `NEXUS_HELM_REPO_PASSWORD` | Пароль Nexus |

`OPERATION`, `TF_ACTION`, `K8S_ACTION` и `IMAGE_TAG` выбираются при запуске пайплайна. `CI_JOB_TOKEN` и остальные переменные с префиксом `CI_` предоставляет GitLab.

## Vault

Vault работает в dev-режиме: он инициализируется и выполняет unseal автоматически. Секреты хранятся в памяти и теряются при перезапуске процесса Vault или ВМ.

В UI нужно войти методом Token со значением `VAULT_DEV_ROOT_TOKEN`, включить KV v2 по пути `kv` и создать секрет `sausage-store` с ключами:

- `spring.datasource.username`
- `spring.datasource.password`
- `spring.data.mongodb.uri`

API-путь секрета: `/v1/kv/data/sausage-store`. Значения должны соответствовать настройкам PostgreSQL и MongoDB в чарте. MongoDB URI должен начинаться с `mongodb://` или `mongodb+srv://`.

Ansible получает IP `vm-dev` из Terraform State. После смены публичного IP нужно актуализировать state и `SSH_KNOWN_HOSTS`, затем опубликовать новый чарт. При упаковке в чарт записывается адрес Vault из state.

## ArgoCD

Вход выполняется через GitLab. В проекте `s14239774` подключён Helm-репозиторий Nexus `s14239774-helm`.

| Параметр приложения | Значение |
| --- | --- |
| Application и Helm release | `sausage-store-s14239774` |
| Chart | `sausage-store` |
| Текущая версия | `1.0.14` |
| Destination server | `https://kubernetes.default.svc` |
| Namespace | `ep-namespace-f33c97c394114be18c7a0760-g1` |
| `backend.vpa.enabled` | `false`, CRD VerticalPodAutoscaler отсутствует в учебном кластере |
| `global.vault.vaultToken` | Root token Vault, задаётся в параметрах приложения ArgoCD |

Токен Vault не включается в публикуемый архив чарта. После публикации новой версии нужно обновить Target Revision приложения и выполнить **Sync**. Автоматическая синхронизация отключена. Ожидаемые статусы: **Healthy**, **Synced**, **Sync OK**.

## Проверка

Команды выполняются на рабочей ВМ с установленным `kubectl` и kubeconfig в `$HOME/.kube/sausage-store.yaml`.

```bash
kubectl --kubeconfig="$HOME/.kube/sausage-store.yaml" \
  --request-timeout=15s \
  -n ep-namespace-f33c97c394114be18c7a0760-g1 \
  get deployments,statefulsets

curl --noproxy '*' -fsS --connect-timeout 5 --max-time 15 \
  -w '\nHTTP %{http_code}\n' \
  https://front-s14239774.2sem.students-projects.ru/api/products

curl --noproxy '*' -fsS --connect-timeout 5 --max-time 10 \
  -w '\nHTTP %{http_code}\n' \
  http://153.51.180.37:8200/v1/sys/health
```

API товаров должен вернуть список и HTTP 200. Vault должен вернуть HTTP 200, `initialized: true` и `sealed: false`.

На 7 декабря 2026 года ArgoCD показывает Healthy/Synced и Sync OK. Внешние запросы к главной странице и API товаров возвращают HTTP 200; в каталоге шесть товаров.

## Успешные пайплайны

| Проверка | Пайплайн |
| --- | --- |
| Checkov, plan, apply и Terratest | [24522](https://cloud-services-engineer.gitlab.students-projects.ru/s14239774/sausage-store-3semester/-/pipelines/24522) |
| Checkov, destroy plan и destroy | [24521](https://cloud-services-engineer.gitlab.students-projects.ru/s14239774/sausage-store-3semester/-/pipelines/24521) |
| Установка Docker и Vault через Ansible | [24525](https://cloud-services-engineer.gitlab.students-projects.ru/s14239774/sausage-store-3semester/-/pipelines/24525) |
| Сборка и публикация трёх образов | [24532](https://cloud-services-engineer.gitlab.students-projects.ru/s14239774/sausage-store-3semester/-/pipelines/24532) |
| Публикация чарта 1.0.14 в Nexus | [24535](https://cloud-services-engineer.gitlab.students-projects.ru/s14239774/sausage-store-3semester/-/pipelines/24535) |
