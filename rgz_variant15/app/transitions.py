from datetime import datetime, timedelta, timezone

from app.models import Application


PASSING_SCORE = 140


class TransitionError(Exception):
    def __init__(self, code: str, detail: str, status_code: int):
        self.code = code
        self.detail = detail
        self.status_code = status_code
        super().__init__(detail)


def check_role(action: str, role: str, application: Application):
    from app.states import get_state

    state = get_state(application.status)

    if not state.can_perform(action, role):
        status_code = 403 if action in state.allowed_actions else 409

        error_code = "FORBIDDEN_ROLE" if status_code == 403 else "ACTION_NOT_ALLOWED"

        raise TransitionError(
            error_code,
            "Действие недоступно для данной роли в текущем состоянии.",
            status_code,
        )


def apply_action(
    application: Application,
    action: str,
    role: str,
    comment: str | None = None,
    result: str | None = None,
    reason: str | None = None,
):
    check_role(action, role, application)

    old_status = application.status
    now = datetime.now(timezone.utc)

    if action == "start_check":
        application.status = "on_check"

    elif action in ("check_documents", "check_score"):
        if result not in ("approved", "rejected"):
            raise TransitionError(
                "VALIDATION_ERROR",
                "Укажите результат проверки: approved или rejected.",
                422,
            )

        if action == "check_documents":
            application.docs_check = result
        else:
            application.score_check = result

        # Обе параллельные проверки должны завершиться.
        if (
            application.docs_check != "pending"
            and application.score_check != "pending"
        ):
            if application.docs_check == "rejected":
                application.status = "needs_revision"
                application.revision_deadline = now + timedelta(days=10)

            elif application.score_check == "rejected":
                application.status = "rejected"
                application.rejection_reason = (
                    "Недостаточное количество баллов"
                )

            else:
                application.status = "ready_for_decision"

    elif action == "resubmit":
        application.docs_check = "pending"
        application.score_check = "pending"
        application.revision_deadline = None
        application.status = "on_check"

    elif action == "expire_revision":
        application.status = "expired"

    elif action == "approve":
        if application.total_score < PASSING_SCORE:
            raise TransitionError(
                "VALIDATION_ERROR",
                f"Необходимо набрать не менее {PASSING_SCORE} баллов.",
                422,
            )

        application.status = "awaiting_original"
        application.original_deadline = now + timedelta(days=7)

    elif action == "reject":
        if not reason or not reason.strip():
            raise TransitionError(
                "VALIDATION_ERROR",
                "Укажите причину отказа.",
                422,
            )

        application.rejection_reason = reason.strip()
        application.status = "rejected"

    elif action == "confirm_original":
        application.original_submitted = True

    elif action == "enroll":
        if not application.original_submitted:
            raise TransitionError(
                "VALIDATION_ERROR",
                "Оригинал документа ещё не представлен.",
                422,
            )

        application.status = "enrolled"

    elif action == "expire_original":
        if application.original_submitted:
            raise TransitionError(
                "VALIDATION_ERROR",
                "Оригинал документа уже представлен.",
                422,
            )

        application.status = "expired"

    elif action == "withdraw":
        application.status = "withdrawn"

    else:
        raise TransitionError(
            "ACTION_NOT_ALLOWED",
            "Неизвестное действие.",
            409,
        )

    application.updated_at = now

    return {
        "action": action,
        "from_status": old_status,
        "to_status": application.status,
        "comment": comment,
    }
