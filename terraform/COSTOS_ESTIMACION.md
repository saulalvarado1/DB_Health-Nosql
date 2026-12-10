# Plan de infraestructura

Escenario con proveedores simulados y estado vacío.

| Recurso | Operación |
|---|---|
| `aws_instance.db_health_server` | create |
| `aws_internet_gateway.gw` | create |
| `aws_route_table.public` | create |
| `aws_route_table_association.public` | create |
| `aws_security_group.app_sg` | create |
| `aws_subnet.public` | create |
| `aws_vpc.main` | create |
| `random_id.fernet_key` | create |
| `random_password.jwt_secret` | create |
| `random_password.postgres_password` | create |

## Estimación mensual

AWS us-east-1, Linux bajo demanda, 730 horas. Tarifas de referencia en USD.
Se excluyen transferencia, instantáneas, créditos de CPU adicionales, descuentos e impuestos.

| Concepto | Unidades | Tarifa | USD/mes |
|---|---:|---:|---:|
| EC2 t3.small | 730 | 0.0208 | 15.18 |
| EBS gp3 (GB-mes) | 20 | 0.08 | 1.60 |
| IPv4 pública (horas) | 730 | 0.005 | 3.65 |
| **Total** | | | **20.43** |

[EC2 T3](https://aws.amazon.com/ec2/instance-types/t3/) · [EBS](https://aws.amazon.com/ebs/pricing/) · [IPv4](https://aws.amazon.com/vpc/pricing/)

## Pruebas del plan

- `baseline` · pass
- `restricted_ssh` · pass
