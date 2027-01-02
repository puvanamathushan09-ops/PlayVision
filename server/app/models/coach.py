"""SQLAlchemy models for coach accounts and revocable server-side sessions."""

from datetime import datetime, timezone

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utc_now_iso() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class Coach(Base):
    """Registered basketball coach account.

    Only salted password hashes (e.g., Argon2/bcrypt) are stored in `password_hash`,
    never plain-text passwords.
    """

    __tablename__ = "coaches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(String, nullable=False, default=utc_now_iso)
    updated_at: Mapped[str] = mapped_column(
        String, nullable=False, default=utc_now_iso, onupdate=utc_now_iso
    )

    sessions: Mapped[list["CoachSession"]] = relationship(
        back_populates="coach",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    teams: Mapped[list["Team"]] = relationship(  # type: ignore[name-defined]
        back_populates="coach",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class CoachSession(Base):
    """Revocable server-side session backed by an HttpOnly cookie.

    Only cryptographic hashes (e.g., SHA-256) of opaque session tokens are stored
    in `token_hash`, never raw session tokens.
    """

    __tablename__ = "coach_sessions"
    __table_args__ = (
        Index("idx_coach_sessions_coach_id", "coach_id"),
        Index("idx_coach_sessions_expires_at", "expires_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    coach_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("coaches.id", ondelete="CASCADE"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    expires_at: Mapped[str] = mapped_column(String, nullable=False)
    revoked_at: Mapped[str | None] = mapped_column(String, nullable=True, default=None)
    created_at: Mapped[str] = mapped_column(String, nullable=False, default=utc_now_iso)

    coach: Mapped[Coach] = relationship(back_populates="sessions")
