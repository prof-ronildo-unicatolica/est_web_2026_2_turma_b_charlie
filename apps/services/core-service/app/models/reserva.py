import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.tutorial import Base

if TYPE_CHECKING:
    from app.models.hotel import Quarto
    from app.models.usuario import Usuario

class Reserva(Base):
    __tablename__ = "reservas"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)

    usuario_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    usuario: Mapped["Usuario"] = relationship("Usuario")

    quarto_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("quartos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    quarto: Mapped["Quarto"] = relationship("Quarto")  

    checkin: Mapped[date] = mapped_column(nullable=False)
    checkout: Mapped[date] = mapped_column(nullable=False)

    adultos: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    criancas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bebes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    valor_total: Mapped[float] = mapped_column(Float, nullable=False)

    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Pendente", index=True)

    tipo_tarifa: Mapped[str] = mapped_column(
        String(30), nullable=False, default="reembolsavel"
    )

    valor_multa: Mapped[Optional[float]] = mapped_column(Float, nullable=True, default=0.0)
    valor_reembolso: Mapped[Optional[float]] = mapped_column(Float, nullable=True, default=0.0)
    cancelado_em: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    motivo_cancelamento: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    cotacao_snapshot: Mapped[Optional[dict]] = mapped_column(
        JSONB().with_variant(JSON, "sqlite"), nullable=True
    )

    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )