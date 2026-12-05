resource "yandex_vpc_network" "main" {
  name = "sausage-store-network"
}

resource "yandex_vpc_subnet" "main" {
  name           = "sausage-store-subnet"
  zone           = var.zone
  network_id     = yandex_vpc_network.main.id
  v4_cidr_blocks = [var.subnet_cidr]
}

resource "yandex_vpc_security_group" "infra_sg" {
  name       = "sausage-store-sg"
  network_id = yandex_vpc_network.main.id

  ingress {
    protocol       = "TCP"
    port           = 22
    v4_cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    protocol       = "TCP"
    port           = 8200
    v4_cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    protocol       = "ANY"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "yandex_vpc_subnet" "dev" {
  name           = "sausage-store-dev-subnet"
  zone           = var.dev_zone
  network_id     = yandex_vpc_network.main.id
  v4_cidr_blocks = ["10.43.0.0/24"]
}
