import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { agentService } from "@/services/api";
import { Play, Square, Trash2, Edit, Loader2, AlertCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";

const STATUS_COLORS = {
  DRAFT: "bg-zinc-500/10 text-zinc-500 border-zinc-500/20",
  BUILDING: "bg-amber-500/10 text-amber-500 border-amber-500/20",
  DEPLOYING: "bg-blue-500/10 text-blue-500 border-blue-500/20",
  RUNNING: "bg-emerald-500/10 text-emerald-500 border-emerald-500/20",
  FAILED: "bg-red-500/10 text-red-500 border-red-500/20",
  STOPPED: "bg-zinc-500/10 text-zinc-500 border-zinc-500/20"
};

const STATUS_ICONS = {
  BUILDING: <Loader2 className="w-3 h-3 animate-spin" />,
  DEPLOYING: <Loader2 className="w-3 h-3 animate-spin" />,
  RUNNING: <Play className="w-3 h-3" />,
  FAILED: <AlertCircle className="w-3 h-3" />
};

export default function Dashboard() {
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  const loadAgents = async () => {
    try {
      const data = await agentService.listAgents();
      setAgents(data);
    } catch (error) {
      toast.error("Failed to load agents");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAgents();
    const interval = setInterval(loadAgents, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleDeploy = async (agentId) => {
    try {
      await agentService.deployAgent(agentId);
      toast.success("Deployment started");
      loadAgents();
    } catch (error) {
      toast.error(error.message || "Failed to deploy agent");
    }
  };

  const handleStop = async (agentId) => {
    try {
      await agentService.stopAgent(agentId);
      toast.success("Agent stopped");
      loadAgents();
    } catch (error) {
      toast.error(error.message || "Failed to stop agent");
    }
  };

  const handleDelete = async (agentId) => {
    if (!window.confirm("Are you sure you want to delete this agent?")) {
      return;
    }
    try {
      await agentService.deleteAgent(agentId);
      toast.success("Agent deleted");
      loadAgents();
    } catch (error) {
      toast.error(error.message || "Failed to delete agent");
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96" data-testid="loading-spinner">
        <Loader2 className="w-8 h-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div data-testid="dashboard-page">
      <div className="mb-8">
        <h1 className="font-manrope text-4xl sm:text-5xl font-bold tracking-tight mb-2">
          Voice Agents
        </h1>
        <p className="text-muted-foreground text-base">
          Build, deploy, and manage AI voice agents
        </p>
      </div>

      {agents.length === 0 ? (
        <Card className="bg-card border border-border" data-testid="empty-state">
          <CardContent className="flex flex-col items-center justify-center py-16">
            <div className="text-center">
              <h3 className="font-manrope text-xl font-semibold mb-2">
                No agents yet
              </h3>
              <p className="text-muted-foreground mb-6">
                Create your first voice agent to get started
              </p>
              <Button
                onClick={() => navigate("/builder")}
                data-testid="create-first-agent-button"
                className="bg-primary text-primary-foreground hover:bg-primary/90"
              >
                <Play className="w-4 h-4 mr-2" />
                Create Agent
              </Button>
            </div>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6" data-testid="agents-grid">
          {agents.map((agent) => (
            <Card
              key={agent.id}
              data-testid={`agent-card-${agent.id}`}
              className="bg-card border border-border hover:border-zinc-700 transition-colors duration-200 flex flex-col"
            >
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <CardTitle className="font-manrope text-lg mb-2">
                      {agent.config.name}
                    </CardTitle>
                    <CardDescription className="text-sm">
                      {agent.config.llm.provider} / {agent.config.llm.model}
                    </CardDescription>
                  </div>
                  <Badge
                    className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium border ${STATUS_COLORS[agent.status]}`}
                    data-testid={`agent-status-${agent.id}`}
                  >
                    {STATUS_ICONS[agent.status]}
                    {agent.status}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="flex-1 flex flex-col">
                <div className="space-y-2 mb-4 flex-1">
                  <div className="text-xs">
                    <span className="text-muted-foreground">STT:</span>{" "}
                    <span className="font-medium">{agent.config.voice.stt_provider}</span>
                  </div>
                  <div className="text-xs">
                    <span className="text-muted-foreground">TTS:</span>{" "}
                    <span className="font-medium">{agent.config.voice.tts_provider}</span>
                  </div>
                  <div className="text-xs">
                    <span className="text-muted-foreground">Target:</span>{" "}
                    <span className="font-medium">{agent.config.deployment_target}</span>
                  </div>
                </div>
                {agent.error_message && (
                  <div className="mb-4 p-2 bg-red-500/10 border border-red-500/20 rounded text-xs text-red-500" data-testid={`agent-error-${agent.id}`}>
                    {agent.error_message}
                  </div>
                )}
                <div className="flex gap-2 pt-4 border-t border-border">
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => navigate(`/agents/${agent.id}`)}
                    data-testid={`view-agent-${agent.id}`}
                    className="flex-1"
                  >
                    View
                  </Button>
                  {agent.status === "RUNNING" ? (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleStop(agent.id)}
                      data-testid={`stop-agent-${agent.id}`}
                    >
                      <Square className="w-4 h-4" />
                    </Button>
                  ) : agent.status !== "BUILDING" && agent.status !== "DEPLOYING" ? (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleDeploy(agent.id)}
                      data-testid={`deploy-agent-${agent.id}`}
                    >
                      <Play className="w-4 h-4" />
                    </Button>
                  ) : null}
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => navigate(`/builder/${agent.id}`)}
                    data-testid={`edit-agent-${agent.id}`}
                  >
                    <Edit className="w-4 h-4" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleDelete(agent.id)}
                    data-testid={`delete-agent-${agent.id}`}
                    className="text-destructive hover:text-destructive"
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
