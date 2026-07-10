from typing import Dict
from backend.app.state import AgentState

# Simple in-memory session database mapping session_id -> AgentState dictionary
session_store: Dict[str, AgentState] = {}

def get_session_state(session_id: str) -> AgentState:
    """Retrieves session state from memory or initializes a clean context state."""
    if session_id not in session_store:
        session_store[session_id] = {
            "user_goal": "",
            "messages": [],
            "structured_context": {},
            "step_count": 0,
            "execution_errors": []
        }
    return session_store[session_id]

def update_session_state(session_id: str, state: AgentState) -> None:
    """Saves the current state of an agent execution graph into the session cache."""
    session_store[session_id] = state

def clear_session_state(session_id: str) -> None:
    """Clears the chat history and caches for a clean session restart."""
    if session_id in session_store:
        del session_store[session_id]
