#!/usr/bin/env python3
"""
Test script for CodeGenerator and BuildSystem
"""
import os
import sys
import asyncio
import logging
from pathlib import Path
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from models import (
    Agent, AgentConfig, VoiceConfig, LLMConfig, LiveKitConfig,
    LLMProvider, STTProvider, TTSProvider, DeploymentTarget, AgentStatus
)
from code_generator import CodeGenerator
from build_system import BuildSystem

load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def create_test_agent() -> Agent:
    """Create a test agent configuration"""
    logger.info("Creating test agent configuration...")

    agent_config = AgentConfig(
        name="Test Customer Support Agent",
        voice=VoiceConfig(
            stt_provider=STTProvider.DEEPGRAM,
            stt_model="nova-2",
            tts_provider=TTSProvider.OPENAI,
            tts_model="tts-1",
            tts_voice="alloy",
            language="en-US"
        ),
        llm=LLMConfig(
            provider=LLMProvider.OPENAI,
            model="gpt-4.1-mini",
            system_prompt="You are a helpful customer support agent. Be polite and professional.",
            temperature=0.7
        ),
        tools=[],
        livekit=LiveKitConfig(room_prefix="test-agent-"),
        deployment_target=DeploymentTarget.DOCKER,
        registry_url=None
    )

    agent = Agent(config=agent_config, status=AgentStatus.DRAFT)
    logger.info(f"✓ Created agent with ID: {agent.id}")
    return agent


def test_code_generator(agent: Agent) -> Path:
    """Test the code generator"""
    logger.info("\n=== Testing Code Generator ===")

    # Create workspace directory
    workspace = Path(__file__).parent / "test_workspace"
    logger.info(f"Workspace directory: {workspace}")

    # Initialize code generator
    generator = CodeGenerator(workspace_dir=str(workspace))
    logger.info("✓ CodeGenerator initialized")

    # Generate code
    logger.info("Generating agent files...")
    files = generator.generate_agent_code(agent, company_name="TestCompany")
    logger.info(f"✓ Generated {len(files)} files: {', '.join(files.keys())}")

    # Print generated files preview
    print("\n--- Generated Files Preview ---")
    for filename, content in files.items():
        print(f"\n{'='*60}")
        print(f"FILE: {filename}")
        print(f"{'='*60}")
        preview_lines = content.split('\n')[:15]  # First 15 lines
        print('\n'.join(preview_lines))
        if len(content.split('\n')) > 15:
            print(f"... ({len(content.split('\n')) - 15} more lines)")

    # Write files to disk
    logger.info(f"\nWriting files to {workspace / agent.id}...")
    agent_dir = generator.write_files(agent.id, files)
    logger.info(f"✓ Files written to: {agent_dir}")

    # Verify files exist
    print("\n--- Verifying Written Files ---")
    for filename in files.keys():
        file_path = agent_dir / filename
        if file_path.exists():
            size = file_path.stat().st_size
            print(f"✓ {filename} ({size} bytes)")
        else:
            print(f"✗ {filename} NOT FOUND")

    return agent_dir


async def test_build_system(agent: Agent, workspace_dir: Path):
    """Test the build system (requires Docker)"""
    logger.info("\n=== Testing Build System ===")

    try:
        # Mock database for testing
        class MockDB:
            class MockCollection:
                async def insert_one(self, doc):
                    logger.info(f"[Mock DB] Build log: {doc['level']}: {doc['message']}")

            build_logs = MockCollection()

        mock_db = MockDB()

        # Initialize build system
        build_system = BuildSystem(db=mock_db)
        logger.info("✓ BuildSystem initialized")

        # Test Docker connection
        try:
            client = build_system.client
            logger.info("✓ Docker client connected")
            logger.info(f"Docker version: {client.version()['Version']}")
        except Exception as e:
            logger.error(f"✗ Docker connection failed: {str(e)}")
            logger.info("\nTo fix Docker permissions, run:")
            logger.info("  sudo usermod -aG docker $USER")
            logger.info("  newgrp docker")
            return False

        # Build the image
        logger.info(f"\nBuilding Docker image from {workspace_dir}...")
        agent.status = AgentStatus.BUILDING

        try:
            image_tag = await build_system.build_image(agent, workspace_dir)
            logger.info(f"✓ Successfully built image: {image_tag}")
            agent.status = AgentStatus.RUNNING
            agent.image_tag = image_tag

            # List images
            images = client.images.list(name=image_tag)
            if images:
                img = images[0]
                logger.info(f"Image size: {img.attrs['Size'] / (1024*1024):.2f} MB")
                logger.info(f"Image ID: {img.id[:12]}")

            return True

        except Exception as e:
            logger.error(f"✗ Build failed: {str(e)}")
            agent.status = AgentStatus.FAILED
            agent.error_message = str(e)
            return False

    except Exception as e:
        logger.error(f"✗ Build system test failed: {str(e)}")
        return False


def test_multiple_providers():
    """Test code generation with different provider combinations"""
    logger.info("\n=== Testing Multiple Provider Combinations ===")

    workspace = Path(__file__).parent / "test_workspace_multi"
    generator = CodeGenerator(workspace_dir=str(workspace))

    test_configs = [
        ("OpenAI Full Stack", LLMProvider.OPENAI, STTProvider.OPENAI, TTSProvider.OPENAI),
        ("Anthropic + Deepgram + Cartesia", LLMProvider.ANTHROPIC, STTProvider.DEEPGRAM, TTSProvider.CARTESIA),
        ("Gemini + Deepgram + ElevenLabs", LLMProvider.GEMINI, STTProvider.DEEPGRAM, TTSProvider.ELEVENLABS),
    ]

    for name, llm_provider, stt_provider, tts_provider in test_configs:
        logger.info(f"\nTesting: {name}")

        agent_config = AgentConfig(
            name=name,
            voice=VoiceConfig(
                stt_provider=stt_provider,
                stt_model="nova-2" if stt_provider == STTProvider.DEEPGRAM else "whisper-1",
                tts_provider=tts_provider,
                tts_model="tts-1",
                tts_voice="alloy",
            ),
            llm=LLMConfig(
                provider=llm_provider,
                model="gpt-4" if llm_provider == LLMProvider.OPENAI else "claude-3-opus",
                system_prompt="Test prompt",
            ),
        )

        agent = Agent(config=agent_config)
        files = generator.generate_agent_code(agent, company_name="TestCompany")

        # Check that STT/LLM/TTS configs are in the generated agent.py
        agent_code = files['src/agent.py']

        checks = [
            (f"{llm_provider.value}/" in agent_code, f"LLM provider: {llm_provider.value}"),
            (f"{stt_provider.value}/" in agent_code, f"STT provider: {stt_provider.value}"),
            (f"{tts_provider.value}/" in agent_code, f"TTS provider: {tts_provider.value}"),
        ]

        for check, description in checks:
            status = "✓" if check else "✗"
            logger.info(f"  {status} {description}")


async def main():
    """Main test runner"""
    print("\n" + "="*70)
    print("LiveKit Agent Builder - Code Generator & Build Pipeline Test")
    print("="*70)

    # Create test agent
    agent = create_test_agent()

    # Test code generator
    agent_dir = test_code_generator(agent)

    # Test multiple provider combinations
    test_multiple_providers()

    # Ask if user wants to test build system
    print("\n" + "="*70)
    print("Build System Test (requires Docker)")
    print("="*70)

    try:
        response = input("\nDo you want to test the Docker build system? (y/n): ").strip().lower()
        if response == 'y':
            await test_build_system(agent, agent_dir)
        else:
            logger.info("Skipping build system test")
    except KeyboardInterrupt:
        print("\nTest interrupted by user")

    # Summary
    print("\n" + "="*70)
    print("Test Summary")
    print("="*70)
    print(f"Agent ID: {agent.id}")
    print(f"Status: {agent.status}")
    print(f"Workspace: {agent_dir}")
    if agent.image_tag:
        print(f"Image Tag: {agent.image_tag}")
    if agent.error_message:
        print(f"Error: {agent.error_message}")

    print("\n✓ Tests completed!")


if __name__ == "__main__":
    asyncio.run(main())
