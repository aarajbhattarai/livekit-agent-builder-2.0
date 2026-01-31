import { useState, useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { agentService } from "@/services/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { toast } from "sonner";
import { Save, Loader2 } from "lucide-react";

const LLM_PROVIDERS = {
  openai: [
    { value: "gpt-5.2", label: "GPT-5.2" },
    { value: "gpt-5.1", label: "GPT-5.1" },
    { value: "gpt-4.1-mini", label: "GPT-4.1 Mini" },
    { value: "gpt-4o", label: "GPT-4o" }
  ],
  anthropic: [
    { value: "claude-sonnet-4-5-20250929", label: "Claude Sonnet 4.5" },
    { value: "claude-4-sonnet-20250514", label: "Claude 4 Sonnet" },
    { value: "claude-haiku-4-5-20251001", label: "Claude Haiku 4.5" }
  ],
  gemini: [
    { value: "gemini-3-flash-preview", label: "Gemini 3 Flash" },
    { value: "gemini-3-pro-preview", label: "Gemini 3 Pro" },
    { value: "gemini-2.5-pro", label: "Gemini 2.5 Pro" }
  ]
};

const STT_PROVIDERS = {
  deepgram: [
    { value: "nova-2", label: "Nova 2" },
    { value: "nova-3-general", label: "Nova 3 General" }
  ],
  openai: [
    { value: "whisper-1", label: "Whisper 1" }
  ]
};

const TTS_PROVIDERS = {
  cartesia: [
    { value: "sonic-3", label: "Sonic 3" }
  ],
  elevenlabs: [
    { value: "eleven_turbo_v2", label: "Eleven Turbo V2" }
  ],
  openai: [
    { value: "tts-1", label: "TTS 1" },
    { value: "tts-1-hd", label: "TTS 1 HD" }
  ]
};

export default function AgentBuilder() {
  const { agentId } = useParams();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  const [config, setConfig] = useState({
    name: "",
    voice: {
      stt_provider: "deepgram",
      stt_model: "nova-2",
      tts_provider: "openai",
      tts_model: "tts-1",
      tts_voice: "alloy",
      language: "en-US"
    },
    llm: {
      provider: "openai",
      model: "gpt-4.1-mini",
      system_prompt: "You are a helpful AI assistant.",
      temperature: 0.7
    },
    tools: [],
    livekit: {
      room_prefix: "agent-"
    },
    deployment_target: "docker",
    registry_url: ""
  });

  useEffect(() => {
    if (agentId) {
      loadAgent();
    }
  }, [agentId]);

  const loadAgent = async () => {
    setLoading(true);
    try {
      const agent = await agentService.getAgent(agentId);
      setConfig(agent.config);
    } catch (error) {
      toast.error("Failed to load agent");
      navigate("/");
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    if (!config.name.trim()) {
      toast.error("Please enter an agent name");
      return;
    }

    setSaving(true);
    try {
      if (agentId) {
        await agentService.updateAgent(agentId, config);
        toast.success("Agent updated successfully");
      } else {
        const agent = await agentService.createAgent(config);
        toast.success("Agent created successfully");
        navigate(`/agents/${agent.id}`);
      }
    } catch (error) {
      toast.error(error.message || "Failed to save agent");
    } finally {
      setSaving(false);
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
    <div data-testid="agent-builder-page">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="font-manrope text-4xl sm:text-5xl font-bold tracking-tight mb-2">
            {agentId ? "Edit Agent" : "Create Agent"}
          </h1>
          <p className="text-muted-foreground text-base">
            Configure your voice agent settings
          </p>
        </div>
        <Button
          onClick={handleSave}
          disabled={saving}
          data-testid="save-agent-button"
          className="bg-primary text-primary-foreground hover:bg-primary/90"
        >
          {saving ? (
            <>
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              Saving...
            </>
          ) : (
            <>
              <Save className="w-4 h-4 mr-2" />
              Save Agent
            </>
          )}
        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="bg-card border border-border">
          <CardHeader>
            <CardTitle className="font-manrope">Basic Information</CardTitle>
            <CardDescription>Agent name and deployment settings</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label htmlFor="agent-name">Agent Name</Label>
              <Input
                id="agent-name"
                data-testid="agent-name-input"
                value={config.name}
                onChange={(e) => setConfig({ ...config, name: e.target.value })}
                placeholder="My Voice Agent"
                className="bg-background border-input mt-1"
              />
            </div>
            <div>
              <Label htmlFor="deployment-target">Deployment Target</Label>
              <Select
                value={config.deployment_target}
                onValueChange={(value) => setConfig({ ...config, deployment_target: value })}
              >
                <SelectTrigger id="deployment-target" data-testid="deployment-target-select" className="bg-background border-input mt-1">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="docker">Docker</SelectItem>
                  <SelectItem value="kubernetes">Kubernetes</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label htmlFor="room-prefix">LiveKit Room Prefix</Label>
              <Input
                id="room-prefix"
                data-testid="room-prefix-input"
                value={config.livekit.room_prefix}
                onChange={(e) => setConfig({
                  ...config,
                  livekit: { ...config.livekit, room_prefix: e.target.value }
                })}
                placeholder="agent-"
                className="bg-background border-input mt-1"
              />
            </div>
          </CardContent>
        </Card>

        <Card className="bg-card border border-border">
          <CardHeader>
            <CardTitle className="font-manrope">LLM Configuration</CardTitle>
            <CardDescription>Choose your language model</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label htmlFor="llm-provider">Provider</Label>
              <Select
                value={config.llm.provider}
                onValueChange={(value) => setConfig({
                  ...config,
                  llm: {
                    ...config.llm,
                    provider: value,
                    model: LLM_PROVIDERS[value][0].value
                  }
                })}
              >
                <SelectTrigger id="llm-provider" data-testid="llm-provider-select" className="bg-background border-input mt-1">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="openai">OpenAI</SelectItem>
                  <SelectItem value="anthropic">Anthropic</SelectItem>
                  <SelectItem value="gemini">Google Gemini</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label htmlFor="llm-model">Model</Label>
              <Select
                value={config.llm.model}
                onValueChange={(value) => setConfig({
                  ...config,
                  llm: { ...config.llm, model: value }
                })}
              >
                <SelectTrigger id="llm-model" data-testid="llm-model-select" className="bg-background border-input mt-1">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {LLM_PROVIDERS[config.llm.provider].map((model) => (
                    <SelectItem key={model.value} value={model.value}>
                      {model.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label htmlFor="temperature">Temperature</Label>
              <Input
                id="temperature"
                data-testid="temperature-input"
                type="number"
                min="0"
                max="2"
                step="0.1"
                value={config.llm.temperature}
                onChange={(e) => setConfig({
                  ...config,
                  llm: { ...config.llm, temperature: parseFloat(e.target.value) }
                })}
                className="bg-background border-input mt-1"
              />
            </div>
          </CardContent>
        </Card>

        <Card className="bg-card border border-border">
          <CardHeader>
            <CardTitle className="font-manrope">Speech-to-Text</CardTitle>
            <CardDescription>Configure STT settings</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label htmlFor="stt-provider">Provider</Label>
              <Select
                value={config.voice.stt_provider}
                onValueChange={(value) => setConfig({
                  ...config,
                  voice: {
                    ...config.voice,
                    stt_provider: value,
                    stt_model: STT_PROVIDERS[value][0].value
                  }
                })}
              >
                <SelectTrigger id="stt-provider" data-testid="stt-provider-select" className="bg-background border-input mt-1">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="deepgram">Deepgram</SelectItem>
                  <SelectItem value="openai">OpenAI Whisper</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label htmlFor="stt-model">Model</Label>
              <Select
                value={config.voice.stt_model}
                onValueChange={(value) => setConfig({
                  ...config,
                  voice: { ...config.voice, stt_model: value }
                })}
              >
                <SelectTrigger id="stt-model" data-testid="stt-model-select" className="bg-background border-input mt-1">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {STT_PROVIDERS[config.voice.stt_provider].map((model) => (
                    <SelectItem key={model.value} value={model.value}>
                      {model.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-card border border-border">
          <CardHeader>
            <CardTitle className="font-manrope">Text-to-Speech</CardTitle>
            <CardDescription>Configure TTS settings</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label htmlFor="tts-provider">Provider</Label>
              <Select
                value={config.voice.tts_provider}
                onValueChange={(value) => setConfig({
                  ...config,
                  voice: {
                    ...config.voice,
                    tts_provider: value,
                    tts_model: TTS_PROVIDERS[value][0].value
                  }
                })}
              >
                <SelectTrigger id="tts-provider" data-testid="tts-provider-select" className="bg-background border-input mt-1">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="openai">OpenAI</SelectItem>
                  <SelectItem value="cartesia">Cartesia</SelectItem>
                  <SelectItem value="elevenlabs">ElevenLabs</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label htmlFor="tts-model">Model</Label>
              <Select
                value={config.voice.tts_model}
                onValueChange={(value) => setConfig({
                  ...config,
                  voice: { ...config.voice, tts_model: value }
                })}
              >
                <SelectTrigger id="tts-model" data-testid="tts-model-select" className="bg-background border-input mt-1">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {TTS_PROVIDERS[config.voice.tts_provider].map((model) => (
                    <SelectItem key={model.value} value={model.value}>
                      {model.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label htmlFor="tts-voice">Voice</Label>
              <Input
                id="tts-voice"
                data-testid="tts-voice-input"
                value={config.voice.tts_voice}
                onChange={(e) => setConfig({
                  ...config,
                  voice: { ...config.voice, tts_voice: e.target.value }
                })}
                placeholder="alloy"
                className="bg-background border-input mt-1"
              />
            </div>
          </CardContent>
        </Card>

        <Card className="bg-card border border-border lg:col-span-2">
          <CardHeader>
            <CardTitle className="font-manrope">System Prompt</CardTitle>
            <CardDescription>Define your agent's behavior and personality</CardDescription>
          </CardHeader>
          <CardContent>
            <Textarea
              data-testid="system-prompt-textarea"
              value={config.llm.system_prompt}
              onChange={(e) => setConfig({
                ...config,
                llm: { ...config.llm, system_prompt: e.target.value }
              })}
              placeholder="You are a helpful AI assistant..."
              rows={10}
              className="bg-background border-input font-mono text-sm"
            />
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
