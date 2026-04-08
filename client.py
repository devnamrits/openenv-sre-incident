from openenv.core.env_client import EnvClient
from openenv.core.client_types import StepResult
from models import SREAction, SREObservation, SREState

class SREEnvClient(EnvClient[SREAction, SREObservation, SREState]):
    def _step_payload(self, action: SREAction) -> dict:
        return {"command": action.command}

    def _parse_result(self, payload: dict) -> StepResult:
        obs_data = payload.get("observation", {})
        return StepResult(
            observation=SREObservation(
                done=payload.get("done", False),
                reward=payload.get("reward", 0.0),
                server_status=obs_data.get("server_status", "UNKNOWN"),
                cpu_usage=obs_data.get("cpu_usage", 0.0),
                recent_logs=obs_data.get("recent_logs", ""),
                echoed_message=obs_data.get("echoed_message", ""),
            ),
            reward=payload.get("reward", 0.0),
            done=payload.get("done", False),
        )

    def _parse_state(self, payload: dict) -> SREState:
        return SREState(
            episode_id=payload.get("episode_id"),
            step_count=payload.get("step_count", 0),
            incident_type=payload.get("incident_type", ""),
            max_steps=payload.get("max_steps", 10),
        )