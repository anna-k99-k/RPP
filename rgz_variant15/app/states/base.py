class State:
    name = ""
    allowed_actions = {}

    def can_perform(self, action: str, role: str) -> bool:
        return self.allowed_actions.get(action) == role
