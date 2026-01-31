from jinja2 import Template
import os
from pathlib import Path
from typing import Dict
from models import Agent, LLMProvider, STTProvider, TTSProvider

AGENT_TEMPLATE = '''
import logging
import asyncio
import json
from pathlib import Path
from dotenv import load_dotenv
from livekit.agents import JobContext, JobProcess, AgentServer, cli, Agent, AgentSession, inference, RunContext
from livekit.plugins import silero

load_dotenv()

logger = logging.getLogger("{{ agent_name }}")
logger.setLevel(logging.INFO)

class CustomAgent(Agent):
    def __init__(self, context=None, job_context=None) -> None:
        self.context = context or {}
        self.job_context = job_context

        instructions = """{{ system_prompt }}"""

        super().__init__(instructions=instructions)

server = AgentServer()

def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()

server.setup_fnc = prewarm

@server.rtc_session()
async def entrypoint(ctx: JobContext):
    ctx.log_context_fields = {"room": ctx.room.name}

    metadata_json = ctx.job.metadata
    logger.info(f"Received metadata: {metadata_json}")

    metadata = json.loads(metadata_json) if metadata_json else {}

    context = metadata

    session = AgentSession(
        stt={{ stt_config }},
        llm={{ llm_config }},
        tts={{ tts_config }},
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
    )
    agent = CustomAgent(context=context, job_context=ctx)

    await session.start(agent=agent, room=ctx.room)
    await ctx.connect()

if __name__ == "__main__":
    cli.run_app(server)
'''

DOCKERFILE_TEMPLATE = '''
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \\
    gcc \\
    portaudio19-dev \\
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agent.py .
COPY .env .

CMD ["python", "agent.py", "start"]
'''

REQUIREMENTS_TEMPLATE = '''livekit-agents>=1.3.0
livekit>=1.0.0
livekit-api>=1.0.0
livekit-protocol>=1.1.0
livekit.plugins.deepgram
livekit.plugins.openai
livekit.plugins.cartesia
livekit.plugins.elevenlabs
livekit.plugins.silero
emergentintegrations==0.1.0
python-dotenv>=1.0.0
'''

class CodeGenerator:
    def __init__(self, workspace_dir: str):
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)

    def _get_stt_config(self, agent: Agent) -> str:
        """Generate STT configuration based on provider"""
        stt_provider = agent.config.voice.stt_provider
        stt_model = agent.config.voice.stt_model
        
        if stt_provider == STTProvider.DEEPGRAM:
            return f'inference.STT(model="deepgram/{stt_model}")'
        elif stt_provider == STTProvider.OPENAI:
            return f'inference.STT(model="openai/{stt_model}")'
        
        return 'inference.STT(model="deepgram/nova-2")'

    def _get_llm_config(self, agent: Agent) -> str:
        """Generate LLM configuration based on provider"""
        llm_provider = agent.config.llm.provider
        llm_model = agent.config.llm.model
        
        if llm_provider == LLMProvider.OPENAI:
            return f'inference.LLM(model="openai/{llm_model}")'
        elif llm_provider == LLMProvider.ANTHROPIC:
            return f'inference.LLM(model="anthropic/{llm_model}")'
        elif llm_provider == LLMProvider.GEMINI:
            return f'inference.LLM(model="google/{llm_model}")'
        
        return 'inference.LLM(model="openai/gpt-4.1-mini")'

    def _get_tts_config(self, agent: Agent) -> str:
        """Generate TTS configuration based on provider"""
        tts_provider = agent.config.voice.tts_provider
        tts_model = agent.config.voice.tts_model
        tts_voice = agent.config.voice.tts_voice
        
        if tts_provider == TTSProvider.CARTESIA:
            voice_param = f', voice="{tts_voice}"' if tts_voice else ''
            return f'inference.TTS(model="cartesia/{tts_model}"{voice_param})'
        elif tts_provider == TTSProvider.ELEVENLABS:
            voice_param = f', voice="{tts_voice}"' if tts_voice else ''
            return f'inference.TTS(model="elevenlabs/{tts_model}"{voice_param})'
        elif tts_provider == TTSProvider.OPENAI:
            voice_param = f', voice="{tts_voice}"' if tts_voice else ''
            return f'inference.TTS(model="openai/{tts_model}"{voice_param})'
        
        return 'inference.TTS(model="openai/tts-1", voice="alloy")'

    def generate_agent_code(self, agent: Agent) -> Dict[str, str]:
        """Generate all necessary files for the agent"""
        # Generate agent.py
        template = Template(AGENT_TEMPLATE)
        agent_code = template.render(
            agent_name=agent.config.name,
            system_prompt=agent.config.llm.system_prompt,
            stt_config=self._get_stt_config(agent),
            llm_config=self._get_llm_config(agent),
            tts_config=self._get_tts_config(agent)
        )

        # Generate Dockerfile
        dockerfile = DOCKERFILE_TEMPLATE

        # Generate requirements.txt
        requirements = REQUIREMENTS_TEMPLATE

        # Generate .env
        env_content = f'''LIVEKIT_URL={os.environ.get('LIVEKIT_URL', '')}
LIVEKIT_API_KEY={os.environ.get('LIVEKIT_API_KEY', '')}
LIVEKIT_API_SECRET={os.environ.get('LIVEKIT_API_SECRET', '')}
EMERGENT_LLM_KEY={os.environ.get('EMERGENT_LLM_KEY', '')}
'''

        return {
            'agent.py': agent_code,
            'Dockerfile': dockerfile,
            'requirements.txt': requirements,
            '.env': env_content
        }

    def write_files(self, agent_id: str, files: Dict[str, str]):
        """Write generated files to workspace"""
        agent_dir = self.workspace_dir / agent_id
        agent_dir.mkdir(parents=True, exist_ok=True)

        for filename, content in files.items():
            file_path = agent_dir / filename
            with open(file_path, 'w') as f:
                f.write(content)

        return agent_dir

    def cleanup(self, agent_id: str):
        """Clean up workspace for agent"""
        agent_dir = self.workspace_dir / agent_id
        if agent_dir.exists():
            import shutil
            shutil.rmtree(agent_dir)