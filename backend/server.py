from fastapi import FastAPI, APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from typing import List
from datetime import datetime
import asyncio

from models import (
    Agent, AgentCreate, AgentUpdate, AgentStatus,
    BuildLog, DeploymentLog
)
from code_generator import CodeGenerator
from build_system import BuildSystem
from deployment_manager import DeploymentManager

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Initialize systems
code_generator = CodeGenerator(workspace_dir="/tmp/agent_workspaces")
build_system = BuildSystem(db)
deployment_manager = DeploymentManager(db)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def build_and_deploy_agent(agent_id: str):
    """Background task to build and deploy agent"""
    try:
        # Get agent from DB
        agent_dict = await db.agents.find_one({"id": agent_id}, {"_id": 0})
        if not agent_dict:
            logger.error(f"Agent {agent_id} not found")
            return

        # Convert datetime strings back to datetime objects
        if isinstance(agent_dict['created_at'], str):
            agent_dict['created_at'] = datetime.fromisoformat(agent_dict['created_at'])
        if isinstance(agent_dict['updated_at'], str):
            agent_dict['updated_at'] = datetime.fromisoformat(agent_dict['updated_at'])

        agent = Agent(**agent_dict)

        # Update status to BUILDING
        await db.agents.update_one(
            {"id": agent_id},
            {"$set": {"status": AgentStatus.BUILDING, "updated_at": datetime.now().isoformat()}}
        )

        # Generate code
        logger.info(f"Generating code for agent {agent_id}")
        files = code_generator.generate_agent_code(agent)
        workspace_dir = code_generator.write_files(agent_id, files)

        # Build image
        logger.info(f"Building image for agent {agent_id}")
        image_tag = await build_system.build_image(agent, workspace_dir)

        # Update status to DEPLOYING
        await db.agents.update_one(
            {"id": agent_id},
            {"$set": {
                "status": AgentStatus.DEPLOYING,
                "image_tag": image_tag,
                "updated_at": datetime.now().isoformat()
            }}
        )

        # Deploy
        logger.info(f"Deploying agent {agent_id}")
        deployment_id = await deployment_manager.deploy(agent, image_tag)

        # Update status to RUNNING
        await db.agents.update_one(
            {"id": agent_id},
            {"$set": {
                "status": AgentStatus.RUNNING,
                "deployment_id": deployment_id,
                "updated_at": datetime.now().isoformat()
            }}
        )

        # Cleanup workspace
        code_generator.cleanup(agent_id)

        logger.info(f"Agent {agent_id} successfully deployed")

    except Exception as e:
        logger.error(f"Failed to build/deploy agent {agent_id}: {str(e)}")
        await db.agents.update_one(
            {"id": agent_id},
            {"$set": {
                "status": AgentStatus.FAILED,
                "error_message": str(e),
                "updated_at": datetime.now().isoformat()
            }}
        )


@api_router.get("/")
async def root():
    return {"message": "Agent Builder & Deployment Platform API"}


@api_router.post("/agents", response_model=Agent)
async def create_agent(input: AgentCreate):
    """Create a new agent"""
    agent = Agent(config=input.config)
    
    # Convert to dict and serialize datetime to ISO string for MongoDB
    doc = agent.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    
    await db.agents.insert_one(doc)
    return agent


@api_router.put("/agents/{agent_id}", response_model=Agent)
async def update_agent(agent_id: str, input: AgentUpdate):
    """Update an existing agent"""
    agent_dict = await db.agents.find_one({"id": agent_id}, {"_id": 0})
    if not agent_dict:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Update agent config
    agent_dict['config'] = input.config.model_dump()
    agent_dict['updated_at'] = datetime.now().isoformat()
    
    await db.agents.update_one(
        {"id": agent_id},
        {"$set": {
            "config": agent_dict['config'],
            "updated_at": agent_dict['updated_at']
        }}
    )
    
    # Convert datetime strings back to datetime objects for response
    if isinstance(agent_dict['created_at'], str):
        agent_dict['created_at'] = datetime.fromisoformat(agent_dict['created_at'])
    if isinstance(agent_dict['updated_at'], str):
        agent_dict['updated_at'] = datetime.fromisoformat(agent_dict['updated_at'])
    
    return Agent(**agent_dict)


@api_router.post("/agents/{agent_id}/deploy")
async def deploy_agent(agent_id: str, background_tasks: BackgroundTasks):
    """Deploy an agent"""
    agent_dict = await db.agents.find_one({"id": agent_id}, {"_id": 0})
    if not agent_dict:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Check if agent is in valid state for deployment
    if agent_dict['status'] in [AgentStatus.BUILDING, AgentStatus.DEPLOYING]:
        raise HTTPException(
            status_code=400,
            detail=f"Agent is already in {agent_dict['status']} state"
        )
    
    # Trigger build and deploy in background
    background_tasks.add_task(build_and_deploy_agent, agent_id)
    
    return {"message": "Deployment started", "agent_id": agent_id}


@api_router.post("/agents/{agent_id}/stop")
async def stop_agent(agent_id: str):
    """Stop a running agent"""
    agent_dict = await db.agents.find_one({"id": agent_id}, {"_id": 0})
    if not agent_dict:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    if isinstance(agent_dict['created_at'], str):
        agent_dict['created_at'] = datetime.fromisoformat(agent_dict['created_at'])
    if isinstance(agent_dict['updated_at'], str):
        agent_dict['updated_at'] = datetime.fromisoformat(agent_dict['updated_at'])
    
    agent = Agent(**agent_dict)
    
    if agent.status != AgentStatus.RUNNING:
        raise HTTPException(status_code=400, detail="Agent is not running")
    
    # Stop deployment
    await deployment_manager.stop(agent)
    
    # Update status
    await db.agents.update_one(
        {"id": agent_id},
        {"$set": {
            "status": AgentStatus.STOPPED,
            "updated_at": datetime.now().isoformat()
        }}
    )
    
    return {"message": "Agent stopped", "agent_id": agent_id}


@api_router.delete("/agents/{agent_id}")
async def delete_agent(agent_id: str):
    """Delete an agent"""
    agent_dict = await db.agents.find_one({"id": agent_id}, {"_id": 0})
    if not agent_dict:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    if isinstance(agent_dict['created_at'], str):
        agent_dict['created_at'] = datetime.fromisoformat(agent_dict['created_at'])
    if isinstance(agent_dict['updated_at'], str):
        agent_dict['updated_at'] = datetime.fromisoformat(agent_dict['updated_at'])
    
    agent = Agent(**agent_dict)
    
    # Stop if running
    if agent.status == AgentStatus.RUNNING:
        await deployment_manager.stop(agent)
    
    # Remove image if exists
    if agent.image_tag:
        try:
            await build_system.remove_image(agent.image_tag)
        except Exception as e:
            logger.warning(f"Failed to remove image: {str(e)}")
    
    # Delete from database
    await db.agents.delete_one({"id": agent_id})
    await db.build_logs.delete_many({"agent_id": agent_id})
    await db.deployment_logs.delete_many({"agent_id": agent_id})
    
    return {"message": "Agent deleted", "agent_id": agent_id}


@api_router.get("/agents", response_model=List[Agent])
async def list_agents():
    """List all agents"""
    agents = await db.agents.find({}, {"_id": 0}).to_list(1000)
    
    # Convert ISO string timestamps back to datetime objects
    for agent in agents:
        if isinstance(agent['created_at'], str):
            agent['created_at'] = datetime.fromisoformat(agent['created_at'])
        if isinstance(agent['updated_at'], str):
            agent['updated_at'] = datetime.fromisoformat(agent['updated_at'])
    
    return agents


@api_router.get("/agents/{agent_id}", response_model=Agent)
async def get_agent(agent_id: str):
    """Get a specific agent"""
    agent_dict = await db.agents.find_one({"id": agent_id}, {"_id": 0})
    if not agent_dict:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Convert ISO string timestamps back to datetime objects
    if isinstance(agent_dict['created_at'], str):
        agent_dict['created_at'] = datetime.fromisoformat(agent_dict['created_at'])
    if isinstance(agent_dict['updated_at'], str):
        agent_dict['updated_at'] = datetime.fromisoformat(agent_dict['updated_at'])
    
    return Agent(**agent_dict)


@api_router.get("/agents/{agent_id}/logs/build", response_model=List[BuildLog])
async def get_build_logs(agent_id: str, limit: int = 100):
    """Get build logs for an agent"""
    logs = await db.build_logs.find(
        {"agent_id": agent_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    # Convert ISO string timestamps back to datetime objects
    for log in logs:
        if isinstance(log['timestamp'], str):
            log['timestamp'] = datetime.fromisoformat(log['timestamp'])
    
    return logs


@api_router.get("/agents/{agent_id}/logs/deployment", response_model=List[DeploymentLog])
async def get_deployment_logs(agent_id: str, limit: int = 100):
    """Get deployment logs for an agent"""
    logs = await db.deployment_logs.find(
        {"agent_id": agent_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    # Convert ISO string timestamps back to datetime objects
    for log in logs:
        if isinstance(log['timestamp'], str):
            log['timestamp'] = datetime.fromisoformat(log['timestamp'])
    
    return logs


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


# @app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
