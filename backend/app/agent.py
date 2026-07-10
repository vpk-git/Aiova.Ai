import os
import json
import logging
from typing import List, Dict, Any, Literal, Optional

from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq

from backend.app.state import AgentState
from backend.app.tools import (
    get_llm,
    log_interaction_tool,
    edit_interaction_tool,
    get_hcp_profile_tool,
    schedule_followup_tool,
    summarize_interaction_history_tool
)

logger = logging.getLogger(__name__)

# Define LangChain Tools for LLM binding
@tool
def log_interaction(
    hcp_name: str,
    rep_id: str,
    interaction_type: str,
    products_discussed: List[str],
    samples_dropped: List[str],
    key_discussion_points: str,
    sentiment: str,
    next_steps: str,
    follow_up_date: Optional[str] = None
) -> str:
    """Log a new healthcare professional (HCP) interaction record to the database."""
    res = log_interaction_tool(
        hcp_name=hcp_name,
        rep_id=rep_id,
        interaction_type=interaction_type,
        products_discussed=products_discussed,
        samples_dropped=samples_dropped,
        key_discussion_points=key_discussion_points,
        sentiment=sentiment,
        next_steps=next_steps,
        follow_up_date=follow_up_date,
        source="Chat Agent"
    )
    return json.dumps(res)

@tool
def edit_interaction(
    interaction_id: int,
    change_description: str
) -> str:
    """Modify details of an existing logged interaction based on a text description."""
    res = edit_interaction_tool(interaction_id=interaction_id, change_description=change_description)
    return json.dumps(res)

@tool
def get_hcp_profile(
    hcp_id: Optional[int] = None,
    hcp_name: Optional[str] = None
) -> str:
    """Retrieve profile details of an HCP, along with their last 3 logged interactions."""
    res = get_hcp_profile_tool(hcp_id=hcp_id, hcp_name=hcp_name)
    return json.dumps(res)

@tool
def schedule_followup(
    interaction_id: int,
    next_steps: str,
    follow_up_date: str
) -> str:
    """Set or update the next follow-up action items and deadline date (YYYY-MM-DD) for an interaction."""
    res = schedule_followup_tool(interaction_id=interaction_id, next_steps=next_steps, follow_up_date=follow_up_date)
    return json.dumps(res)

@tool
def summarize_interaction_history(
    hcp_id: int
) -> str:
    """Generate an AI-powered strategic summary of all logged interaction history for a given HCP."""
    res = summarize_interaction_history_tool(hcp_id=hcp_id)
    return json.dumps(res)

# List of bound tools
crm_tools = [
    log_interaction,
    edit_interaction,
    get_hcp_profile,
    schedule_followup,
    summarize_interaction_history
]
tools_dict = {t.name: t for t in crm_tools}

# Node 1: Validation Guardrail Node
def guardrail_node(state: AgentState) -> AgentState:
    """Validates inputs for safety and alignment with pharma field rep guidelines."""
    goal = state.get("user_goal", "")
    errors = list(state.get("execution_errors", []))
    
    # Run guard checks: simple safety validations
    blacklist = ["hack", "bypass", "delete database", "drop table", "truncate"]
    violated = [word for word in blacklist if word in goal.lower()]
    
    if violated:
        msg = f"Guardrail Alert: Input contains forbidden phrases ({', '.join(violated)})."
        errors.append(msg)
        state["execution_errors"] = errors
        state["messages"].append({
            "role": "assistant",
            "content": f"Safety Violation: I cannot execute requests containing administration commands. Please rephrase."
        })
    return state

# Node 2: Agent Planner/Executor Node
def agent_node(state: AgentState) -> AgentState:
    """Increments step counts and determines the next tool invocation or final response."""
    # Loop Guard Count Check
    step = state.get("step_count", 0) + 1
    state["step_count"] = step
    
    if step > 20:
        state["execution_errors"].append("Guard limit reached: Maximum 20 iterations exceeded. Terminating.")
        state["messages"].append({
            "role": "assistant",
            "content": "I apologize, but I have reached my maximum execution limit (20 steps) to prevent infinite loops. Terminating search."
        })
        return state

    goal = state.get("user_goal", "")
    messages_history = state.get("messages", [])
    
    # 1. Groq Mode
    llm = get_llm()
    if llm:
        # Construct messages history for LangChain
        lc_messages = []
        # System instructions
        lc_messages.append(HumanMessage(
            content=f"You are a pharma CRM sales rep AI assistant. You help log and manage interactions with HCPs.\n"
                    f"Current user goal: {goal}\n"
                    f"Use your tools to find profile information, log interactions, modify logs, or summarize histories.\n"
                    f"Output details clearly. When tool calls return a success status, explain what happened in plain text.\n"
                    f"If a tool asks for a clarification (e.g. ambiguous HCP), relay the option/matches to the user."
        ))
        
        # Format existing history
        for m in messages_history:
            role = m.get("role")
            content = m.get("content", "")
            if role == "user":
                lc_messages.append(HumanMessage(content=content))
            elif role == "assistant":
                # Check if it was a tool call
                tool_calls = m.get("tool_calls")
                if tool_calls:
                    lc_messages.append(AIMessage(content=content, tool_calls=tool_calls))
                else:
                    lc_messages.append(AIMessage(content=content))
            elif role == "tool":
                lc_messages.append(ToolMessage(content=content, tool_call_id=m.get("tool_call_id", "")))

        # Bind tools to Groq
        llm_with_tools = llm.bind_tools(crm_tools)
        try:
            response = llm_with_tools.invoke(lc_messages)
            
            # Serialize tool calls back to dict
            tool_calls_dict = []
            if response.tool_calls:
                for tc in response.tool_calls:
                    tool_calls_dict.append({
                        "name": tc["name"],
                        "args": tc["args"],
                        "id": tc["id"]
                    })
            
            # Append AIMessage
            state["messages"].append({
                "role": "assistant",
                "content": response.content,
                "tool_calls": tool_calls_dict if tool_calls_dict else None
            })
            
            # Record context
            if response.content:
                state["structured_context"]["last_response"] = response.content
            return state

        except Exception as le:
            state["execution_errors"].append(f"LLM Call Error: {str(le)}. Falling back to offline simulator.")
            llm = None # Trigger fallback below

    # 2. Rule-Based/Mock Mode Fallback (Offline)
    if not llm:
        goal_lower = goal.lower()
        
        # Check tool execution based on keywords
        if "log" in goal_lower or "visit" in goal_lower or "interaction" in goal_lower:
            # Simulate parsing variables using simple substring lookups
            hcp_name = "Smith"
            for word in goal.split():
                if word.startswith("Dr."):
                    hcp_name = word.replace("Dr.", "").replace(",", "").replace(".", "").strip()
            
            # Call tool directly
            res = log_interaction_tool(
                hcp_name=hcp_name,
                rep_id="rep_99",
                interaction_type="In-Person" if "in-person" in goal_lower else "Video Call",
                products_discussed=["Nexium"] if "nexium" in goal_lower else ["Crestor"],
                samples_dropped=["5 samples"] if "sample" in goal_lower else [],
                key_discussion_points=goal,
                sentiment="Positive" if "positive" in goal_lower else "Neutral",
                next_steps="Follow up via email",
                follow_up_date=None,
                source="Chat Agent (Offline Fallback)"
            )
            state["messages"].append({
                "role": "assistant",
                "content": f"Offline Mode: Handled logging query. Result:\n{json.dumps(res, indent=2)}",
                "tool_calls": None
            })
            state["structured_context"]["last_tool_run"] = res
            
        elif "edit" in goal_lower or "update" in goal_lower or "change" in goal_lower:
            # Extract numbers for interaction ID
            import re
            ids = re.findall(r'\d+', goal)
            interaction_id = int(ids[0]) if ids else 1
            res = edit_interaction_tool(
                interaction_id=interaction_id,
                change_description=goal
            )
            state["messages"].append({
                "role": "assistant",
                "content": f"Offline Mode: Handled edit query. Result:\n{json.dumps(res, indent=2)}",
                "tool_calls": None
            })
            state["structured_context"]["last_tool_run"] = res
            
        elif "profile" in goal_lower or "details" in goal_lower:
            hcp_name = "Smith"
            for word in goal.split():
                if word.startswith("Dr."):
                    hcp_name = word.replace("Dr.", "").replace(",", "").replace(".", "").strip()
            res = get_hcp_profile_tool(hcp_name=hcp_name)
            state["messages"].append({
                "role": "assistant",
                "content": f"Offline Mode: Handled profile request. Result:\n{json.dumps(res, indent=2)}",
                "tool_calls": None
            })
            state["structured_context"]["last_tool_run"] = res
            
        elif "schedule" in goal_lower or "follow" in goal_lower:
            import re
            ids = re.findall(r'\d+', goal)
            interaction_id = int(ids[0]) if ids else 1
            res = schedule_followup_tool(
                interaction_id=interaction_id,
                next_steps="Review product clinical sheets",
                follow_up_date="2026-08-01"
            )
            state["messages"].append({
                "role": "assistant",
                "content": f"Offline Mode: Scheduled follow-up. Result:\n{json.dumps(res, indent=2)}",
                "tool_calls": None
            })
            state["structured_context"]["last_tool_run"] = res
            
        elif "summarize" in goal_lower or "trend" in goal_lower or "history" in goal_lower:
            import re
            ids = re.findall(r'\d+', goal)
            hcp_id = int(ids[0]) if ids else 1
            res = summarize_interaction_history_tool(hcp_id=hcp_id)
            state["messages"].append({
                "role": "assistant",
                "content": f"Offline Mode: Summarized history. Result:\n{res.get('summary')}",
                "tool_calls": None
            })
            state["structured_context"]["last_tool_run"] = res
            
        else:
            state["messages"].append({
                "role": "assistant",
                "content": "Offline Mode: Standard response. Query did not trigger a specific tool. Try typing 'log visit', 'edit', 'get profile', or 'summarize history'.",
                "tool_calls": None
            })
            
    return state

# Node 3: Tool Action Executing Node
def action_node(state: AgentState) -> AgentState:
    """Runs the specified tool calls returned from the model node and appends outputs."""
    last_message = state["messages"][-1] if state["messages"] else None
    if not last_message or not last_message.get("tool_calls"):
        return state
    
    for tool_call in last_message["tool_calls"]:
        name = tool_call["name"]
        args = tool_call["args"]
        call_id = tool_call["id"]
        
        # Match and execute tool
        if name in tools_dict:
            state["execution_errors"].append(f"Trace: Invoking tool '{name}' with arguments {json.dumps(args)}")
            try:
                # Run tool
                tool_func = tools_dict[name]
                tool_res = tool_func.invoke(args)
                
                # Append tool message response
                state["messages"].append({
                    "role": "tool",
                    "content": tool_res,
                    "tool_call_id": call_id,
                    "name": name
                })
                
                # Parse JSON and load structured context
                try:
                    parsed_res = json.loads(tool_res)
                    state["structured_context"][name] = parsed_res
                except Exception:
                    state["structured_context"][name] = tool_res
            except Exception as e:
                err_msg = f"Tool '{name}' execution failed: {str(e)}"
                state["execution_errors"].append(err_msg)
                state["messages"].append({
                    "role": "tool",
                    "content": json.dumps({"status": "error", "message": err_msg}),
                    "tool_call_id": call_id,
                    "name": name
                })
        else:
            err_msg = f"Tool '{name}' not recognized."
            state["execution_errors"].append(err_msg)
            state["messages"].append({
                "role": "tool",
                "content": json.dumps({"status": "error", "message": err_msg}),
                "tool_call_id": call_id,
                "name": name
            })
            
    return state

# Router: Determines next state in the LangGraph workflow
def conditional_router(state: AgentState) -> Literal["tools", "end"]:
    """Conditional router that checks step_count guard limits and tool calls."""
    # 1. Guard check
    if state.get("step_count", 0) >= 20:
        return "end"
        
    # 2. Check execution errors for safety guard warnings
    if any("Safety Violation" in m.get("content", "") for m in state.get("messages", [])):
        return "end"

    # 3. Check for tool calls
    last_message = state["messages"][-1] if state["messages"] else None
    if last_message and last_message.get("tool_calls"):
        return "tools"
        
    return "end"

# Compile LangGraph Workflow
def get_agent_graph():
    workflow = StateGraph(AgentState)
    
    # Register Nodes
    workflow.add_node("guardrail", guardrail_node)
    workflow.add_node("agent", agent_node)
    workflow.add_node("action", action_node)
    
    # Setup Edge Connections
    workflow.set_entry_point("guardrail")
    workflow.add_edge("guardrail", "agent")
    
    # Conditional edge
    workflow.add_conditional_edges(
        "agent",
        conditional_router,
        {
            "tools": "action",
            "end": END
        }
    )
    workflow.add_edge("action", "agent")
    
    return workflow.compile()

agent_graph = get_agent_graph()
