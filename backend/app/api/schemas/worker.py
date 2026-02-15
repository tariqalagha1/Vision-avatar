from datetime import datetime
from pydantic import BaseModel
from typing import Optional, List, Any

class WorkerBase(BaseModel):
    id: str
    gpu_model: Optional[str] = None
    gpu_vram: Optional[int] = None
    cuda_version: Optional[str] = None
    engine_version: Optional[str] = None
    capabilities: Optional[List[str]] = None
    gpus: Optional[List[dict]] = None

class WorkerRegister(WorkerBase):
    pass

class WorkerHeartbeat(BaseModel):
    id: str

class WorkerResponse(WorkerBase):
    status: str
    last_heartbeat: datetime
    compatibility_status: Optional[str] = None
    
    class Config:
        from_attributes = True

class TerminationStatusResponse(BaseModel):
    worker_id: str
    termination_requested: bool
    termination_requested_at: Optional[datetime] = None
    termination_reason: Optional[str] = None
