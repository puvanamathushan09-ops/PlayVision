"""Coach-scoped business logic for basketball team management."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import format_utc_iso, utc_now
from app.models.team import Team
from app.schemas.team import TeamCreateRequest, TeamUpdateRequest


def create_team(db: Session, coach_id: int, payload: TeamCreateRequest) -> Team:
    """Create a team owned by the authenticated coach."""
    now = format_utc_iso(utc_now())
    team = Team(
        coach_id=coach_id,
        name=payload.name,
        season=payload.season,
        notes=payload.notes,
        created_at=now,
        updated_at=now,
    )
    db.add(team)
    db.commit()
    db.refresh(team)
    return team


def list_teams(db: Session, coach_id: int) -> list[Team]:
    """Return all teams owned by the authenticated coach."""
    stmt = (
        select(Team)
        .where(Team.coach_id == coach_id)
        .order_by(Team.created_at.desc(), Team.id.desc())
    )
    return list(db.execute(stmt).scalars().all())


def get_team_by_id(db: Session, coach_id: int, team_id: int) -> Team | None:
    """Return a team only if it exists and belongs to the authenticated coach."""
    stmt = select(Team).where(Team.id == team_id, Team.coach_id == coach_id)
    return db.execute(stmt).scalar_one_or_none()


def update_team(db: Session, team: Team, payload: TeamUpdateRequest) -> Team:
    """Apply validated partial updates to an owned team."""
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return team

    for field_name, value in updates.items():
        if field_name == "name" and value is None:
            continue
        setattr(team, field_name, value)

    team.updated_at = format_utc_iso(utc_now())
    db.commit()
    db.refresh(team)
    return team


def delete_team(db: Session, team: Team) -> None:
    """Delete an owned team (SQLite cascades to dependent players)."""
    db.delete(team)
    db.commit()
