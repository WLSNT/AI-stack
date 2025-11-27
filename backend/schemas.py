from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

class TeamConfig(BaseModel):
    manager_model: str = "GPT-4o-mini"
    employee_model: str = "GPT-4o-mini"
    prompter_model: str = "GPT-4o-mini"
    manager_thinking_budget: int = 500  # tokens, 0 = unlimited
    employee_thinking_budget: int = 500  # tokens, 0 = unlimited
    prompter_thinking_budget: int = 500  # tokens, 0 = unlimited
    max_iterations: int = 2  # Maximum clarification rounds
    summary_model: str = "GPT-4o-mini"

class MessageBase(BaseModel):
    role: str
    content: str

class MessageCreate(MessageBase):
    pass

class Message(MessageBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class TeamLog(BaseModel):
    id: int
    source: str
    target: str
    content: str
    timestamp: datetime

    class Config:
        from_attributes = True

class SessionBase(BaseModel):
    name: Optional[str] = "New Chat"
    is_pinned: bool = False
    config: TeamConfig

class SessionCreate(SessionBase):
    pass

class SessionUpdate(BaseModel):
    name: Optional[str] = None
    is_pinned: Optional[bool] = None



class Session(SessionBase):
    id: int
    created_at: datetime
    messages: List[Message] = []
    logs: List[TeamLog] = []

    class Config:
        from_attributes = True

class ChatRequest(BaseModel):
    message: str
