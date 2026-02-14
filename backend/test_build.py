#!/usr/bin/env python3
"""
Simple script to test Docker build
"""
import asyncio
import logging
from pathlib import Path

from models import Agent, AgentConfig, VoiceConfig, LLMConfig, LLMProvider, STTProvider, TTSProvider, AgentStatus
from code_generator import CodeGenerator
from build_system import BuildSystem

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


async def main():
    print("\n" + "="*70)
    print("Testing Docker Build System")
    print("="*70 + "\n")

    # Use the already generated workspace
    workspace_dir = Path(__file__).parent / "test_workspace" / "579613c7-91bc-4af9-9b08-f3b008ccd146"

    if not workspace_dir.exists():
        logger.error(f"Workspace not found: {workspace_dir}")
        logger.info("Run test_pipeline.py first to generate the workspace")
        return

    logger.info(f"Using workspace: {workspace_dir}")

    # Create a test agent
    agent_config = AgentConfig(
        name="Test Customer Support Agent",
        voice=VoiceConfig(
            stt_provider=STTProvider.DEEPGRAM,
            stt_model="nova-2",
            tts_provider=TTSProvider.OPENAI,
            tts_model="tts-1",
            tts_voice="alloy",
        ),
        llm=LLMConfig(
            provider=LLMProvider.OPENAI,
            model="gpt-4.1-mini",
            system_prompt="You are a helpful customer support agent.",
        ),
    )

    agent = Agent(id="579613c7-91bc-4af9-9b08-f3b008ccd146", config=agent_config)

    # Mock database
    class MockDB:
        class MockCollection:
            async def insert_one(self, doc):
                print(f"[{doc['level']}] {doc['message']}")
        build_logs = MockCollection()

    # Initialize build system
    try:
        build_system = BuildSystem(db=MockDB())
        logger.info("✓ BuildSystem initialized")

        # Test Docker connection
        client = build_system.client
        logger.info(f"✓ Docker connected (version: {client.version()['Version']})")

        # Build the image
        print("\nBuilding Docker image...")
        print("-" * 70)
        image_tag = await build_system.build_image(agent, workspace_dir)
        print("-" * 70)
        logger.info(f"\n✓ Successfully built: {image_tag}")

        # Show image details
        images = client.images.list(name=image_tag)
        if images:
            img = images[0]
            size_mb = img.attrs['Size'] / (1024 * 1024)
            logger.info(f"Image size: {size_mb:.2f} MB")
            logger.info(f"Image ID: {img.id[:12]}")

    except Exception as e:
        logger.error(f"✗ Build failed: {str(e)}")
        if "Docker" in str(e):
            print("\nTo fix Docker permissions:")
            print("  sudo usermod -aG docker $USER")
            print("  newgrp docker")


if __name__ == "__main__":
    asyncio.run(main())
