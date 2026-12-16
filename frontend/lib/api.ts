import type {
  BankIsolationItem,
  BazaarIntelligenceResponse,
  BriefingResponse,
  ChatResponse,
  CustomerDetail,
  CustomerSummary,
  DashboardOrdersResponse,
  DatasetsResponse,
  HealthResponse,
  MemoryItem,
  OrderItem,
  PublicPromiseOut,
  ReflectResponse,
  ReturnIntelligenceResponse,
  RuleItem,
  SampleMessage,
  Shop,
  ShopShieldResponse,
  SimCompareResponse,
  StaffMember,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8010";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) detail = String(data.detail);
    } catch {
      // ignore json parse error
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => apiFetch<HealthResponse>("/health"),
  shops: () => apiFetch<Shop[]>("/shops"),
  staff: (shopId: string) => apiFetch<StaffMember[]>(`/staff?shop_id=${encodeURIComponent(shopId)}`),
  samples: () => apiFetch<SampleMessage[]>("/samples"),

  chat: (shopId: string, message: string, referenceDate?: string) =>
    apiFetch<ChatResponse>("/chat", {
      method: "POST",
      body: JSON.stringify({
        shop_id: shopId,
        message,
        ...(referenceDate ? { reference_date: referenceDate } : {}),
      }),
    }),

  transcribeVoice: async (blob: Blob, language: string) => {
    const fd = new FormData();
    fd.append("audio", blob, "voice.webm");
    fd.append("language", language);
    return apiFetch<{ transcript: string; language: string; confidence_note: string; provider: string }>(
      "/voice/transcribe",
      { method: "POST", body: fd }
    );
  },

  createOrder: (payload: Record<string, unknown>) =>
    apiFetch<OrderItem>("/orders", { method: "POST", body: JSON.stringify(payload) }),

  updateOrderOutcome: (orderId: string, payload: Record<string, unknown>) =>
    apiFetch<OrderItem>(`/orders/${encodeURIComponent(orderId)}/outcome`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  orders: (shopId: string, status?: string) =>
    apiFetch<DashboardOrdersResponse>(
      `/orders?shop_id=${encodeURIComponent(shopId)}${status ? `&status=${encodeURIComponent(status)}` : ""}`
    ),

  publicPromise: (token: string) => apiFetch<PublicPromiseOut>(`/orders/public/${encodeURIComponent(token)}`),

  customers: (shopId: string) =>
    apiFetch<CustomerSummary[]>(`/customers?shop_id=${encodeURIComponent(shopId)}`),

  customerDetail: (customerId: string) =>
    apiFetch<CustomerDetail>(`/customers/${encodeURIComponent(customerId)}`),

  reflect: (shopId: string) =>
    apiFetch<ReflectResponse>(`/reflect?shop_id=${encodeURIComponent(shopId)}`, { method: "POST" }),

  rules: (shopId: string) => apiFetch<RuleItem[]>(`/rules?shop_id=${encodeURIComponent(shopId)}`),

  patchRule: (ruleId: string, payload: { status?: string; text?: string }) =>
    apiFetch<RuleItem>(`/rules/${encodeURIComponent(ruleId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  memories: (shopId: string, q?: string, customerId?: string) => {
    const params = new URLSearchParams({ shop_id: shopId });
    if (q) params.set("q", q);
    if (customerId) params.set("customer_id", customerId);
    return apiFetch<MemoryItem[]>(`/memories?${params.toString()}`);
  },

  patchMemory: (memoryId: string, text: string) =>
    apiFetch<MemoryItem>(`/memories/${encodeURIComponent(memoryId)}`, {
      method: "PATCH",
      body: JSON.stringify({ text }),
    }),

  deleteMemory: (memoryId: string) =>
    apiFetch<{ deleted: boolean; memory_id: string }>(`/memories/${encodeURIComponent(memoryId)}`, {
      method: "DELETE",
    }),

  syncMemories: (shopId: string) =>
    apiFetch<{ synced: number }>(`/memories/sync?shop_id=${encodeURIComponent(shopId)}`, { method: "POST" }),

  runSim: (shopId: string, seed = 42, numOrders = 40) =>
    apiFetch<SimCompareResponse>("/sim/run", {
      method: "POST",
      body: JSON.stringify({ shop_id: shopId, mode: "both", seed, num_orders: numOrders }),
    }),

  compareSim: (shopId: string, seed = 42, numOrders = 40) =>
    apiFetch<SimCompareResponse>(`/sim/compare?shop_id=${encodeURIComponent(shopId)}&seed=${seed}&num_orders=${numOrders}`),

  briefing: (shopId: string) => apiFetch<BriefingResponse>(`/briefing?shop_id=${encodeURIComponent(shopId)}`),
  bankIsolation: () => apiFetch<BankIsolationItem[]>("/banks/isolation"),

  returns: (shopId: string) =>
    apiFetch<ReturnIntelligenceResponse>(`/returns?shop_id=${encodeURIComponent(shopId)}`),
  logReturn: (payload: Record<string, unknown>) =>
    apiFetch<{ id: string; retained: boolean; text: string }>("/returns", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  bazaar: (shopId: string) =>
    apiFetch<BazaarIntelligenceResponse>(`/bazaar?shop_id=${encodeURIComponent(shopId)}`),
  addBazaarEvent: (payload: Record<string, unknown>) =>
    apiFetch<{ id: string; retained: boolean; text: string }>("/bazaar/events", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  shield: (shopId: string) =>
    apiFetch<ShopShieldResponse>(`/shield?shop_id=${encodeURIComponent(shopId)}`),
  scanShield: (shopId: string) =>
    apiFetch<ShopShieldResponse>(`/shield/scan?shop_id=${encodeURIComponent(shopId)}`, { method: "POST" }),
  addShieldEntry: (payload: Record<string, unknown>) =>
    apiFetch<ShopShieldResponse>("/shield/entries", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  resolveShieldAlert: (alertId: string, status: string, resolved_note: string) =>
    apiFetch<{ id: string; status: string; resolved_note: string }>(
      `/shield/alerts/${encodeURIComponent(alertId)}`,
      {
        method: "PATCH",
        body: JSON.stringify({ status, resolved_note }),
      }
    ),

  datasets: () => apiFetch<DatasetsResponse>("/datasets"),
};
