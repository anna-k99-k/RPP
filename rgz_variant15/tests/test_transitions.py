import pytest

from app.models import Application
from app.transitions import TransitionError, apply_action


def create_application(total_score=160):
    return Application(
        number="APP-TEST-001",
        status="submitted",
        applicant_name="Иванов Иван Иванович",
        email="ivanov@example.com",
        phone="+79990000000",
        program_name="Менеджмент",
        total_score=total_score,
        docs_check="pending",
        score_check="pending",
        original_submitted=False,
    )


def test_start_check():
    application = create_application()

    result = apply_action(application, "start_check", "secretary")

    assert application.status == "on_check"
    assert result["from_status"] == "submitted"
    assert result["to_status"] == "on_check"


def test_parallel_checks_approved():
    application = create_application()
    application.status = "on_check"

    apply_action(
        application, "check_documents", "secretary", result="approved"
    )

    assert application.status == "on_check"
    assert application.docs_check == "approved"

    apply_action(
        application, "check_score", "committee", result="approved"
    )

    assert application.status == "ready_for_decision"


def test_documents_rejected_requires_revision():
    application = create_application()
    application.status = "on_check"

    apply_action(
        application, "check_documents", "secretary", result="rejected"
    )
    apply_action(
        application, "check_score", "committee", result="approved"
    )

    assert application.status == "needs_revision"
    assert application.revision_deadline is not None


def test_resubmit_resets_checks():
    application = create_application()
    application.status = "needs_revision"
    application.docs_check = "rejected"
    application.score_check = "approved"

    apply_action(application, "resubmit", "applicant")

    assert application.status == "on_check"
    assert application.docs_check == "pending"
    assert application.score_check == "pending"
    assert application.revision_deadline is None


def test_approve_and_enroll():
    application = create_application()
    application.status = "ready_for_decision"

    apply_action(application, "approve", "committee")

    assert application.status == "awaiting_original"
    assert application.original_deadline is not None

    apply_action(application, "confirm_original", "secretary")

    assert application.original_submitted is True
    assert application.status == "awaiting_original"

    apply_action(application, "enroll", "committee")

    assert application.status == "enrolled"


def test_reject_with_reason():
    application = create_application()
    application.status = "ready_for_decision"

    apply_action(
        application,
        "reject",
        "committee",
        reason="Недостаточно конкурсных баллов",
    )

    assert application.status == "rejected"
    assert application.rejection_reason == "Недостаточно конкурсных баллов"


def test_withdraw():
    application = create_application()

    apply_action(application, "withdraw", "applicant")

    assert application.status == "withdrawn"


def test_expire_revision():
    application = create_application()
    application.status = "needs_revision"

    apply_action(application, "expire_revision", "system")

    assert application.status == "expired"


def test_expire_original():
    application = create_application()
    application.status = "awaiting_original"

    apply_action(application, "expire_original", "system")

    assert application.status == "expired"


def test_passing_score_validation():
    application = create_application(total_score=130)
    application.status = "ready_for_decision"

    with pytest.raises(TransitionError) as error:
        apply_action(application, "approve", "committee")

    assert error.value.status_code == 422
    assert error.value.code == "VALIDATION_ERROR"
    assert application.status == "ready_for_decision"


def test_invalid_check_result():
    application = create_application()
    application.status = "on_check"

    with pytest.raises(TransitionError) as error:
        apply_action(
            application, "check_documents", "secretary", result="maybe"
        )

    assert error.value.status_code == 422


def test_wrong_role():
    application = create_application()

    with pytest.raises(TransitionError) as error:
        apply_action(application, "start_check", "applicant")

    assert error.value.status_code == 403
    assert error.value.code == "FORBIDDEN_ROLE"


def test_action_not_allowed_in_final_state():
    application = create_application()
    application.status = "enrolled"

    with pytest.raises(TransitionError) as error:
        apply_action(application, "withdraw", "applicant")

    assert error.value.status_code == 409
    assert error.value.code == "ACTION_NOT_ALLOWED"


def test_enroll_without_original():
    application = create_application()
    application.status = "awaiting_original"

    with pytest.raises(TransitionError) as error:
        apply_action(application, "enroll", "committee")

    assert error.value.status_code == 422
    assert application.status == "awaiting_original"
