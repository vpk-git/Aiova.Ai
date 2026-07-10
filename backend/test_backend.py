import os
import sys
import pytest
from datetime import datetime

# Append paths
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app.database import SessionLocal, Engine, Base
from backend.app.models import HCP, Interaction
from backend.app.agent import agent_graph

def test_db_seeding_and_agent_run():
    # 1. Initialize DB tables
    Base.metadata.create_all(bind=Engine)
    db = SessionLocal()
    
    # 2. Check or seed HCP
    hcp = db.query(HCP).first()
    if not hcp:
        hcp = HCP(
            name="Test Doctor",
            specialty="Neurology",
            institution="Test Clinic",
            city="New York",
            email="test.doc@clinic.com",
            phone="123-456-7890"
        )
        db.add(hcp)
        db.commit()
        db.refresh(hcp)

    assert hcp.id is not None
    print(f"\n[Test] Verified HCP: {hcp.name} (ID: {hcp.id})")

    # 3. Test LangGraph Agent invocation
    state = {
        "user_goal": f"Log an In-Person visit with Dr. {hcp.name}. Discussed Nexium and Crestor.",
        "messages": [],
        "structured_context": {},
        "step_count": 0,
        "execution_errors": []
    }
    
    # Ingest user prompt in messages
    state["messages"].append({
        "role": "user",
        "content": state["user_goal"]
    })

    result_state = agent_graph.invoke(state)
    
    # 4. Verify outcomes
    assert result_state["step_count"] > 0
    assert len(result_state["messages"]) > 1
    
    print("[Test] Agent execution output content:")
    print(result_state["messages"][-1]["content"])
    
    # Check if interaction was created in database
    interactions = db.query(Interaction).filter(Interaction.hcp_id == hcp.id).all()
    print(f"[Test] Logged interactions count for Dr. {hcp.name}: {len(interactions)}")
    
    db.close()

if __name__ == "__main__":
    test_db_seeding_and_agent_run()
