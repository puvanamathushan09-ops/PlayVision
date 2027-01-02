"""SQLAlchemy models for basketball teams and roster players."""

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.coach import Coach, utc_now_iso


class Team(Base):
    """Basketball team owned by a coach."""

    __tablename__ = "teams"
    __table_args__ = (Index("idx_teams_coach_id", "coach_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    coach_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("coaches.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    season: Mapped[str | None] = mapped_column(String, nullable=True, default=None)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    created_at: Mapped[str] = mapped_column(String, nullable=False, default=utc_now_iso)
    updated_at: Mapped[str] = mapped_column(
        String, nullable=False, default=utc_now_iso, onupdate=utc_now_iso
    )

    coach: Mapped[Coach] = relationship(back_populates="teams")
    players: Mapped[list["Player"]] = relationship(
        back_populates="team",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Player(Base):
    """Roster player belonging to a basketball team."""

    __tablename__ = "players"
    __table_args__ = (
        CheckConstraint(
            "jersey_number >= 0 AND jersey_number <= 99",
            name="jersey_number_range",
        ),
        CheckConstraint(
            "position IS NULL OR position IN ('PG','SG','SF','PF','C')",
            name="position_valid",
        ),
        CheckConstraint("is_active IN (0, 1)", name="is_active_bool"),
        Index("idx_players_team_id", "team_id"),
        Index(
            "uq_players_active_jersey",
            "team_id",
            "jersey_number",
            unique=True,
            sqlite_where=text("is_active = 1"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    team_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("teams.id", ondelete="CASCADE"),
        nullable=False,
    )
    full_name: Mapped[str] = mapped_column(String, nullable=False)
    jersey_number: Mapped[int] = mapped_column(Integer, nullable=False)
    position: Mapped[str | None] = mapped_column(String, nullable=True, default=None)
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    created_at: Mapped[str] = mapped_column(String, nullable=False, default=utc_now_iso)
    updated_at: Mapped[str] = mapped_column(
        String, nullable=False, default=utc_now_iso, onupdate=utc_now_iso
    )

    team: Mapped[Team] = relationship(back_populates="players")
