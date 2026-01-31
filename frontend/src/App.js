import { BrowserRouter, Routes, Route } from "react-router-dom";
import Dashboard from "@/pages/Dashboard";
import AgentBuilder from "@/pages/AgentBuilder";
import AgentDetails from "@/pages/AgentDetails";
import Settings from "@/pages/Settings";
import Layout from "@/components/Layout";
import { Toaster } from "@/components/ui/sonner";
import "@/App.css";

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/builder" element={<AgentBuilder />} />
            <Route path="/builder/:agentId" element={<AgentBuilder />} />
            <Route path="/agents/:agentId" element={<AgentDetails />} />
            <Route path="/settings" element={<Settings />} />
          </Routes>
        </Layout>
      </BrowserRouter>
      <Toaster />
    </div>
  );
}

export default App;
