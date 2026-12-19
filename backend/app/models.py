"""Pydantic request and response schemas."""

from typing import Any, Literal

from pydantic import BaseModel, Field

PlanTier = Literal["Starter", "Pro", "Enterprise"]
TicketStatus = Literal["open", "resolved", "escalated"]
MessageRole = Literal["customer", "agent", "system"]
MemoryMode = Literal["on", "off"]


class HealthResponse(BaseModel):
    status: str
    database_ok: bool
    hindsight_configured: bool
    hindsight_base_url: str
    groq_configured: bool
    primary_model: str
    fallback_model: str
    shared_playbook_enabled: bool


class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    company: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=200)
    plan_tier: PlanTier = "Pro"


class CustomerOut(BaseModel):
    id: str
    name: str
    company: str
    email: str
    plan_tier: str
    hindsight_bank_id: str
    created_at: str
    ticket_count: int = 0
    interaction_count: int = 0


class TicketCreate(BaseModel):
    subject: str = Field(..., min_length=1, max_length=200)
    category: str = Field(default="general", min_length=1, max_length=60)


class TicketUpdate(BaseModel):
    status: TicketStatus


class TicketOut(BaseModel):
    id: int
    customer_id: str
    interaction_number: int
    subject: str
    category: str
    status: str
    created_at: str
    updated_at: str


class CustomerDetailOut(CustomerOut):
    tickets: list[TicketOut] = Field(default_factory=list)


class MessageCreate(BaseModel):
    role: MessageRole = "customer"
    content: str = Field(..., min_length=1, max_length=8000)
    memory_mode: MemoryMode = "on"


class MessageOut(BaseModel):
    id: int
    ticket_id: int
    role: str
    content: str
    memory_mode: str
    model_used: str | None = None
    recalled: list[dict[str, Any]] = Field(default_factory=list)
    retained_flag: bool = False
    redacted_flag: bool = False
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    created_at: str


class MemoryActivityOut(BaseModel):
    id: int
    customer_id: str
    ticket_id: int | None = None
    bank_id: str
    operation: str
    status: str
    latency_ms: int | None = None
    item_count: int | None = None
    payload_preview: str | None = None
    error_message: str | None = None
    created_at: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=8000)
    memory_mode: MemoryMode = "on"
    outcome_hint: str | None = Field(default=None, max_length=500)
    retain_turn: bool = True


class ChatResponse(BaseModel):
    customer_message: MessageOut
    agent_message: MessageOut
    retain_status: str
    redacted_categories: list[str] = Field(default_factory=list)
    failed_fix_memories: list[str] = Field(default_factory=list)
    fallback_used: bool = False
    llm_error: str | None = None
    activity_events: list[MemoryActivityOut] = Field(default_factory=list)


class ResolveTicketRequest(BaseModel):
    status: TicketStatus = "resolved"
    outcome: Literal["worked", "failed", "escalated"] = "worked"
    summary: str = Field(..., min_length=3, max_length=1000)


class ResolveTicketResponse(BaseModel):
    ticket_id: int
    status: str
    retained: bool
    redacted: bool
    activity_event: MemoryActivityOut


class MemoryItemOut(BaseModel):
    id: str
    text: str
    type: str | None = None
    state: str | None = None
    context: str | None = None
    mentioned_at: str | None = None
    occurred_start: str | None = None
    date: str | None = None
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, str] = Field(default_factory=dict)
    proof_count: int | None = None


class MemoryListResponse(BaseModel):
    bank_id: str
    total: int
    items: list[MemoryItemOut] = Field(default_factory=list)
    latency_ms: int


class MemorySearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    budget: Literal["low", "mid", "high"] | None = None
    max_tokens: int = Field(default=1024, ge=128, le=4096)


class MemorySearchResponse(BaseModel):
    bank_id: str
    query: str
    results: list[dict[str, Any]] = Field(default_factory=list)
    latency_ms: int


class MemoryReflectRequest(BaseModel):
    query: str = Field(
        default="Summarize this customer's recurring issues, environment, what failed, what worked, and communication preferences.",
        min_length=3,
        max_length=500,
    )


class MemoryReflectResponse(BaseModel):
    bank_id: str
    query: str
    text: str
    abstained: bool = False
    latency_ms: int


class MemoryDeleteResponse(BaseModel):
    bank_id: str
    deleted: bool
    latency_ms: int

