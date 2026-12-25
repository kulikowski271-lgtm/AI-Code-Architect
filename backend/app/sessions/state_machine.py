from app.sessions.models import SessionState


class InvalidTransitionError(Exception):
    pass


ALLOWED_TRANSITIONS = {
    SessionState.INTERVIEW: {
        SessionState.PLAN,
        SessionState.FAILED,
    },
    SessionState.PLAN: {
        SessionState.PLAN_APPROVAL,
        SessionState.FAILED,
    },
    SessionState.PLAN_APPROVAL: {
        SessionState.PLAN,
        SessionState.CODING,
        SessionState.FAILED,
    },
    SessionState.CODING: {
        SessionState.DIFF_APPROVAL,
        SessionState.FAILED,
    },
    SessionState.DIFF_APPROVAL: {
        SessionState.CODING,
        SessionState.COMMAND_EXECUTION,
        SessionState.FAILED,
    },
    SessionState.COMMAND_EXECUTION: {
        SessionState.CODING,
        SessionState.COMPLETED,
        SessionState.FAILED,
    },
    SessionState.COMPLETED: set(),
    SessionState.FAILED: set(),
}


def validate_transition(
    current_state: SessionState,
    new_state: SessionState,
) -> None:
    allowed_states = ALLOWED_TRANSITIONS[current_state]

    if new_state not in allowed_states:
        raise InvalidTransitionError(
            f"Nie mozna przejsc ze stanu "
            f"{current_state.value} do {new_state.value}."
        )