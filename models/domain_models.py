from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class DomainInfo(BaseModel):
    """Domain information model"""
    domain_name: str
    registrant_organization: Optional[str] = None
    registrant_name: Optional[str] = None
    registrant_email: Optional[str] = None
    registrar: Optional[str] = None
    registry: Optional[str] = None
    creation_date: Optional[str] = None
    expiration_date: Optional[str] = None
    updated_date: Optional[str] = None
    nameservers: Optional[List[str]] = None
    status: str = "success"  # success, error, no_data
    data_source: str = "WHOIS"
    data_sources_used: List[str] = Field(default_factory=list)  # List of all sources consulted
    field_sources: dict = Field(default_factory=dict)  # Map of field -> source(s)
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    error_message: Optional[str] = None
    raw_whois: Optional[str] = None
    is_redacted: bool = False  # True if registrant information is redacted/privacy protected
    redaction_note: Optional[str] = None  # Details about what information is redacted


class DomainVariant(BaseModel):
    """Domain variant information"""
    domain_name: str
    tld: str
    is_registered: bool
    registration_status: str  # "registered", "available", "unknown"
    risk_level: str  # "high", "medium", "low"
    owner: Optional[str] = None
    registrar: Optional[str] = None
    created: Optional[str] = None
    full_details: Optional[DomainInfo] = None


class DomainAnalysis(BaseModel):
    """Complete domain analysis with variants"""
    base_domain: str
    base_domain_info: DomainInfo
    variants: List[DomainVariant]
    total_variants: int
    registered_variants: int
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class BatchJobResponse(BaseModel):
    """Response for batch job creation"""
    job_id: str
    status: str
    total_domains: int
    message: str


class BatchJobStatus(BaseModel):
    """Batch job status model"""
    job_id: str
    status: str  # processing, completed, failed
    total_domains: int
    processed_domains: int
    started_at: str
    completed_at: Optional[str] = None
    results_available: bool = False
    proofs_available: bool = False


class EmailRequest(BaseModel):
    """Request model for sending ownership proof email"""
    recipient_email: str
    domain_name: str
    tld: str
    target_company_name: str
    seller_contact_name: Optional[str] = None
    your_full_name: Optional[str] = None
    law_firm: Optional[str] = None
    your_email: Optional[str] = None
    your_phone: Optional[str] = None


class EmailResponse(BaseModel):
    """Response model for email sending"""
    success: bool
    message: str
