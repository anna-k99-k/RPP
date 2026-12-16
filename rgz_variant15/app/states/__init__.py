from app.states.base import State


class Submitted(State):
    name = "submitted"
    allowed_actions = {
        "start_check": "secretary",
        "withdraw": "applicant",
    }


class OnCheck(State):
    name = "on_check"
    allowed_actions = {
        "check_documents": "secretary",
        "check_score": "committee",
        "withdraw": "applicant",
    }


class NeedsRevision(State):
    name = "needs_revision"
    allowed_actions = {
        "resubmit": "applicant",
        "expire_revision": "system",
        "withdraw": "applicant",
    }


class ReadyForDecision(State):
    name = "ready_for_decision"
    allowed_actions = {
        "approve": "committee",
        "reject": "committee",
        "withdraw": "applicant",
    }


class AwaitingOriginal(State):
    name = "awaiting_original"
    allowed_actions = {
        "confirm_original": "secretary",
        "enroll": "committee",
        "expire_original": "system",
        "withdraw": "applicant",
    }


class Enrolled(State):
    name = "enrolled"


class Rejected(State):
    name = "rejected"


class Withdrawn(State):
    name = "withdrawn"


class Expired(State):
    name = "expired"


STATES = {
    "submitted": Submitted,
    "on_check": OnCheck,
    "needs_revision": NeedsRevision,
    "ready_for_decision": ReadyForDecision,
    "awaiting_original": AwaitingOriginal,
    "enrolled": Enrolled,
    "rejected": Rejected,
    "withdrawn": Withdrawn,
    "expired": Expired,
}


def get_state(status: str) -> State:
    state_class = STATES.get(status)

    if state_class is None:
        raise ValueError(f"Неизвестное состояние: {status}")

    return state_class()
