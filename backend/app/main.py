import logging
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional

from backend.app.database import Engine, Base, get_db
from backend.app.models import HCP, Interaction, InteractionAuditLog
from backend.app.schemas import (
    HCPCreate, HCPResponse, 
    InteractionCreate, InteractionResponse,
    InteractionAuditLogResponse, InteractionEditRequest,
    AgentRunRequest, AgentRunResponse
)
from backend.app.memory import get_session_state, update_session_state, clear_session_state
from backend.app.agent import agent_graph
from backend.app.tools import edit_interaction_tool

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI App
app = FastAPI(
    title="HCP CRM rep-agent API",
    description="Backend API hosting SQLAlchemy Models and a LangGraph workflow powered by Groq",
    version="1.0.0"
)

# Enable CORS for frontend cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Startup Database Initialization & Seeding
@app.on_event("startup")
def on_startup():
    logger.info("Verifying and seeding database tables on startup...")
    # Initialize tables (ensures sqlite file gets created/initialized)
    try:
        Base.metadata.create_all(bind=Engine)
        
        # Seed default HCP data if none exists
        db = Session(bind=Engine)
        try:
            if db.query(HCP).count() == 0:
                logger.info("Database is empty. Seeding mock HCP records...")
                mock_hcps = [
                    HCP(
                        name="Jane Smith",
                        specialty="Cardiology",
                        institution="Johns Hopkins Hospital",
                        city="Baltimore",
                        email="jane.smith@johnshopkins.edu",
                        phone="410-555-0123"
                    ),
                    HCP(
                        name="Robert Chen",
                        specialty="Oncology",
                        institution="Mayo Clinic",
                        city="Rochester",
                        email="robert.chen@mayo.edu",
                        phone="507-555-0188"
                    ),
                    HCP(
                        name="Sarah Jenkins",
                        specialty="Pediatrics",
                        institution="Boston Children's Hospital",
                        city="Boston",
                        email="jenkins.s@bostonchildrens.org",
                        phone="617-555-0155"
                    )
                ]
                db.add_all(mock_hcps)
                db.commit()
                logger.info("Successfully seeded 3 medical professionals.")
        except Exception as se:
            logger.error(f"Seeding error: {se}")
        finally:
            db.close()
    except Exception as e:
        logger.critical(f"Database table initialization failed: {e}")

# Exception Handling Middleware
@app.exception_handler(Exception)
def global_exception_handler(request, exc):
    logger.error(f"Unhandled error occurred: {exc}", exc_info=True)
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=f"An internal error occurred: {str(exc)}"
    )

# --- API ROUTERS ---

# 1. LangGraph Agent Runner
@app.post("/api/run-agent", response_model=AgentRunResponse)
def run_agent(payload: AgentRunRequest):
    """Executes the compiled LangGraph workflow with safety guards and session context caching."""
    session_id = payload.session_id
    user_goal = payload.user_goal
    new_message = payload.message

    # Get cached session state
    state = get_session_state(session_id)
    
    # Update goal
    state["user_goal"] = user_goal
    
    # If there's a new input message, append it to history
    if new_message:
        state["messages"].append({
            "role": "user",
            "content": new_message
        })
    elif user_goal:
        # Fallback to goal if message history is empty
        if not state["messages"]:
            state["messages"].append({
                "role": "user",
                "content": user_goal
            })

    # Execute LangGraph agent execution graph
    try:
        updated_state = agent_graph.invoke(state)
        # Update session memory
        update_session_state(session_id, updated_state)
        
        return AgentRunResponse(
            session_id=session_id,
            user_goal=updated_state["user_goal"],
            messages=updated_state["messages"],
            structured_context=updated_state["structured_context"],
            step_count=updated_state["step_count"],
            execution_errors=updated_state["execution_errors"]
        )
    except Exception as e:
        logger.error(f"Agent execution graph invocation failed: {e}", exc_info=True)
        # Append error log
        state["execution_errors"].append(f"Runtime Exception: {str(e)}")
        state["messages"].append({
            "role": "assistant",
            "content": f"System Error: I encountered a runtime exception during workflow execution: {str(e)}"
        })
        update_session_state(session_id, state)
        
        return AgentRunResponse(
            session_id=session_id,
            user_goal=user_goal,
            messages=state["messages"],
            structured_context=state["structured_context"],
            step_count=state["step_count"],
            execution_errors=state["execution_errors"]
        )

# 2. Clear Session
@app.post("/api/clear-session")
def clear_session(session_id: str):
    clear_session_state(session_id)
    return {"status": "success", "message": f"Session {session_id} memory wiped."}

# 3. HCP Profiles - Get All
@app.get("/api/hcps", response_model=List[HCPResponse])
def get_hcps(db: Session = Depends(get_db)):
    return db.query(HCP).all()

# 4. HCP Profiles - Create
@app.post("/api/hcps", response_model=HCPResponse, status_code=status.HTTP_201_CREATED)
def create_hcp(hcp_data: HCPCreate, db: Session = Depends(get_db)):
    # Check if email duplicate
    existing = db.query(HCP).filter(HCP.email == hcp_data.email).first() if hcp_data.email else None
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An HCP record with this email is already registered."
        )
    hcp = HCP(**hcp_data.dict())
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp

# 5. Get HCP Detail by ID
@app.get("/api/hcps/{hcp_id}", response_model=HCPResponse)
def get_hcp_by_id(hcp_id: int, db: Session = Depends(get_db)):
    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found.")
    return hcp

# 6. Log Interaction Directly (Structured Form Writes Here)
@app.post("/api/interactions", response_model=InteractionResponse, status_code=status.HTTP_201_CREATED)
def log_interaction_direct(interaction_data: InteractionCreate, db: Session = Depends(get_db)):
    # Verify HCP exists
    hcp = db.query(HCP).filter(HCP.id == interaction_data.hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=400, detail=f"HCP with ID {interaction_data.hcp_id} does not exist.")
        
    interaction = Interaction(**interaction_data.dict())
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction

# 7. List All Logged Interactions
@app.get("/api/interactions")
def get_interactions(db: Session = Depends(get_db)):
    """Returns interactions with their related HCP name details."""
    records = db.query(Interaction).order_by(Interaction.id.desc()).all()
    results = []
    for r in records:
        hcp = db.query(HCP).filter(HCP.id == r.hcp_id).first()
        results.append({
            "id": r.id,
            "hcp_id": r.hcp_id,
            "hcp_name": hcp.name if hcp else "Unknown HCP",
            "rep_id": r.rep_id,
            "interaction_type": r.interaction_type,
            "interaction_date": str(r.interaction_date),
            "products_discussed": r.products_discussed,
            "samples_dropped": r.samples_dropped,
            "key_discussion_points": r.key_discussion_points,
            "sentiment": r.sentiment,
            "next_steps": r.next_steps,
            "follow_up_date": str(r.follow_up_date) if r.follow_up_date else None,
            "source": r.source,
            "created_at": r.created_at,
            "updated_at": r.updated_at
        })
    return results

# 8. Edit Interaction Directly (Triggers Tool Diffing)
@app.post("/api/interactions/{interaction_id}/edit")
def edit_interaction_endpoint(interaction_id: int, payload: InteractionEditRequest):
    res = edit_interaction_tool(interaction_id=interaction_id, change_description=payload.change_description)
    if res.get("status") == "error":
        raise HTTPException(status_code=400, detail=res.get("message"))
    return res

# 9. Get Audit Logs for an Interaction
@app.get("/api/interactions/{interaction_id}/audit-logs", response_model=List[InteractionAuditLogResponse])
def get_interaction_audit_logs(interaction_id: int, db: Session = Depends(get_db)):
    logs = db.query(InteractionAuditLog).filter(InteractionAuditLog.interaction_id == interaction_id).order_by(InteractionAuditLog.changed_at.desc()).all()
    return logs
