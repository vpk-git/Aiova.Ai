import os
import json
import logging
from datetime import datetime, date
from typing import List, Dict, Any, Optional

from sqlalchemy.orm import Session
from backend.app.database import SessionLocal
from backend.app.models import HCP, Interaction, InteractionAuditLog
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from backend.app.config import settings

logger = logging.getLogger(__name__)

def get_llm():
    """Instantiate ChatGroq if API key is valid, else return None (mock mode)"""
    api_key = os.getenv("GROQ_API_KEY", settings.GROQ_API_KEY)
    # Simple check to verify it looks like a valid key
    if api_key and api_key.startswith("gsk_"):
        try:
            return ChatGroq(
                groq_api_key=api_key,
                model_name=settings.GROQ_MODEL,
                temperature=0.0
            )
        except Exception as e:
            logger.warning(f"Failed to initialize ChatGroq: {e}. Falling back to rule-based mock model.")
    return None
def clean_hcp_name(name: str) -> str:
    if not name:
        return ""
    n = name.strip()
    prefixes = ["dr.", "dr ", "mr.", "mr ", "ms.", "ms ", "prof.", "prof "]
    for p in prefixes:
        if n.lower().startswith(p):
            n = n[len(p):].strip()
            break
    suffixes = [", md", ", m.d.", " md", " m.d."]
    for s in suffixes:
        if n.lower().endswith(s):
            n = n[:-len(s)].strip()
            break
    return n

# Tool 0: Create HCP Tool
def create_hcp_tool(
    name: str,
    specialty: Optional[str] = None,
    institution: Optional[str] = None,
    city: Optional[str] = None,
    email: Optional[str] = None,
    phone: Optional[str] = None
) -> Dict[str, Any]:
    """Creates a new Healthcare Professional (HCP) record in the database."""
    db: Session = SessionLocal()
    try:
        cleaned_name = clean_hcp_name(name)
        if not cleaned_name:
            return {"status": "error", "message": "HCP name cannot be empty."}

        # Check for exact name duplicate (case-insensitive)
        existing = db.query(HCP).filter(HCP.name.ilike(cleaned_name)).first()
        if existing:
            return {
                "status": "exists",
                "message": f"An HCP named '{existing.name}' already exists (ID: {existing.id}).",
                "hcp_profile": {
                    "id": existing.id,
                    "name": existing.name,
                    "specialty": existing.specialty,
                    "institution": existing.institution,
                    "city": existing.city,
                    "email": existing.email,
                    "phone": existing.phone
                }
            }

        # Check for email duplicate
        if email:
            existing_email = db.query(HCP).filter(HCP.email == email).first()
            if existing_email:
                return {
                    "status": "error",
                    "message": f"An HCP with email '{email}' already exists (ID: {existing_email.id})."
                }

        hcp = HCP(
            name=cleaned_name,
            specialty=specialty,
            institution=institution,
            city=city,
            email=email,
            phone=phone
        )
        db.add(hcp)
        db.commit()
        db.refresh(hcp)
        logger.info(f"Created new HCP: {hcp.name} (ID: {hcp.id})")
        return {
            "status": "success",
            "message": f"New HCP profile created for {hcp.name} (ID: {hcp.id}).",
            "hcp_profile": {
                "id": hcp.id,
                "name": hcp.name,
                "specialty": hcp.specialty,
                "institution": hcp.institution,
                "city": hcp.city,
                "email": hcp.email,
                "phone": hcp.phone
            }
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error in create_hcp_tool: {e}")
        return {"status": "error", "message": f"Failed to create HCP: {str(e)}"}
    finally:
        db.close()

# Tool 1: Log Interaction Tool
def log_interaction_tool(
    hcp_name: str,
    rep_id: str,
    interaction_type: str,
    products_discussed: List[str],
    samples_dropped: List[str],
    key_discussion_points: str,
    sentiment: str,
    next_steps: str,
    follow_up_date: Optional[str] = None,
    source: str = "Chat Agent"
) -> Dict[str, Any]:
    """Resolves HCP name (fuzzy matches) and creates a new interaction log."""
    db: Session = SessionLocal()
    try:
        # 1. Resolve HCP name: try exact match first, then partial
        cleaned_name = clean_hcp_name(hcp_name)
        # Exact match (case-insensitive)
        exact = db.query(HCP).filter(HCP.name.ilike(cleaned_name)).all()
        if exact:
            matches = exact
        else:
            # Partial fallback — only use if each word is at least 3 chars
            words = [w for w in cleaned_name.split() if len(w) >= 3]
            if words:
                from sqlalchemy import and_
                query = db.query(HCP)
                for word in words:
                    query = query.filter(HCP.name.ilike(f"%{word}%"))
                matches = query.all()
            else:
                matches = []

        if not matches:
            return {
                "status": "ambiguous",
                "message": f"No HCP found matching '{cleaned_name}'.",
                "action_required": "create_hcp",
                "suggested_hcp_name": cleaned_name
            }

        if len(matches) > 1:
            return {
                "status": "ambiguous",
                "message": f"Multiple matches found for '{cleaned_name}'. Please select the correct HCP.",
                "action_required": "resolve_hcp",
                "matches": [{"id": h.id, "name": h.name, "specialty": h.specialty, "institution": h.institution} for h in matches]
            }

        hcp = matches[0]
        
        # 2. Parse follow_up_date
        f_date = None
        if follow_up_date:
            try:
                # Attempt to parse YYYY-MM-DD
                f_date = datetime.strptime(follow_up_date, "%Y-%m-%d").date()
            except ValueError:
                try:
                    f_date = datetime.strptime(follow_up_date, "%Y-%m-%dT%H:%M:%S").date()
                except ValueError:
                    pass

        # 3. Create interaction
        interaction = Interaction(
            hcp_id=hcp.id,
            rep_id=rep_id,
            interaction_type=interaction_type,
            interaction_date=datetime.now().date(),
            products_discussed=products_discussed,
            samples_dropped=samples_dropped,
            key_discussion_points=key_discussion_points,
            sentiment=sentiment or "Neutral",
            next_steps=next_steps,
            follow_up_date=f_date,
            source=source
        )
        
        db.add(interaction)
        db.commit()
        db.refresh(interaction)
        
        return {
            "status": "success",
            "message": f"Interaction logged successfully for Dr. {hcp.name}.",
            "interaction_id": interaction.id,
            "hcp_id": hcp.id,
            "hcp_name": hcp.name,
            "interaction_details": {
                "id": interaction.id,
                "type": interaction.interaction_type,
                "date": str(interaction.interaction_date),
                "products": interaction.products_discussed,
                "samples": interaction.samples_dropped,
                "sentiment": interaction.sentiment,
                "next_steps": interaction.next_steps,
                "follow_up_date": str(interaction.follow_up_date) if interaction.follow_up_date else None
            }
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error in log_interaction_tool: {e}")
        return {"status": "error", "message": f"Failed to log interaction: {str(e)}"}
    finally:
        db.close()

# Tool 2: Edit Interaction Tool
def edit_interaction_tool(
    interaction_id: int,
    change_description: str
) -> Dict[str, Any]:
    """Applies description-based edits to an interaction, diffing and writing audits."""
    db: Session = SessionLocal()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not interaction:
            return {"status": "error", "message": f"Interaction with ID {interaction_id} not found."}
        
        # Get details of current state
        current_data = {
            "interaction_type": interaction.interaction_type,
            "products_discussed": interaction.products_discussed,
            "samples_dropped": interaction.samples_dropped,
            "key_discussion_points": interaction.key_discussion_points,
            "sentiment": interaction.sentiment,
            "next_steps": interaction.next_steps,
            "follow_up_date": str(interaction.follow_up_date) if interaction.follow_up_date else None
        }

        # Use LLM to extract the modifications
        llm = get_llm()
        updated_fields = {}
        
        if llm:
            prompt = (
                f"You are an assistant parsing edits for a pharma CRM database record.\n"
                f"Current Record:\n{json.dumps(current_data, indent=2)}\n\n"
                f"Requested Change Description: '{change_description}'\n\n"
                f"Analyze the request and identify the modified values. Output ONLY a valid JSON object mapping "
                f"keys (from current record keys) to their new parsed values. Do not include keys that do not change. "
                f"Ensure products_discussed and samples_dropped are arrays of strings. Ensure follow_up_date is in 'YYYY-MM-DD' format or null. "
                f"Do not write conversational explanations, output ONLY raw JSON."
            )
            try:
                response = llm.invoke([HumanMessage(content=prompt)])
                response_text = response.content.strip()
                # strip json formatting tags if any
                if response_text.startswith("```json"):
                    response_text = response_text[7:]
                if response_text.endswith("```"):
                    response_text = response_text[:-3]
                updated_fields = json.loads(response_text.strip())
            except Exception as le:
                logger.error(f"LLM parsing failed in edit_interaction_tool: {le}")
                # Fallback to rule-based below
                llm = None

        if not llm:
            # Rule-based simple parser fallback
            desc_lower = change_description.lower()
            if "sentiment" in desc_lower:
                for sent in ["positive", "neutral", "negative"]:
                    if sent in desc_lower:
                        updated_fields["sentiment"] = sent.capitalize()
            if "next steps" in desc_lower or "next step" in desc_lower or "follow up" in desc_lower:
                # Basic extraction of next steps
                parts = desc_lower.split("next steps to")
                if len(parts) > 1:
                    updated_fields["next_steps"] = parts[1].strip()
                else:
                    updated_fields["next_steps"] = change_description

        # Apply changes, diff, and log audit
        applied_changes = {}
        for field, new_val in updated_fields.items():
            if not hasattr(interaction, field):
                continue
            
            old_val = getattr(interaction, field)
            
            # Format/serialize comparison
            if field in ["products_discussed", "samples_dropped"]:
                old_compare = json.dumps(old_val or [])
                new_compare = json.dumps(new_val or [])
                is_changed = old_compare != new_compare
                old_str = old_compare
                new_str = new_compare
            elif field == "follow_up_date":
                old_str = str(old_val) if old_val else ""
                new_str = str(new_val) if new_val else ""
                is_changed = old_str != new_str
                # Parse date object
                new_val = datetime.strptime(new_val, "%Y-%m-%d").date() if new_val else None
            else:
                old_str = str(old_val or "")
                new_str = str(new_val or "")
                is_changed = old_str != new_str

            if is_changed:
                setattr(interaction, field, new_val)
                # Write to audit log
                audit = InteractionAuditLog(
                    interaction_id=interaction.id,
                    changed_field=field,
                    old_value=old_str,
                    new_value=new_str,
                    changed_at=datetime.now()
                )
                db.add(audit)
                applied_changes[field] = {"old": old_str, "new": new_str}

        if applied_changes:
            db.commit()
            db.refresh(interaction)
            return {
                "status": "success",
                "message": f"Interaction {interaction_id} updated.",
                "applied_changes": applied_changes
            }
        else:
            return {
                "status": "success",
                "message": "No changes were detected/applied.",
                "applied_changes": {}
            }

    except Exception as e:
        db.rollback()
        logger.error(f"Error in edit_interaction_tool: {e}")
        return {"status": "error", "message": f"Failed to edit interaction: {str(e)}"}
    finally:
        db.close()

# Tool 3: Get HCP Profile Tool
def get_hcp_profile_tool(
    hcp_id: Optional[int] = None,
    hcp_name: Optional[str] = None
) -> Dict[str, Any]:
    """Returns details of a healthcare provider and their last 3 logged interactions."""
    db: Session = SessionLocal()
    try:
        hcp = None
        if hcp_id:
            hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        elif hcp_name:
            cleaned_name = clean_hcp_name(hcp_name)
            # Try exact match first
            exact = db.query(HCP).filter(HCP.name.ilike(cleaned_name)).all()
            if exact:
                matches = exact
            else:
                # Partial fallback — only use meaningful words (3+ chars)
                words = [w for w in cleaned_name.split() if len(w) >= 3]
                if words:
                    from sqlalchemy import and_
                    query = db.query(HCP)
                    for word in words:
                        query = query.filter(HCP.name.ilike(f"%{word}%"))
                    matches = query.all()
                else:
                    matches = []
            if len(matches) == 1:
                hcp = matches[0]
            elif len(matches) > 1:
                return {
                    "status": "ambiguous",
                    "message": f"Multiple HCP matches found for name '{cleaned_name}'",
                    "matches": [{"id": h.id, "name": h.name} for h in matches]
                }
        
        if not hcp:
            return {"status": "error", "message": "Healthcare professional record not found."}

        # Fetch last 3 interactions ordered by id desc
        interactions = (
            db.query(Interaction)
            .filter(Interaction.hcp_id == hcp.id)
            .order_by(Interaction.id.desc())
            .limit(3)
            .all()
        )

        serialized_interactions = []
        for inter in interactions:
            serialized_interactions.append({
                "id": inter.id,
                "rep_id": inter.rep_id,
                "type": inter.interaction_type,
                "date": str(inter.interaction_date),
                "products": inter.products_discussed,
                "samples": inter.samples_dropped,
                "points": inter.key_discussion_points,
                "sentiment": inter.sentiment,
                "next_steps": inter.next_steps,
                "follow_up_date": str(inter.follow_up_date) if inter.follow_up_date else None
            })

        return {
            "status": "success",
            "hcp_profile": {
                "id": hcp.id,
                "name": hcp.name,
                "specialty": hcp.specialty,
                "institution": hcp.institution,
                "city": hcp.city,
                "email": hcp.email,
                "phone": hcp.phone
            },
            "recent_interactions": serialized_interactions
        }
    except Exception as e:
        logger.error(f"Error in get_hcp_profile_tool: {e}")
        return {"status": "error", "message": f"Failed to retrieve profile: {str(e)}"}
    finally:
        db.close()

# Tool 4: Schedule Follow-up Tool
def schedule_followup_tool(
    interaction_id: int,
    next_steps: str,
    follow_up_date: str
) -> Dict[str, Any]:
    """Updates next_steps and sets the follow-up deadline for an interaction."""
    db: Session = SessionLocal()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not interaction:
            return {"status": "error", "message": f"Interaction {interaction_id} not found."}

        # Parse date
        f_date = datetime.strptime(follow_up_date, "%Y-%m-%d").date()

        # Audit next_steps
        old_ns = interaction.next_steps or ""
        if old_ns != next_steps:
            audit = InteractionAuditLog(
                interaction_id=interaction.id,
                changed_field="next_steps",
                old_value=old_ns,
                new_value=next_steps
            )
            db.add(audit)
            interaction.next_steps = next_steps

        # Audit follow_up_date
        old_fud = str(interaction.follow_up_date) if interaction.follow_up_date else ""
        if old_fud != follow_up_date:
            audit = InteractionAuditLog(
                interaction_id=interaction.id,
                changed_field="follow_up_date",
                old_value=old_fud,
                new_value=follow_up_date
            )
            db.add(audit)
            interaction.follow_up_date = f_date

        db.commit()
        return {
            "status": "success",
            "message": f"Follow-up scheduled for interaction {interaction_id}.",
            "next_steps": next_steps,
            "follow_up_date": follow_up_date
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error in schedule_followup_tool: {e}")
        return {"status": "error", "message": f"Failed to schedule follow-up: {str(e)}"}
    finally:
        db.close()

# Tool 5: Summarize Interaction History Tool
def summarize_interaction_history_tool(
    hcp_id: int
) -> Dict[str, Any]:
    """Generates an LLM-powered strategic summary of interaction histories for a given HCP."""
    db: Session = SessionLocal()
    try:
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        if not hcp:
            return {"status": "error", "message": "HCP not found."}

        interactions = db.query(Interaction).filter(Interaction.hcp_id == hcp_id).order_by(Interaction.id.desc()).all()
        if not interactions:
            return {
                "status": "success",
                "hcp_name": hcp.name,
                "summary": "No interactions logged yet for this medical professional."
            }

        # Build records context
        records_summary = []
        for inter in interactions:
            records_summary.append({
                "date": str(inter.interaction_date),
                "type": inter.interaction_type,
                "products": inter.products_discussed,
                "sentiment": inter.sentiment,
                "points": inter.key_discussion_points,
                "next_steps": inter.next_steps
            })

        llm = get_llm()
        if llm:
            prompt = (
                f"You are a pharma CRM AI trends analyzer.\n"
                f"Analyze the logged medical interaction history for Dr. {hcp.name} ({hcp.specialty} at {hcp.institution}):\n"
                f"{json.dumps(records_summary, indent=2)}\n\n"
                f"Generate a professional, strategic bullet-point summary including:\n"
                f"1. Overall Sentiment Trend (how receptiveness has changed over time)\n"
                f"2. Product Intersect Analysis (which products are of most interest, and which samples were left)\n"
                f"3. Active Follow-ups (unresolved action items or scheduled events)\n\n"
                f"Keep it concise, formatting in neat Markdown."
            )
            try:
                response = llm.invoke([HumanMessage(content=prompt)])
                summary_text = response.content.strip()
            except Exception as le:
                logger.error(f"LLM run failed in summarize_interaction_history_tool: {le}")
                llm = None

        if not llm:
            # Dynamic mock rule-based summary fallback
            sentiments = [i.sentiment for i in interactions if i.sentiment]
            pos_count = sentiments.count("Positive")
            neg_count = sentiments.count("Negative")
            trend = "improving and generally receptive" if pos_count >= neg_count else "cautious, requiring detailed data follow-ups"
            
            all_products = []
            for i in interactions:
                if isinstance(i.products_discussed, list):
                    all_products.extend(i.products_discussed)
            unique_products = list(set(all_products))
            prod_str = ", ".join(unique_products) if unique_products else "various pipelines"

            summary_text = (
                f"### Strategic Summary for Dr. {hcp.name} (Offline Fallback)\n\n"
                f"*   **Sentiment Trend:** Receptivity is {trend} ({pos_count} positive records out of {len(interactions)} total logs).\n"
                f"*   **Product Intersect:** Key focus spans: **{prod_str}**.\n"
                f"*   **Outstanding Follow-ups:** Address outstanding details regarding samples and scheduled actions from recent visits."
            )

        return {
            "status": "success",
            "hcp_name": hcp.name,
            "summary": summary_text
        }
    except Exception as e:
        logger.error(f"Error in summarize_interaction_history_tool: {e}")
        return {"status": "error", "message": f"Failed to generate summary: {str(e)}"}
    finally:
        db.close()
