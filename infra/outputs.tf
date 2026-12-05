output "vm_dev_id" {
  value = yandex_compute_instance.vm_dev.id
}

output "vm_dev_name" {
  value = yandex_compute_instance.vm_dev.name
}

output "vm_dev_address" {
  value = yandex_compute_instance.vm_dev.network_interface[0].nat_ip_address
}

output "vm_prod_id" {
  value = yandex_compute_instance.vm_prod.id
}

output "vm_prod_name" {
  value = yandex_compute_instance.vm_prod.name
}

output "vm_prod_address" {
  value = yandex_compute_instance.vm_prod.network_interface[0].nat_ip_address
}

output "security_group_id" {
  value = yandex_vpc_security_group.infra_sg.id
}

output "security_group_name" {
  value = yandex_vpc_security_group.infra_sg.name
}

output "ssh_user" {
  value = var.ssh_user
}
