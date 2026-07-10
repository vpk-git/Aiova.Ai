from typing import TypedDict, List, Dict, Any

class AgentState(TypedDict):
    user_goal: str
    messages: List[Dict[str, Any]] # Conversation history
    structured_context: Dict[str, Any] # Extracted CRM fields and operational context
    step_count: int # Guards against infinite loops
    execution_errors: List[str] # Logs for errors, warnings, trace logs
