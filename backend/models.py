"""Pydantic request/response models for the MemoryDesk API."""
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class Customer(BaseModel):
    id: str
    name: str
    company: str
    plan: str  # "Free" | "Pro" | "Enterprise"


class CustomerCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    company: str = Field(min_length=1, max_length=120)
    plan: Literal["Free", "Pro", "Enterprise"]


class ChatRequest(BaseModel):
    customer_id: str
    message: str
    memory_enabled: bool = True


class ReplyComparisonRequest(BaseModel):
    customer_id: str
    message: str = Field(min_length=1, max_length=4000)


class MemorySnippet(BaseModel):
    id: Optional[str] = None
    text: str
    type: Optional[str] = None  # world | experience | observation | mental_model
    source: Optional[str] = None
    date: Optional[str] = None
    pinned: bool = False
    editable: bool = True


class MemoryEditRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class MemoryPinRequest(BaseModel):
    pinned: bool


class ChatResponse(BaseModel):
    reply: str
    memory_enabled: bool
    recalled_memories: List[MemorySnippet] = Field(default_factory=list)
    memory_count_for_customer: int = 0


class MemoryListResponse(BaseModel):
    customer_id: str
    memories: List[MemorySnippet]


class ReplyComparisonResponse(BaseModel):
    with_memory: str
    without_memory: str
    recalled_memories: List[MemorySnippet] = Field(default_factory=list)
