from jinja2 import Environment, FileSystemLoader
import os
from pathlib import Path
from typing import Dict
from datetime import datetime
import uuid
from models import Agent, LLMProvider, STTProvider, TTSProvider

class CodeGenerator:
    def __init__(self, workspace_dir: str, templates_dir: str = None):
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        
        if templates_dir is None:
            templates_dir = Path(__file__).parent / "templates"
        
        self.env = Environment(loader=FileSystemLoader(str(templates_dir)))

    def _generate_agent_identifier(self, agent: Agent, company_name: str) -> str:
        """Generate a unique agent identifier in the pattern: company-name-agent-name-timestamp-uid"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        uid = str(uuid.uuid4())[:8]
        # Sanitize names: lowercase and replace spaces with hyphens
        safe_company = company_name.lower().replace(" ", "-").replace("_", "-")
        safe_agent = agent.config.name.lower().replace(" ", "-").replace("_", "-")
        return f"{safe_company}-{safe_agent}-{timestamp}-{uid}"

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
            voice_param = f', voice="{tts_voice}"' if tts_voice else ', voice="alloy"'
            return f'inference.TTS(model="openai/{tts_model}"{voice_param})'
        
        return 'inference.TTS(model="openai/tts-1", voice="alloy")'

    def generate_agent_code(self, agent: Agent, company_name: str = "default") -> Dict[str, str]:
        """Generate all necessary files for the agent"""
        agent_identifier = self._generate_agent_identifier(agent, company_name)

        # Render agent.py from template
        agent_template = self.env.get_template('src/agent_template.py.j2')
        agent_code = agent_template.render(
            agent_config=agent.config,
            agent_identifier=agent_identifier,
            stt_config=self._get_stt_config(agent),
            llm_config=self._get_llm_config(agent),
            tts_config=self._get_tts_config(agent)
        )

        # Render Dockerfile from template
        dockerfile_template = self.env.get_template('Dockerfile.j2')
        dockerfile = dockerfile_template.render()

        # Render pyproject.toml from template
        requirements_template = self.env.get_template('pyproject.toml.j2')
        requirements = requirements_template.render()

        # Render uv.lock from template
        lock_file_template = self.env.get_template('uv.lock.j2')
        lock_file = lock_file_template.render()

        # Render .env from template
        env_template = self.env.get_template('env.j2')
        env_content = env_template.render(
            livekit_url=os.environ.get('LIVEKIT_URL', ''),
            livekit_api_key=os.environ.get('LIVEKIT_API_KEY', ''),
            livekit_api_secret=os.environ.get('LIVEKIT_API_SECRET', ''),
            emergent_llm_key=os.environ.get('EMERGENT_LLM_KEY', '')
        )

        return {
            'src/agent.py': agent_code,
            'src/__init__.py': '# Generated agent package\n',
            'Dockerfile': dockerfile,
            'pyproject.toml': requirements,
            'uv.lock': lock_file,
            '.env': env_content
        }

    def write_files(self, agent_id: str, files: Dict[str, str]):
        """Write generated files to workspace"""
        agent_dir = self.workspace_dir / agent_id
        agent_dir.mkdir(parents=True, exist_ok=True)

        for filename, content in files.items():
            file_path = agent_dir / filename
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, 'w') as f:
                f.write(content)

        return agent_dir

    def cleanup(self, agent_id: str):
        """Clean up workspace for agent"""
        agent_dir = self.workspace_dir / agent_id
        if agent_dir.exists():
            import shutil
            shutil.rmtree(agent_dir)

