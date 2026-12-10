"""Produce a shareable resource inventory and budget from Terraform's baseline test plan."""

import json
import sys
from decimal import Decimal
from pathlib import Path

HOURLY = {"t3.micro": Decimal("0.0104"), "t3.small": Decimal("0.0208")}
HOURS = 730


def report(changes):
    rows = []
    lines = [
        "# Plan de infraestructura",
        "",
        "Escenario con proveedores simulados y estado vacío.",
        "",
        "| Recurso | Operación |",
        "|---|---|",
    ]
    for resource in changes:
        lines.append(
            f"| `{resource['address']}` | {', '.join(resource['change']['actions'])} |"
        )
        if resource["type"] == "aws_subnet":
            zone = resource["change"]["after"]["availability_zone"]
            if not zone.startswith("us-east-1"):
                raise ValueError(f"Revisar tarifas para {zone}")
        if resource["type"] != "aws_instance":
            if resource["type"] not in {
                "aws_internet_gateway",
                "aws_route_table",
                "aws_route_table_association",
                "aws_security_group",
                "aws_subnet",
                "aws_vpc",
                "random_id",
                "random_password",
            }:
                raise ValueError(f"Revisar tarifa para {resource['type']}")
            continue
        values = resource["change"]["after"]
        instance = values["instance_type"]
        rows.append((f"EC2 {instance}", HOURS, HOURLY[instance]))
        for disk in values["root_block_device"]:
            if disk["volume_type"] != "gp3":
                raise ValueError("Tarifa de disco sin definir")
            rows.append(("EBS gp3 (GB-mes)", disk["volume_size"], Decimal("0.08")))
        if values["associate_public_ip_address"]:
            rows.append(("IPv4 pública (horas)", HOURS, Decimal("0.005")))
    lines += [
        "",
        "## Estimación mensual",
        "",
        "AWS us-east-1, Linux bajo demanda, 730 horas. Tarifas de referencia en USD.",
        "Se excluyen transferencia, instantáneas, créditos de CPU adicionales, descuentos e impuestos.",
        "",
        "| Concepto | Unidades | Tarifa | USD/mes |",
        "|---|---:|---:|---:|",
    ]
    total = Decimal(0)
    for label, quantity, rate in rows:
        cost = quantity * rate
        total += cost
        lines.append(f"| {label} | {quantity} | {rate} | {cost:.2f} |")
    lines += [
        f"| **Total** | | | **{total:.2f}** |",
        "",
        (
            "[EC2 T3](https://aws.amazon.com/ec2/instance-types/t3/) · "
            "[EBS](https://aws.amazon.com/ebs/pricing/) · [IPv4](https://aws.amazon.com/vpc/pricing/)"
        ),
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    plan = None
    tests = []
    with Path(sys.argv[1]).open(encoding="utf-8-sig") as events:
        for line in events:
            event = json.loads(line)
            if event["type"] == "test_plan" and event["@testrun"] == "baseline":
                plan = event["test_plan"]
            if event["type"] == "test_run" and event["test_run"]["progress"] == "complete":
                tests.append((event["@testrun"], event["test_run"]["status"]))
    if plan is None or not tests or any(status != "pass" for _, status in tests):
        raise ValueError("Se requiere un plan base y pruebas superadas.")
    result = report(plan["resource_changes"]) + "\n## Pruebas del plan\n\n"
    result += "".join(f"- `{test}` · {status}\n" for test, status in tests)
    Path(sys.argv[2]).write_text(result, encoding="utf-8", newline="\n")
