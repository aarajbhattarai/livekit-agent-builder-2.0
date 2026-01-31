import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";

export default function Settings() {
  const [livekit, setLivekit] = useState({
    url: process.env.REACT_APP_LIVEKIT_URL || "",
    apiKey: "",
    apiSecret: ""
  });

  const handleSave = () => {
    toast.success("Settings saved");
  };

  return (
    <div data-testid="settings-page">
      <div className="mb-8">
        <h1 className="font-manrope text-4xl sm:text-5xl font-bold tracking-tight mb-2">
          Settings
        </h1>
        <p className="text-muted-foreground text-base">
          Configure platform settings
        </p>
      </div>

      <div className="space-y-6 max-w-2xl">
        <Card className="bg-card border border-border">
          <CardHeader>
            <CardTitle className="font-manrope">LiveKit Configuration</CardTitle>
            <CardDescription>
              Configure your LiveKit server credentials
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label htmlFor="livekit-url">LiveKit URL</Label>
              <Input
                id="livekit-url"
                data-testid="livekit-url-input"
                value={livekit.url}
                onChange={(e) => setLivekit({ ...livekit, url: e.target.value })}
                placeholder="wss://your-livekit-server.com"
                className="bg-background border-input mt-1"
              />
            </div>
            <div>
              <Label htmlFor="livekit-api-key">API Key</Label>
              <Input
                id="livekit-api-key"
                data-testid="livekit-api-key-input"
                value={livekit.apiKey}
                onChange={(e) => setLivekit({ ...livekit, apiKey: e.target.value })}
                placeholder="API key"
                type="password"
                className="bg-background border-input mt-1"
              />
            </div>
            <div>
              <Label htmlFor="livekit-api-secret">API Secret</Label>
              <Input
                id="livekit-api-secret"
                data-testid="livekit-api-secret-input"
                value={livekit.apiSecret}
                onChange={(e) => setLivekit({ ...livekit, apiSecret: e.target.value })}
                placeholder="API secret"
                type="password"
                className="bg-background border-input mt-1"
              />
            </div>
            <Button
              onClick={handleSave}
              data-testid="save-settings-button"
              className="bg-primary text-primary-foreground hover:bg-primary/90"
            >
              Save Settings
            </Button>
          </CardContent>
        </Card>

        <Card className="bg-card border border-border">
          <CardHeader>
            <CardTitle className="font-manrope">Container Registry</CardTitle>
            <CardDescription>
              Configure your container registry settings
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label htmlFor="registry-url">Registry URL</Label>
              <Input
                id="registry-url"
                data-testid="registry-url-input"
                placeholder="myregistry.azurecr.io"
                className="bg-background border-input mt-1"
              />
            </div>
            <div>
              <Label htmlFor="registry-username">Username</Label>
              <Input
                id="registry-username"
                data-testid="registry-username-input"
                placeholder="Registry username"
                className="bg-background border-input mt-1"
              />
            </div>
            <div>
              <Label htmlFor="registry-password">Password</Label>
              <Input
                id="registry-password"
                data-testid="registry-password-input"
                type="password"
                placeholder="Registry password"
                className="bg-background border-input mt-1"
              />
            </div>
            <Button
              onClick={handleSave}
              data-testid="save-registry-button"
              className="bg-primary text-primary-foreground hover:bg-primary/90"
            >
              Save Registry
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
