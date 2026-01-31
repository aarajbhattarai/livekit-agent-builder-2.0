import docker
import logging
from pathlib import Path
from typing import Optional, Callable
import asyncio
from models import Agent, BuildLog
import os

logger = logging.getLogger(__name__)

class BuildSystem:
    def __init__(self, db):
        self._client = None
        self.db = db
    
    @property
    def client(self):
        """Lazy-load Docker client"""
        if self._client is None:
            try:
                self._client = docker.from_env()
            except Exception as e:
                logger.error(f"Failed to initialize Docker client: {str(e)}")
                raise Exception("Docker is not available. Please ensure Docker is running.")
        return self._client

    async def log_build(self, agent_id: str, level: str, message: str):
        """Log build message to database"""
        log = BuildLog(
            agent_id=agent_id,
            level=level,
            message=message
        )
        log_dict = log.model_dump()
        log_dict['timestamp'] = log_dict['timestamp'].isoformat()
        await self.db.build_logs.insert_one(log_dict)
        logger.info(f"[{agent_id}] {level}: {message}")

    async def build_image(self, agent: Agent, workspace_dir: Path) -> Optional[str]:
        """Build Docker image for agent"""
        try:
            await self.log_build(agent.id, "INFO", f"Starting build for agent {agent.config.name}")

            image_tag = f"{agent.config.name.lower().replace(' ', '-')}:{agent.id[:8]}"

            await self.log_build(agent.id, "INFO", f"Building image {image_tag}")

            # Build image in separate thread to avoid blocking
            loop = asyncio.get_event_loop()
            image, build_logs = await loop.run_in_executor(
                None,
                lambda: self.client.images.build(
                    path=str(workspace_dir),
                    tag=image_tag,
                    rm=True,
                    forcerm=True
                )
            )

            # Log build output
            for log_entry in build_logs:
                if 'stream' in log_entry:
                    await self.log_build(agent.id, "INFO", log_entry['stream'].strip())
                elif 'error' in log_entry:
                    await self.log_build(agent.id, "ERROR", log_entry['error'].strip())

            await self.log_build(agent.id, "INFO", f"Successfully built image {image_tag}")

            # Push to registry if configured
            if agent.config.registry_url:
                registry_tag = f"{agent.config.registry_url}/{image_tag}"
                image.tag(registry_tag)
                await self.log_build(agent.id, "INFO", f"Pushing to registry: {registry_tag}")
                
                # Push in separate thread
                await loop.run_in_executor(
                    None,
                    lambda: self.client.images.push(registry_tag)
                )
                
                await self.log_build(agent.id, "INFO", "Successfully pushed to registry")
                return registry_tag

            return image_tag

        except Exception as e:
            await self.log_build(agent.id, "ERROR", f"Build failed: {str(e)}")
            raise

    async def remove_image(self, image_tag: str):
        """Remove Docker image"""
        try:
            self.client.images.remove(image_tag, force=True)
            logger.info(f"Removed image {image_tag}")
        except Exception as e:
            logger.error(f"Failed to remove image {image_tag}: {str(e)}")