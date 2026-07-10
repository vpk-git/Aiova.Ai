from pydantic import BaseModel, EmailStr
from typing import List, Dict, Any, Optional
from datetime import date, datetime

# HCP schemas
class HCPBase(BaseModel):
    name: str
    specialty: Optional[str] = None
    institution: Optional[str] = None
    city: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None

class HCPCreate(HCPBase):
    pass

class HCPResponse(HCPBase):
    id: int

    class Config:
        from_attributes = True

# Interaction schemas
class InteractionBase(BaseModel):
    hcp_id: int
    rep_id: str
    interaction_type: str
    interaction_date: date
    products_discussed: Optional[List[str]] = None
    samples_dropped: Optional[List[str]] = None
    key_discussion_points: Optional[str] = None
    sentiment: Optional[str] = None
    next_steps: Optional[str] = None
    follow_up_date: Optional[date] = None
    source: Optional[str] = "Form UI"

class InteractionCreate(InteractionBase):
    pass

class InteractionResponse(InteractionBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Interaction Edit Request
class InteractionEditRequest(BaseModel):
    change_description: str

# Audit Log schemas
class InteractionAuditLogResponse(BaseModel):
    id: int
    interaction_id: int
    changed_field: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    changed_at: datetime

    class Config:
        from_attributes = True

# Agent API schemas
class AgentRunRequest(BaseModel):
    session_id: str
    user_goal: str
    message: Optional[str] = None

class AgentRunResponse(BaseModel):
    session_id: str
    user_goal: str
    messages: List[Dict[str, Any]]
    structured_context: Dict[str, Any]
    step_count: int
    execution_errors: List[str]
