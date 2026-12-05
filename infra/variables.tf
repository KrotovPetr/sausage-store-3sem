variable "cloud_id" {
  description = "Yandex Cloud ID"
  type        = string
}

variable "folder_id" {
  description = "Yandex Cloud folder ID"
  type        = string
}

variable "ssh_public_key" {
  description = "Public SSH key for the virtual machines"
  type        = string
}

variable "zone" {
  description = "Availability zone"
  type        = string
}

variable "ssh_user" {
  description = "SSH user on the virtual machines"
  type        = string
}

variable "subnet_cidr" {
  description = "IPv4 subnet CIDR"
  type        = string
}

variable "dev_zone" {
  description = "Availability zone for the dev VM"
  type        = string
  default     = "ru-central1-d"
}
