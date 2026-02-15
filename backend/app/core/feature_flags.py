"""
Feature Flags Configuration
Controls execution routing, service features, and experimental modes.
"""

from pydantic_settings import BaseSettings
from app.core.config import settings

class FeatureFlags(BaseSettings):
    # Execution Routing
    # Options: "legacy" | "hybrid" | "orchestrator"
    FF_EXECUTION_MODE: str = "orchestrator"
    
    # Scheduling & Orchestration
    FF_SCHEDULER_SHADOW: bool = False
    FF_SCHEDULER_ACTIVE: bool = False
    FF_HYBRID_PERCENT: int = 5  # % of jobs routed to orchestrated task in hybrid mode
    
    # Compatibility & Enforcement
    FF_COMPATIBILITY_CHECK: bool = True
    FF_COMPATIBILITY_ENFORCE: bool = False
    
    # Resource Management
    FF_SPOT_ENABLED: bool = False
    FF_AUTOSHUTDOWN: bool = False
    FF_GPU_BATCHING: bool = False
    FF_VRAM_ENFORCE: bool = False
    
    # Service Features
    FF_TTS_ELEVENLABS_ENABLED: bool = True
    FF_TTS_CACHE_AUDIO: bool = True

    class Config:
        env_prefix = ""
        case_sensitive = True

# Global instance for feature flags
# This can be overridden by environment variables prefixed with FF_
feature_flags = FeatureFlags()
