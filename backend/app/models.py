from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Date, DateTime, ForeignKey, JSON, func
from sqlalchemy.orm import relationship
from backend.app.database import Base

class HCP(Base):
    __tablename__ = "hcps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    specialty = Column(String(255))
    institution = Column(String(255))
    city = Column(String(255))
    email = Column(String(255), unique=True, index=True)
    phone = Column(String(50))

    # Relationships
    interactions = relationship("Interaction", back_populates="hcp", cascade="all, delete-orphan")

class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id", ondelete="CASCADE"), nullable=False)
    rep_id = Column(String(255), nullable=False)
    interaction_type = Column(String(100), nullable=False) # e.g. In-Person, Video Call, Email, Phone
    interaction_date = Column(Date, nullable=False, default=func.current_date())
    
    # Store list of strings, e.g. ["ProductA", "ProductB"]
    products_discussed = Column(JSON, nullable=True)
    samples_dropped = Column(JSON, nullable=True)
    
    key_discussion_points = Column(Text)
    sentiment = Column(String(50)) # e.g. Positive, Neutral, Negative
    next_steps = Column(Text)
    follow_up_date = Column(Date, nullable=True)
    source = Column(String(100), default="Form UI") # "Form UI" or "Chat Agent"
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    hcp = relationship("HCP", back_populates="interactions")
    audit_logs = relationship("InteractionAuditLog", back_populates="interaction", cascade="all, delete-orphan")

class InteractionAuditLog(Base):
    __tablename__ = "interaction_audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    interaction_id = Column(Integer, ForeignKey("interactions.id", ondelete="CASCADE"), nullable=False)
    changed_field = Column(String(255), nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    changed_at = Column(DateTime, default=func.now())

    # Relationships
    interaction = relationship("Interaction", back_populates="audit_logs")
