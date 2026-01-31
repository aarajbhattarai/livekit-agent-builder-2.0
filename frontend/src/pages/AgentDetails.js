import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { agentService } from "@/services/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { toast } from "sonner";
import { Play, Square, Edit, ArrowLeft, Loader2, AlertCircle } from "lucide-react";

const STATUS_COLORS = {
  DRAFT: "bg-zinc-500/10 text-zinc-500 border-zinc-500/20",
  BUILDING: "bg-amber-500/10 text-amber-500 border-amber-500/20",
  DEPLOYING: "bg-blue-500/10 text-blue-500 border-blue-500/20",
  RUNNING: "bg-emerald-500/10 text-emerald-500 border-emerald-500/20",
  FAILED: "bg-red-500/10 text-red-500 border-red-500/20",
  STOPPED: "bg-zinc-500/10 text-zinc-500 border-zinc-500/20"
};

export default function AgentDetails() {
  const { agentId } = useParams();
  const navigate = useNavigate();
  const [agent, setAgent] = useState(null);
  const [buildLogs, setBuildLogs] = useState([]);
  const [deploymentLogs, setDeploymentLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadAgent = async () => {
    try {
      const data = await agentService.getAgent(agentId);
      setAgent(data);
    } catch (error) {
      toast.error("Failed to load agent");
      navigate("/");
    }
  };

  const loadLogs = async () => {
    try {
      const [buildData, deployData] = await Promise.all([
        agentService.getBuildLogs(agentId),
        agentService.getDeploymentLogs(agentId)
      ]);
      setBuildLogs(buildData);
      setDeploymentLogs(deployData);
    } catch (error) {
      console.error("Failed to load logs:", error);
    }
  };

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      await loadAgent();
      await loadLogs();
      setLoading(false);
    };

    load();
    const interval = setInterval(() => {
      loadAgent();
      loadLogs();
    }, 5000);
    return () => clearInterval(interval);
  }, [agentId]);

  const handleDeploy = async () => {
    try {
      await agentService.deployAgent(agentId);
      toast.success("Deployment started");
      await loadAgent();
    } catch (error) {
      toast.error(error.message || "Failed to deploy agent");
    }
  };

  const handleStop = async () => {
    try {
      await agentService.stopAgent(agentId);
      toast.success("Agent stopped");
      await loadAgent();
    } catch (error) {
      toast.error(error.message || "Failed to stop agent");
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96" data-testid="loading-spinner">
        <Loader2 className="w-8 h-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  if (!agent) {
    return null;
  }

  return (
    <div data-testid="agent-details-page">
      <div className="mb-8">
        <Button
          variant="ghost"
          onClick={() => navigate("/")}
          data-testid="back-button"
          className="mb-4"
        >
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Dashboard
        </Button>
        
        <div className="flex items-start justify-between">
          <div>
            <div className="flex items-center gap-3 mb-2">
              <h1 className="font-manrope text-4xl sm:text-5xl font-bold tracking-tight">
                {agent.config.name}
              </h1>
              <Badge
                className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium border ${STATUS_COLORS[agent.status]}`}
                data-testid="agent-status-badge"
              >
                {agent.status === "BUILDING" || agent.status === "DEPLOYING" ? (
                  <Loader2 className="w-3 h-3 animate-spin" />
                ) : null}
                {agent.status}
              </Badge>
            </div>
            <p className="text-muted-foreground text-base">
              {agent.config.llm.provider} / {agent.config.llm.model}
            </p>
          </div>
          
          <div className="flex gap-2">
            {agent.status === "RUNNING" ? (
              <Button
                onClick={handleStop}
                data-testid="stop-agent-button"
                variant="outline"
              >
                <Square className="w-4 h-4 mr-2" />
                Stop
              </Button>
            ) : agent.status !== "BUILDING" && agent.status !== "DEPLOYING" ? (
              <Button
                onClick={handleDeploy}
                data-testid="deploy-agent-button"
                className="bg-primary text-primary-foreground hover:bg-primary/90"
              >
                <Play className="w-4 h-4 mr-2" />
                Deploy
              </Button>
            ) : null}
            <Button
              onClick={() => navigate(`/builder/${agentId}`)}
              data-testid="edit-agent-button"
              variant="outline"
            >
              <Edit className="w-4 h-4 mr-2" />
              Edit
            </Button>
          </div>
        </div>
      </div>

      {agent.error_message && (
        <Card className="bg-card border border-red-500/20 mb-6" data-testid="error-message">
          <CardContent className="flex items-start gap-3 py-4">
            <AlertCircle className="w-5 h-5 text-red-500 mt-0.5" />
            <div>
              <p className="font-medium text-red-500 mb-1">Deployment Error</p>
              <p className="text-sm text-red-400">{agent.error_message}</p>
            </div>
          </CardContent>
        </Card>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        <Card className="bg-card border border-border">
          <CardHeader>
            <CardTitle className="font-manrope text-base">Configuration</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div>
              <span className="text-muted-foreground">STT Provider:</span>{" "}
              <span className="font-medium">{agent.config.voice.stt_provider}</span>
            </div>
            <div>
              <span className="text-muted-foreground">STT Model:</span>{" "}
              <span className="font-medium">{agent.config.voice.stt_model}</span>
            </div>
            <div>
              <span className="text-muted-foreground">TTS Provider:</span>{" "}
              <span className="font-medium">{agent.config.voice.tts_provider}</span>
            </div>
            <div>
              <span className="text-muted-foreground">TTS Model:</span>{" "}
              <span className="font-medium">{agent.config.voice.tts_model}</span>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-card border border-border">
          <CardHeader>
            <CardTitle className="font-manrope text-base">Deployment</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div>
              <span className="text-muted-foreground">Target:</span>{" "}
              <span className="font-medium">{agent.config.deployment_target}</span>
            </div>
            {agent.image_tag && (
              <div>
                <span className="text-muted-foreground">Image:</span>{" "}
                <span className="font-medium font-mono text-xs">{agent.image_tag}</span>
              </div>
            )}
            {agent.deployment_id && (
              <div>
                <span className="text-muted-foreground">Deployment ID:</span>{" "}
                <span className="font-medium font-mono text-xs">{agent.deployment_id}</span>
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="bg-card border border-border">
          <CardHeader>
            <CardTitle className="font-manrope text-base">LiveKit</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div>
              <span className="text-muted-foreground">Room Prefix:</span>{" "}
              <span className="font-medium">{agent.config.livekit.room_prefix}</span>
            </div>
            <div>
              <span className="text-muted-foreground">Language:</span>{" "}
              <span className="font-medium">{agent.config.voice.language}</span>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card className="bg-card border border-border">
        <CardHeader>
          <CardTitle className="font-manrope">Logs</CardTitle>
          <CardDescription>View build and deployment logs</CardDescription>
        </CardHeader>
        <CardContent>
          <Tabs defaultValue="build" data-testid="logs-tabs">
            <TabsList className="grid w-full grid-cols-2">
              <TabsTrigger value="build" data-testid="build-logs-tab">Build Logs</TabsTrigger>
              <TabsTrigger value="deployment" data-testid="deployment-logs-tab">Deployment Logs</TabsTrigger>
            </TabsList>
            <TabsContent value="build" className="mt-4">
              <div
                className="bg-[#0c0c0c] border border-border rounded-lg p-4 font-mono text-xs overflow-y-auto h-96"
                data-testid="build-logs-viewer"
              >
                {buildLogs.length === 0 ? (
                  <div className="text-zinc-600">No build logs available</div>
                ) : (
                  buildLogs.slice().reverse().map((log) => (
                    <div key={log.id} className="mb-1">
                      <span className="text-zinc-600 mr-2 select-none">
                        {new Date(log.timestamp).toLocaleTimeString()}
                      </span>
                      <span className={log.level === "ERROR" ? "text-red-500" : "text-zinc-400"}>
                        [{log.level}] {log.message}
                      </span>
                    </div>
                  ))
                )}
              </div>
            </TabsContent>
            <TabsContent value="deployment" className="mt-4">
              <div
                className="bg-[#0c0c0c] border border-border rounded-lg p-4 font-mono text-xs overflow-y-auto h-96"
                data-testid="deployment-logs-viewer"
              >
                {deploymentLogs.length === 0 ? (
                  <div className="text-zinc-600">No deployment logs available</div>
                ) : (
                  deploymentLogs.slice().reverse().map((log) => (
                    <div key={log.id} className="mb-1">
                      <span className="text-zinc-600 mr-2 select-none">
                        {new Date(log.timestamp).toLocaleTimeString()}
                      </span>
                      <span className={log.level === "ERROR" ? "text-red-500" : "text-zinc-400"}>
                        [{log.level}] {log.message}
                      </span>
                    </div>
                  ))
                )}
              </div>
            </TabsContent>
          </Tabs>
        </CardContent>
      </Card>
    </div>
  );
}
