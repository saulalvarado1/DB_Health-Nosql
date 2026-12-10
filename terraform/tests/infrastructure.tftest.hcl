mock_provider "aws" {}
mock_provider "random" {}

run "baseline" {
  command = plan

  assert {
    condition     = aws_instance.db_health_server.metadata_options[0].http_tokens == "required" && aws_instance.db_health_server.root_block_device[0].encrypted
    error_message = "EC2 debe requerir IMDSv2 y cifrar el volumen raíz."
  }

  assert {
    condition     = aws_instance.db_health_server.instance_type == var.instance_type && aws_instance.db_health_server.root_block_device[0].volume_size == var.disk_size_gb
    error_message = "El plan debe respetar el tipo de instancia y el tamaño del disco solicitados."
  }

  assert {
    condition     = alltrue([for rule in aws_security_group.app_sg.ingress : rule.from_port != 22])
    error_message = "SSH debe estar cerrado por defecto."
  }
}

run "restricted_ssh" {
  command = plan
  variables {
    allowed_ssh_cidr = "192.0.2.1/32"
  }

  assert {
    condition     = toset(one([for rule in aws_security_group.app_sg.ingress : rule.cidr_blocks if rule.from_port == 22])) == toset(["192.0.2.1/32"])
    error_message = "SSH debe limitarse al CIDR configurado."
  }
}
