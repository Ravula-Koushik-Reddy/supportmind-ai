const BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

async function request(path, options = {}) {
  const url = `${BASE_URL}${path}`;
  const res = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text || "Unexpected server response." };
  }

  if (!res.ok) {
    const err = new Error(data?.detail || `Request failed with HTTP ${res.status}`);
    err.status = res.status;
    err.payload = data;
    throw err;
  }
  return data;
}

export const api = {
  health: () => request("/api/health"),

  listCustomers: () => request("/api/customers"),
  createCustomer: (payload) =>
    request("/api/customers", { method: "POST", body: JSON.stringify(payload) }),
  getCustomer: (customerId) => request(`/api/customers/${customerId}`),

  createTicket: (customerId, payload) =>
    request(`/api/customers/${customerId}/tickets`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listMessages: (ticketId) => request(`/api/tickets/${ticketId}/messages`),
  sendChat: (ticketId, payload) =>
    request(`/api/tickets/${ticketId}/chat`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  resolveTicket: (ticketId, payload) =>
    request(`/api/tickets/${ticketId}/resolve`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listMemoryActivity: (customerId, limit = 50) =>
    request(`/api/customers/${customerId}/memory-activity?limit=${limit}`),
  listMemories: (customerId) =>
    request(`/api/customers/${customerId}/memories?limit=100`),
  searchMemories: (customerId, query, budget = "low") =>
    request(`/api/customers/${customerId}/memories/search`, {
      method: "POST",
      body: JSON.stringify({ query, budget, max_tokens: 1024 }),
    }),
  reflectMemories: (customerId, query) =>
    request(`/api/customers/${customerId}/memories/reflect`, {
      method: "POST",
      body: JSON.stringify(query ? { query } : {}),
    }),
  deleteMemories: (customerId) =>
    request(`/api/customers/${customerId}/memories`, { method: "DELETE" }),
};
