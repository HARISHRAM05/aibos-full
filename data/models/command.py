from sqlalchemy import String, ForeignKey, JSON, Integer, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from data.models.base import Base, gen_uuid

class Command(Base):
    __tablename__ = "commands"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=gen_uuid)
    tenant_id: Mapped[str] = mapped_column(String, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String, nullable=False)
    raw_input: Mapped[str] = mapped_column(Text, nullable=False)
    ucl_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(30), default="received")
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    execution_time_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    tenant = relationship("Tenant", back_populates="commands")
    tasks = relationship("Task", back_populates="command")
