"""JSON API routes. Both the web and API call the same services."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..services import tasks as task_service
from ..services.tokens import ApiPrincipal, TokenService
from .schemas import TaskCreateIn, TaskOut, TaskUpdateIn

router = APIRouter(prefix="/api/v1")


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.db.session() as session:
        yield session


async def api_principal(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    authorization: Annotated[str | None, Header()] = None,
) -> ApiPrincipal:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    tokens: TokenService = request.app.state.tokens
    principal = await tokens.verify(session, authorization.removeprefix("Bearer ").strip())
    if principal is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return principal


@router.get("/tasks", response_model=list[TaskOut], tags=["tasks"])
async def list_tasks(
    principal: Annotated[ApiPrincipal, Depends(api_principal)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[TaskOut]:
    principal.require("todos:read")
    tasks = await task_service.list_tasks(session, user_id=principal.user.id)
    return [TaskOut.model_validate(task) for task in tasks]


@router.get("/tasks/{task_id}", response_model=TaskOut, tags=["tasks"])
async def get_task(
    task_id: int,
    principal: Annotated[ApiPrincipal, Depends(api_principal)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskOut:
    principal.require("todos:read")
    task = await task_service.get_task(session, user_id=principal.user.id, task_id=task_id)
    return TaskOut.model_validate(task)


@router.post("/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED, tags=["tasks"])
async def create_task(
    payload: TaskCreateIn,
    principal: Annotated[ApiPrincipal, Depends(api_principal)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskOut:
    principal.require("todos:write")
    task = await task_service.create_task(
        session,
        user_id=principal.user.id,
        title=payload.title,
        category=payload.category,
    )
    return TaskOut.model_validate(task)


@router.patch("/tasks/{task_id}", response_model=TaskOut, tags=["tasks"])
async def update_task(
    task_id: int,
    payload: TaskUpdateIn,
    principal: Annotated[ApiPrincipal, Depends(api_principal)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskOut:
    principal.require("todos:write")
    task = await task_service.update_task(
        session,
        user_id=principal.user.id,
        task_id=task_id,
        title=payload.title,
        category=payload.category,
    )
    return TaskOut.model_validate(task)


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["tasks"])
async def delete_task(
    task_id: int,
    principal: Annotated[ApiPrincipal, Depends(api_principal)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    principal.require("todos:write")
    await task_service.delete_task(session, user_id=principal.user.id, task_id=task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
