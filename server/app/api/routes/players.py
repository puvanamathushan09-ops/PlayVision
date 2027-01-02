"""Coach-scoped basketball player CRUD REST API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_coach, verify_csrf
from app.db.session import get_db
from app.models.coach import Coach
from app.schemas.player import PlayerCreateRequest, PlayerResponse, PlayerUpdateRequest
from app.services.players.service import (
    DuplicateActiveJerseyError,
    create_player,
    delete_player,
    get_player_by_id_for_coach,
    list_team_players,
    update_player,
)
from app.services.teams.service import get_team_by_id

router = APIRouter(tags=["players"])


@router.post(
    "/teams/{team_id}/players",
    response_model=PlayerResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_player_endpoint(
    team_id: int,
    payload: PlayerCreateRequest,
    _csrf: None = Depends(verify_csrf),
    current_coach: Coach = Depends(get_current_coach),
    db: Session = Depends(get_db),
) -> PlayerResponse:
    """Add a player to a team owned by the authenticated coach."""
    team = get_team_by_id(db, coach_id=current_coach.id, team_id=team_id)
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found.",
        )
    try:
        player = create_player(db, team=team, payload=payload)
    except DuplicateActiveJerseyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return PlayerResponse.model_validate(player)


@router.get("/teams/{team_id}/players", response_model=list[PlayerResponse])
def list_team_players_endpoint(
    team_id: int,
    active_only: bool = Query(default=False),
    current_coach: Coach = Depends(get_current_coach),
    db: Session = Depends(get_db),
) -> list[PlayerResponse]:
    """List players for a team owned by the authenticated coach."""
    team = get_team_by_id(db, coach_id=current_coach.id, team_id=team_id)
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found.",
        )
    players = list_team_players(db, team_id=team.id, active_only=active_only)
    return [PlayerResponse.model_validate(player) for player in players]


@router.get("/players/{player_id}", response_model=PlayerResponse)
def get_player_endpoint(
    player_id: int,
    current_coach: Coach = Depends(get_current_coach),
    db: Session = Depends(get_db),
) -> PlayerResponse:
    """Retrieve a single player owned by the authenticated coach."""
    player = get_player_by_id_for_coach(db, coach_id=current_coach.id, player_id=player_id)
    if player is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Player not found.",
        )
    return PlayerResponse.model_validate(player)


@router.patch("/players/{player_id}", response_model=PlayerResponse)
def update_player_endpoint(
    player_id: int,
    payload: PlayerUpdateRequest,
    _csrf: None = Depends(verify_csrf),
    current_coach: Coach = Depends(get_current_coach),
    db: Session = Depends(get_db),
) -> PlayerResponse:
    """Update a player owned by the authenticated coach."""
    player = get_player_by_id_for_coach(db, coach_id=current_coach.id, player_id=player_id)
    if player is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Player not found.",
        )
    try:
        updated = update_player(db, player=player, payload=payload)
    except DuplicateActiveJerseyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return PlayerResponse.model_validate(updated)


@router.delete("/players/{player_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_player_endpoint(
    player_id: int,
    _csrf: None = Depends(verify_csrf),
    current_coach: Coach = Depends(get_current_coach),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a player owned by the authenticated coach."""
    player = get_player_by_id_for_coach(db, coach_id=current_coach.id, player_id=player_id)
    if player is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Player not found.",
        )
    delete_player(db, player=player)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
