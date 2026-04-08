from openenv.core.env_server import Action, Observation, State

class SREAction(Action):
    command: str

class SREObservation(Observation):
    server_status: str
    cpu_usage: float
    recent_logs: str
    echoed_message: str

class SREState(State):
    incident_type: str = ""
    max_steps: int = 10