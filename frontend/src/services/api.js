const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const handleResponse = async (response) => {
  if (!response.ok) {
    const error = await response.json().catch(() => ({
      detail: response.statusText
    }));
    throw new Error(error.detail || 'Request failed');
  }
  return response.json();
};

export const agentService = {
  async listAgents() {
    const response = await fetch(`${API}/agents`);
    return handleResponse(response);
  },

  async getAgent(agentId) {
    const response = await fetch(`${API}/agents/${agentId}`);
    return handleResponse(response);
  },

  async createAgent(config) {
    const response = await fetch(`${API}/agents`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ config })
    });
    return handleResponse(response);
  },

  async updateAgent(agentId, config) {
    const response = await fetch(`${API}/agents/${agentId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ config })
    });
    return handleResponse(response);
  },

  async deployAgent(agentId) {
    const response = await fetch(`${API}/agents/${agentId}/deploy`, {
      method: 'POST'
    });
    return handleResponse(response);
  },

  async stopAgent(agentId) {
    const response = await fetch(`${API}/agents/${agentId}/stop`, {
      method: 'POST'
    });
    return handleResponse(response);
  },

  async deleteAgent(agentId) {
    const response = await fetch(`${API}/agents/${agentId}`, {
      method: 'DELETE'
    });
    return handleResponse(response);
  },

  async getBuildLogs(agentId, limit = 100) {
    const response = await fetch(`${API}/agents/${agentId}/logs/build?limit=${limit}`);
    return handleResponse(response);
  },

  async getDeploymentLogs(agentId, limit = 100) {
    const response = await fetch(`${API}/agents/${agentId}/logs/deployment?limit=${limit}`);
    return handleResponse(response);
  }
};
