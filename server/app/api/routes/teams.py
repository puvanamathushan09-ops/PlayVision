"""Coach-scoped basketball team CRUD REST API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_coach, verify_csrf
from app.db.session import get_db
from app.models.coach import Coach
from app.schemas.team import TeamCreateRequest, TeamResponse, TeamUpdateRequest
from app.services.teams.service import (
    create_team,
    delete_team,
    get_team_by_id,
    list_teams,
    update_team,
)

router = APIRouter(prefix="/teams", tags=["teams"])


@router.post("", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
def create_team_endpoint(
    payload: TeamCreateRequest,
    _csrf: None = Depends(verify_csrf),
    current_coach: Coach = Depends(get_current_coach),
    db: Session = Depends(get_db),
) -> TeamResponse:
    """Create a new basketball team owned by the authenticated coach."""
    team = create_team(db, coach_id=current_coach.id, payload=payload)
    return TeamResponse.model_validate(team)


@router.get("", response_model=list[TeamResponse])
def list_teams_endpoint(
    current_coach: Coach = Depends(get_current_coach),
    db: Session = Depends(get_db),
) -> list[TeamResponse]:
    """List all basketball teams owned by the authenticated coach."""
    teams = list_teams(db, coach_id=current_coach.id)
    return [TeamResponse.model_validate(team) for team in teams]


@router.get("/{team_id}", response_model=TeamResponse)
def get_team_endpoint(
    team_id: int,
    current_coach: Coach = Depends(get_current_coach),
    db: Session = Depends(get_db),
) -> TeamResponse:
    """Retrieve a single basketball team owned by the authenticated coach."""
    team = get_team_by_id(db, coach_id=current_coach.id, team_id=team_id)
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found.",
        )
    return TeamResponse.model_validate(team)


@router.patch("/{team_id}", response_model=TeamResponse)
def update_team_endpoint(
    team_id: int,
    payload: TeamUpdateRequest,
    _csrf: None = Depends(verify_csrf),
    current_coach: Coach = Depends(get_current_coach),
    db: Session = Depends(get_db),
) -> TeamResponse:
    """Update a basketball team owned by the authenticated coach."""
    team = get_team_by_id(db, coach_id=current_coach.id, team_id=team_id)
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found.",
        )
    updated = update_team(db, team=team, payload=payload)
    return TeamResponse.model_validate(updated)


@router.delete("/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_team_endpoint(
    team_id: int,
    _csrf: None = Depends(verify_csrf),
    current_coach: Coach = Depends(get_current_coach),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a basketball team owned by the authenticated coach."""
    team = get_team_by_id(db, coach_id=current_coach.id, team_id=team_id)
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found.",
        )
    delete_team(db, team=team)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
