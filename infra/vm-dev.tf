resource "yandex_compute_instance" "vm_dev" {
  name        = "vm-dev"
  hostname    = "vm-dev"
  platform_id = "standard-v3"
  zone        = var.dev_zone

  allow_stopping_for_update = true

  labels = {
    project     = "sausage-store"
    environment = "dev"
  }

  resources {
    cores         = 2
    memory        = 2
    core_fraction = 20
  }

  boot_disk {
    initialize_params {
      image_id = data.yandex_compute_image.ubuntu.id
      type     = "network-hdd"
      size     = 15
    }
  }

  network_interface {
    subnet_id          = yandex_vpc_subnet.dev.id
    nat                = true
    security_group_ids = [yandex_vpc_security_group.infra_sg.id]
  }

  metadata = {
    "ssh-keys"           = "${var.ssh_user}:${trimspace(var.ssh_public_key)}"
    "serial-port-enable" = "0"
  }

  lifecycle {
    ignore_changes = [boot_disk[0].initialize_params[0].image_id]
  }
}
