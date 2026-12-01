from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

BylawProvenance = Literal["verified_source_backed", "user_configured_provisional"]
ComplianceStatus = Literal["PASS", "FAIL", "WARNING", "NOT_EVALUATED"]


class BylawRule(BaseModel):
    rule_id: str
    jurisdiction_id: str
    category: str
    title: str
    requirement: str
    value: Dict[str, Any] = Field(default_factory=dict)
    applies_when: Dict[str, Any] = Field(default_factory=dict)
    source_reference: str
    source_type: str
    document_identifier: Optional[str] = None
    source_url: Optional[str] = None
    effective_date: Optional[str] = None
    version: str
    provenance: BylawProvenance
    notes: str = ""


class JurisdictionRules(BaseModel):
    jurisdiction_id: str
    display_name: str
    supported: bool
    rule_set_version: str
    source_reference: str
    source_type: str
    effective_date: Optional[str] = None
    provenance: BylawProvenance
    rules: List[BylawRule] = Field(default_factory=list)
    notes: str = ""


class ComplianceResult(BaseModel):
    rule_id: str
    jurisdiction_id: str
    category: str
    title: str
    status: ComplianceStatus
    actual: str
    actual_value: Any = None
    required: str
    required_value: Any = None
    explanation: str
    source_reference: str
    source_type: str
    document_identifier: Optional[str] = None
    source_url: Optional[str] = None
    effective_date: str
    provenance: BylawProvenance
    rule_version: str
    input_source: str = "canonical_cbm"
    source_entity_ids: List[str] = Field(default_factory=list)


class ComplianceReport(BaseModel):
    project_id: str
    pack_id: str
    pack_name: str
    jurisdiction_id: str
    requested_jurisdiction_id: str
    jurisdiction_name: str
    jurisdiction_status: Literal["SUPPORTED", "UNSUPPORTED"]
    rule_set_version: str
    overall_status: Literal["COMPLIANT", "NON_COMPLIANT", "WARNING", "NOT_DETERMINED", "NOT_EVALUATED"]
    compliance_determinable: bool
    verified_source_backed: bool = False
    legal_approval_claimed: bool = False
    checks: List[ComplianceResult] = Field(default_factory=list)
    missing_rules: List[str] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)
    disclaimer: str
