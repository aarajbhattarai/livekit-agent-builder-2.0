from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from enum import Enum
import uuid

class AgentStatus(str, Enum):
    DRAFT = "DRAFT"
    BUILDING = "BUILDING"
    DEPLOYING = "DEPLOYING"
    RUNNING = "RUNNING"
    FAILED = "FAILED"
    STOPPED = "STOPPED"

class LLMProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"

class STTProvider(str, Enum):
    DEEPGRAM = "deepgram"
    OPENAI = "openai"

class TTSProvider(str, Enum):
    CARTESIA = "cartesia"
    ELEVENLABS = "elevenlabs"
    OPENAI = "openai"

class DeploymentTarget(str, Enum):
    KUBERNETES = "kubernetes"
    DOCKER = "docker"

class VoiceConfig(BaseModel):
    stt_provider: STTProvider
    stt_model: str
    tts_provider: TTSProvider
    tts_model: str
    tts_voice: Optional[str] = None
    language: str = "en-US"

class LLMConfig(BaseModel):
    provider: LLMProvider
    model: str
    system_prompt: str
    temperature: float = 0.7

class LiveKitConfig(BaseModel):
    room_prefix: str = "agent-"

class AgentConfig(BaseModel):
    name: str
    voice: VoiceConfig
    llm: LLMConfig
    tools: List[str] = Field(default_factory=list)
    livekit: LiveKitConfig = Field(default_factory=LiveKitConfig)
    deployment_target: DeploymentTarget = DeploymentTarget.DOCKER
    registry_url: Optional[str] = None

class Agent(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    config: AgentConfig
    status: AgentStatus = AgentStatus.DRAFT
    image_tag: Optional[str] = None
    deployment_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    error_message: Optional[str] = None

class AgentCreate(BaseModel):
    config: AgentConfig

class AgentUpdate(BaseModel):
    config: AgentConfig

class BuildLog(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    level: str
    message: str

class DeploymentLog(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    level: str
    message: str