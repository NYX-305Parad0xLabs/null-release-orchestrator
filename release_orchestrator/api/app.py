import os

from fastapi import FastAPI, HTTPException

from release_orchestrator.api.schemas import ChannelAssignment, PromotionRequest
from release_orchestrator.domain.models import ReleaseExportBundle, ReleaseManifest
from release_orchestrator.repositories.sqlite_store import SQLiteReleaseRepository
from release_orchestrator.services.compatibility import CompatibilityService
from release_orchestrator.services.lineage import LineageService
from release_orchestrator.services.manifest import ManifestService
from release_orchestrator.services.provenance import ProvenanceService
from release_orchestrator.services.rollout import RolloutService
from release_orchestrator.services.seed import seed_demo
from release_orchestrator.validation.validator import ManifestValidator


app = FastAPI(title="null-release-orchestrator")
repo = SQLiteReleaseRepository('data/release_orchestrator.db')
validator = ManifestValidator()
compatibility_service = CompatibilityService()
lineage_service = LineageService(repo)
provenance_service = ProvenanceService()
manifest_service = ManifestService(repo, validator, compatibility_service, lineage_service, provenance_service)
rollout_service = RolloutService(repo, manifest_service)

DEMO_SEED_ENV = "NULL_RELEASE_ORCHESTRATOR_DEMO"


@app.on_event('startup')
def startup() -> None:
    value = os.getenv(DEMO_SEED_ENV, '').lower()
    if value in {"1", "true"}:
        seed_demo(manifest_service)


@app.post('/api/releases')
def create_release(manifest: ReleaseManifest):
    try:
        return manifest_service.create(manifest)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get('/api/releases')
def list_releases():
    return manifest_service.list()


@app.get('/api/releases/{release_id}')
def get_release(release_id: str):
    manifest = manifest_service.get(release_id)
    if not manifest:
        raise HTTPException(status_code=404, detail="release not found")
    return manifest


@app.post('/api/releases/{release_id}/validate')
def validate_release(release_id: str):
    try:
        return manifest_service.validate(release_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post('/api/releases/{release_id}/promote')
def promote_release(release_id: str, payload: PromotionRequest):
    try:
        return rollout_service.promote(release_id, payload.reason)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get('/api/artifacts')
def list_artifacts():
    return [artifact for manifest in manifest_service.list() for artifact in manifest.artifacts]


@app.get('/api/channels')
def list_channels():
    return [c for manifest in manifest_service.list() for c in manifest.channels]


@app.post('/api/channels')
def add_channel(payload: ChannelAssignment):
    try:
        return rollout_service.assign_channel(payload.release_id, payload.channel)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get('/api/compatibility/{release_id}')
def compatibility(release_id: str):
    manifest = manifest_service.get(release_id)
    if not manifest or not manifest.compatibility:
        raise HTTPException(status_code=404, detail="compatibility missing")
    return manifest.compatibility


@app.get('/api/lineage/{release_id}')
def lineage(release_id: str):
    manifest = manifest_service.get(release_id)
    if not manifest or not manifest.lineage:
        raise HTTPException(status_code=404, detail="lineage missing")
    return manifest.lineage


@app.get('/api/export/{release_id}')
def export_release(release_id: str):
    manifest = manifest_service.get(release_id)
    if not manifest:
        raise HTTPException(status_code=404, detail="release not found")
    bundle = ReleaseExportBundle(release_id=release_id, manifest=manifest)
    repo.save_export(bundle)
    return bundle


@app.get('/api/export')
def list_exports(release_id: str):
    return repo.list_exports(release_id)

