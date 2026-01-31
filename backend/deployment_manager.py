import docker
import logging
from typing import Optional
import asyncio
from models import Agent, DeploymentLog, DeploymentTarget
import os
from kubernetes import client, config
from kubernetes.client.rest import ApiException

logger = logging.getLogger(__name__)

class DeploymentManager:
    def __init__(self, db):
        self.db = db
        self._docker_client = None
        self._k8s_available = None
    
    @property
    def docker_client(self):
        """Lazy-load Docker client"""
        if self._docker_client is None:
            try:
                self._docker_client = docker.from_env()
            except Exception as e:
                logger.error(f"Failed to initialize Docker client: {str(e)}")
                raise Exception("Docker is not available. Please ensure Docker is running.")
        return self._docker_client
    
    @property
    def k8s_available(self):
        """Lazy-check Kubernetes availability"""
        if self._k8s_available is None:
            # Try to load Kubernetes config
            try:
                config.load_incluster_config()
                self._k8s_available = True
            except:
                try:
                    config.load_kube_config()
                    self._k8s_available = True
                except:
                    self._k8s_available = False
                    logger.warning("Kubernetes not configured, only Docker deployment available")
        return self._k8s_available

    async def log_deployment(self, agent_id: str, level: str, message: str):
        """Log deployment message to database"""
        log = DeploymentLog(
            agent_id=agent_id,
            level=level,
            message=message
        )
        log_dict = log.model_dump()
        log_dict['timestamp'] = log_dict['timestamp'].isoformat()
        await self.db.deployment_logs.insert_one(log_dict)
        logger.info(f"[{agent_id}] {level}: {message}")

    async def deploy_docker(self, agent: Agent, image_tag: str) -> str:
        """Deploy agent as Docker container"""
        try:
            await self.log_deployment(agent.id, "INFO", f"Starting Docker deployment for {agent.config.name}")

            container_name = f"agent-{agent.id[:8]}"

            # Stop and remove existing container if exists
            try:
                old_container = self.docker_client.containers.get(container_name)
                await self.log_deployment(agent.id, "INFO", "Stopping existing container")
                old_container.stop()
                old_container.remove()
            except docker.errors.NotFound:
                pass

            # Run new container
            await self.log_deployment(agent.id, "INFO", f"Starting container from image {image_tag}")
            
            loop = asyncio.get_event_loop()
            container = await loop.run_in_executor(
                None,
                lambda: self.docker_client.containers.run(
                    image_tag,
                    name=container_name,
                    detach=True,
                    environment={
                        'LIVEKIT_URL': os.environ.get('LIVEKIT_URL', ''),
                        'LIVEKIT_API_KEY': os.environ.get('LIVEKIT_API_KEY', ''),
                        'LIVEKIT_API_SECRET': os.environ.get('LIVEKIT_API_SECRET', ''),
                        'EMERGENT_LLM_KEY': os.environ.get('EMERGENT_LLM_KEY', '')
                    },
                    restart_policy={"Name": "unless-stopped"}
                )
            )

            await self.log_deployment(agent.id, "INFO", f"Container started: {container.id}")
            return container.id

        except Exception as e:
            await self.log_deployment(agent.id, "ERROR", f"Docker deployment failed: {str(e)}")
            raise

    async def deploy_kubernetes(self, agent: Agent, image_tag: str) -> str:
        """Deploy agent to Kubernetes"""
        if not self.k8s_available:
            raise Exception("Kubernetes not configured")

        try:
            await self.log_deployment(agent.id, "INFO", f"Starting Kubernetes deployment for {agent.config.name}")

            apps_v1 = client.AppsV1Api()
            core_v1 = client.CoreV1Api()

            deployment_name = f"agent-{agent.id[:8]}"
            namespace = "default"

            # Create deployment
            deployment = client.V1Deployment(
                metadata=client.V1ObjectMeta(name=deployment_name),
                spec=client.V1DeploymentSpec(
                    replicas=1,
                    selector=client.V1LabelSelector(
                        match_labels={"app": deployment_name}
                    ),
                    template=client.V1PodTemplateSpec(
                        metadata=client.V1ObjectMeta(
                            labels={"app": deployment_name}
                        ),
                        spec=client.V1PodSpec(
                            containers=[
                                client.V1Container(
                                    name="agent",
                                    image=image_tag,
                                    env=[
                                        client.V1EnvVar(name="LIVEKIT_URL", value=os.environ.get('LIVEKIT_URL', '')),
                                        client.V1EnvVar(name="LIVEKIT_API_KEY", value=os.environ.get('LIVEKIT_API_KEY', '')),
                                        client.V1EnvVar(name="LIVEKIT_API_SECRET", value=os.environ.get('LIVEKIT_API_SECRET', '')),
                                        client.V1EnvVar(name="EMERGENT_LLM_KEY", value=os.environ.get('EMERGENT_LLM_KEY', ''))
                                    ]
                                )
                            ]
                        )
                    )
                )
            )

            # Delete existing deployment if exists
            try:
                apps_v1.delete_namespaced_deployment(
                    name=deployment_name,
                    namespace=namespace
                )
                await self.log_deployment(agent.id, "INFO", "Deleted existing deployment")
                await asyncio.sleep(2)  # Wait for cleanup
            except ApiException as e:
                if e.status != 404:
                    raise

            # Create new deployment
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: apps_v1.create_namespaced_deployment(
                    namespace=namespace,
                    body=deployment
                )
            )

            await self.log_deployment(agent.id, "INFO", f"Kubernetes deployment created: {result.metadata.name}")
            return result.metadata.name

        except Exception as e:
            await self.log_deployment(agent.id, "ERROR", f"Kubernetes deployment failed: {str(e)}")
            raise

    async def deploy(self, agent: Agent, image_tag: str) -> str:
        """Deploy agent based on configured target"""
        if agent.config.deployment_target == DeploymentTarget.KUBERNETES:
            return await self.deploy_kubernetes(agent, image_tag)
        else:
            return await self.deploy_docker(agent, image_tag)

    async def stop_docker(self, deployment_id: str):
        """Stop Docker container"""
        try:
            container = self.docker_client.containers.get(deployment_id)
            container.stop()
            logger.info(f"Stopped container {deployment_id}")
        except Exception as e:
            logger.error(f"Failed to stop container {deployment_id}: {str(e)}")

    async def stop_kubernetes(self, deployment_id: str):
        """Stop Kubernetes deployment"""
        if not self.k8s_available:
            raise Exception("Kubernetes not configured")

        try:
            apps_v1 = client.AppsV1Api()
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: apps_v1.delete_namespaced_deployment(
                    name=deployment_id,
                    namespace="default"
                )
            )
            logger.info(f"Stopped Kubernetes deployment {deployment_id}")
        except Exception as e:
            logger.error(f"Failed to stop Kubernetes deployment {deployment_id}: {str(e)}")

    async def stop(self, agent: Agent):
        """Stop agent deployment"""
        if not agent.deployment_id:
            return

        if agent.config.deployment_target == DeploymentTarget.KUBERNETES:
            await self.stop_kubernetes(agent.deployment_id)
        else:
            await self.stop_docker(agent.deployment_id)