from pydantic import BaseModel, Field
from typing import List
from datetime import datetime
from enum import Enum


class Severity(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Vulnerability(BaseModel):
    rule_id: str
    line: int
    severity: Severity
    description: str


class FinalReport(BaseModel):
    audit_id: str = Field(..., description="Unique session ID for the audit")
    timestamp: datetime
    detected_vulnerabilities: List[Vulnerability]
    ai_analysis: str
    false_positive_rate: float