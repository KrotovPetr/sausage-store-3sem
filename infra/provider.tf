terraform {
  required_version = ">= 1.6.0, < 2.0.0"

  required_providers {
    yandex = {
      source  = "yandex-cloud/yandex"
      version = "0.260.0"
    }
  }

  backend "http" {}
}

provider "yandex" {
  service_account_key_file = "${path.module}/authorized_key.json"

  cloud_id  = var.cloud_id
  folder_id = var.folder_id
  zone      = var.zone
}
