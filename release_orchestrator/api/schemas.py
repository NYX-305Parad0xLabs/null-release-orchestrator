from release_orchestrator.domain.models import RolloutChannel
from pydantic import BaseModel


class ChannelAssignment(BaseModel):
    release_id: str
    channel: RolloutChannel


class PromotionRequest(BaseModel):
    reason: str = "manual promotion"
