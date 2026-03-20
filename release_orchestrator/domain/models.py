from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ArtifactTarget(str, Enum):
    windows = "windows"
    linux = "linux"
    mac = "mac"
    container = "container"


class ReleaseStatus(str, Enum):
    draft = "draft"
    validated = "validated"
    promoted = "promoted"
    rolled_back = "rolled_back"


class ReleaseProvenance(BaseModel):
    source_commit: str
    builder: str
    environment: str
    timestamp: datetime = Field(default_factory=_utcnow)


class ArtifactRecord(BaseModel):
    id: str
    name: str
    version: str
    target: ArtifactTarget
    checksum: str
    metadata: Dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=_utcnow)


class CompatibilityRule(BaseModel):
    condition: str
    allowed: List[str]


class CompatibilityMatrix(BaseModel):
    id: str
    release_id: str
    rules: List[CompatibilityRule]
    metadata: Dict[str, str] = Field(default_factory=dict)


class RolloutChannel(BaseModel):
    id: str
    name: str
    description: Optional[str]
    percentage: float
    status: ReleaseStatus = ReleaseStatus.draft


class ChangeLogEntry(BaseModel):
    id: str
    release_id: str
    summary: str
    details: str
    timestamp: datetime = Field(default_factory=_utcnow)


class ReleaseLineage(BaseModel):
    release_id: str
    parent_release_id: Optional[str]
    lineage: List[str] = Field(default_factory=list)


class ReleaseDecision(BaseModel):
    release_id: str
    decision: str
    reason: Optional[str]
    created_at: datetime = Field(default_factory=_utcnow)


class ReleaseManifest(BaseModel):
    id: str
    name: str
    version: str
    status: ReleaseStatus = ReleaseStatus.draft
    artifacts: List[ArtifactRecord]
    compatibility: Optional[CompatibilityMatrix]
    channels: List[RolloutChannel]
    changelog: List[ChangeLogEntry]
    lineage: Optional[ReleaseLineage]
    decision: Optional[ReleaseDecision]
    provenance: Optional[ReleaseProvenance]
    metadata: Dict[str, str] = Field(default_factory=dict)


class ReleaseExportBundle(BaseModel):
    release_id: str
    manifest: ReleaseManifest
    exported_at: datetime = Field(default_factory=_utcnow)


class ReleaseValidationResult(BaseModel):
    success: bool
    errors: List[str] = Field(default_factory=list)
