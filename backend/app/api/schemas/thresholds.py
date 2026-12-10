from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, FiniteFloat

AlertDirection = Literal["above", "below"]
MAX_THRESHOLD_MAGNITUDE = 999_999_999_999.0


class ThresholdRuleResponse(BaseModel):
    metric_definition_id: UUID
    metric_code: str
    display_name: str
    unit: str
    alert_direction: AlertDirection
    warning_value: float
    critical_value: float


class ThresholdProfileResponse(BaseModel):
    id: UUID
    name: str
    engine: str
    is_default: bool
    rules: list[ThresholdRuleResponse]


class UpdateThresholdRuleRequest(BaseModel):
    warning_value: FiniteFloat = Field(
        ge=-MAX_THRESHOLD_MAGNITUDE,
        le=MAX_THRESHOLD_MAGNITUDE,
    )
    critical_value: FiniteFloat = Field(
        ge=-MAX_THRESHOLD_MAGNITUDE,
        le=MAX_THRESHOLD_MAGNITUDE,
    )
