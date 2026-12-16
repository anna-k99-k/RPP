from contextlib import asynccontextmanager
from datetime import datetime
from uuid import UUID, uuid4

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError

from app.database import SessionLocal, engine
from app.models import Application, ApplicationHistory
from app.schemas import (
    ActionRequest,
    ApplicationCreate,
    ApplicationListResponse,
    ApplicationResponse,
    HistoryResponse,
)
from app.states import get_state
from app.transitions import TransitionError, apply_action


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(
    title="Admission Committee API",
    description="API для обработки заявлений абитуриентов",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(TransitionError)
async def transition_error_handler(request: Request, exc: TransitionError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.code, "detail": exc.detail},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
):
    return JSONResponse(
        status_code=422,
        content={
            "error": "VALIDATION_ERROR",
            "detail": "Переданы некорректные данные.",
        },
    )


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR",
            "detail": str(exc.detail),
        },
    )


async def get_application_or_404(
    session,
    application_id: UUID,
) -> Application:
    application = await session.get(Application, application_id)

    if application is None:
        raise HTTPException(
            status_code=404,
            detail="Заявление не найдено.",
        )

    return application


@app.post(
    "/api/v1/applications",
    response_model=ApplicationResponse,
    status_code=201,
)
async def create_application(
    data: ApplicationCreate,
    x_role: str = Header(..., alias="X-Role"),
    x_actor: str = Header(..., alias="X-Actor"),
):
    if x_role != "applicant":
        raise TransitionError(
            "FORBIDDEN_ROLE",
            "Создавать заявление может только абитуриент.",
            403,
        )

    async with SessionLocal() as session:
        async with session.begin():
            application = Application(
                number=f"APP-{uuid4().hex[:10].upper()}",
                status="submitted",
                applicant_name=data.applicant_name,
                email=data.email,
                phone=data.phone,
                program_name=data.program_name,
                total_score=data.total_score,
                docs_check="pending",
                score_check="pending",
                original_submitted=False,
            )

            session.add(application)
            await session.flush()

            history = ApplicationHistory(
                application_id=application.id,
                action="create",
                from_status=None,
                to_status="submitted",
                actor_role=x_role,
                actor=x_actor,
                comment="Заявление создано.",
            )
            session.add(history)

        await session.refresh(application)
        return application


@app.get(
    "/api/v1/applications",
    response_model=ApplicationListResponse,
)
async def list_applications(
    status: list[str] | None = Query(default=None),
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    applicant_name: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    async with SessionLocal() as session:
        query = select(Application)
        count_query = select(func.count()).select_from(Application)

        filters = []

        if status:
            filters.append(Application.status.in_(status))

        if created_from:
            filters.append(Application.created_at >= created_from)

        if created_to:
            filters.append(Application.created_at <= created_to)

        if applicant_name:
            filters.append(
                Application.applicant_name.ilike(f"%{applicant_name}%")
            )

        if filters:
            query = query.where(*filters)
            count_query = count_query.where(*filters)

        total = await session.scalar(count_query)

        query = (
            query.order_by(Application.created_at.desc())
            .limit(limit)
            .offset(offset)
        )

        result = await session.scalars(query)

        return {
            "items": result.all(),
            "total": total or 0,
        }


@app.get(
    "/api/v1/applications/{application_id}",
    response_model=ApplicationResponse,
)
async def get_application(application_id: UUID):
    async with SessionLocal() as session:
        return await get_application_or_404(session, application_id)


@app.get("/api/v1/applications/{application_id}/actions")
async def get_available_actions(
    application_id: UUID,
    x_role: str = Header(..., alias="X-Role"),
):
    async with SessionLocal() as session:
        application = await get_application_or_404(
            session,
            application_id,
        )

        state = get_state(application.status)

        actions = [
            action
            for action, role in state.allowed_actions.items()
            if role == x_role
        ]

        return {"actions": actions}


@app.post(
    "/api/v1/applications/{application_id}/actions/{action}",
    response_model=ApplicationResponse,
)
async def perform_action(
    application_id: UUID,
    action: str,
    payload: ActionRequest = ActionRequest(),
    x_role: str = Header(..., alias="X-Role"),
    x_actor: str = Header(..., alias="X-Actor"),
):
    async with SessionLocal() as session:
        async with session.begin():
            application = await get_application_or_404(
                session,
                application_id,
            )

            history_data = apply_action(
                application=application,
                action=action,
                role=x_role,
                comment=payload.comment,
                result=payload.result,
                reason=payload.reason,
            )

            history = ApplicationHistory(
                application_id=application.id,
                action=history_data["action"],
                from_status=history_data["from_status"],
                to_status=history_data["to_status"],
                actor_role=x_role,
                actor=x_actor,
                comment=history_data["comment"],
            )

            session.add(history)
            await session.flush()

        await session.refresh(application)
        return application


@app.get(
    "/api/v1/applications/{application_id}/history",
    response_model=list[HistoryResponse],
)
async def get_application_history(application_id: UUID):
    async with SessionLocal() as session:
        await get_application_or_404(session, application_id)

        result = await session.scalars(
            select(ApplicationHistory)
            .where(ApplicationHistory.application_id == application_id)
            .order_by(ApplicationHistory.occurred_at.asc())
        )

        return result.all()


@app.get("/health")
async def health():
    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))

        return {"status": "ok", "db": "ok"}

    except SQLAlchemyError:
        return JSONResponse(
            status_code=503,
            content={
                "error": "DATABASE_UNAVAILABLE",
                "detail": "База данных недоступна.",
            },
        )
