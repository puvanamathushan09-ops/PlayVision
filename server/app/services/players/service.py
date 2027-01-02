"""Coach-scoped business logic for basketball player management."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import format_utc_iso, utc_now
from app.models.team import Player, Team
from app.schemas.player import PlayerCreateRequest, PlayerUpdateRequest


class DuplicateActiveJerseyError(Exception):
    """Raised when an active player already uses the requested jersey number on a team."""


def create_player(db: Session, team: Team, payload: PlayerCreateRequest) -> Player:
    """Create a player on an owned team, enforcing unique active jersey numbers."""
    now = format_utc_iso(utc_now())
    player = Player(
        team_id=team.id,
        full_name=payload.full_name,
        jersey_number=payload.jersey_number,
        position=payload.position,
        is_active=1 if payload.is_active else 0,
        created_at=now,
        updated_at=now,
    )
    db.add(player)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateActiveJerseyError(
            f"Jersey number {payload.jersey_number} is already assigned to an active player on this team."
        ) from exc

    db.refresh(player)
    return player


def list_team_players(
    db: Session,
    team_id: int,
    active_only: bool = False,
) -> list[Player]:
    """List players for an owned team, optionally filtered to active players only."""
    stmt = select(Player).where(Player.team_id == team_id)
    if active_only:
        stmt = stmt.where(Player.is_active == 1)
    stmt = stmt.order_by(Player.jersey_number.asc(), Player.id.asc())
    return list(db.execute(stmt).scalars().all())


def get_player_by_id_for_coach(
    db: Session,
    coach_id: int,
    player_id: int,
) -> Player | None:
    """Return a player only if its parent team belongs to the authenticated coach."""
    stmt = (
        select(Player)
        .join(Team, Player.team_id == Team.id)
        .where(Player.id == player_id, Team.coach_id == coach_id)
    )
    return db.execute(stmt).scalar_one_or_none()


def update_player(
    db: Session,
    player: Player,
    payload: PlayerUpdateRequest,
) -> Player:
    """Apply validated partial updates to a player belonging to an owned team."""
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return player

    for field_name, value in updates.items():
        if field_name in {"full_name", "jersey_number", "is_active"} and value is None:
            continue
        if field_name == "is_active":
            setattr(player, field_name, 1 if value else 0)
        else:
            setattr(player, field_name, value)

    player.updated_at = format_utc_iso(utc_now())
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateActiveJerseyError(
            f"Jersey number {player.jersey_number} is already assigned to an active player on this team."
        ) from exc

    db.refresh(player)
    return player


def delete_player(db: Session, player: Player) -> None:
    """Delete a player belonging to an owned team."""
    db.delete(player)
    db.commit()
