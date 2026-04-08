import random
import uuid
from openenv.core.env_server import Environment
from models import SREAction, SREObservation, SREState

INCIDENTS = ["EASY_CPU_SPIKE", "MEDIUM_SERVICE_CRASH", "HARD_DB_DEADLOCK"]

class SREEnvironment(Environment):
    SUPPORTS_CONCURRENT_SESSIONS = True
    MAX_STEPS = 10

    def __init__(self):
        self._state = SREState()
        self._is_resolved = False

    def reset(self, seed=None, episode_id=None, **kwargs) -> SREObservation:
        incident = random.choice(INCIDENTS)
        self._is_resolved = False
        self._state = SREState(
            episode_id=episode_id or str(uuid.uuid4()),
            step_count=0,
            incident_type=incident,
            max_steps=self.MAX_STEPS
        )

        if incident == "EASY_CPU_SPIKE":
            logs = "[ALERT] CPU at 99%. Rogue process PID 4052."
            cpu = 99.0
        elif incident == "MEDIUM_SERVICE_CRASH":
            logs = "[FATAL] api-gateway.service failed. Connection refused."
            cpu = 15.0
        else:
            logs = "[ERROR] Postgres lock timeout. Transaction 8991 blocked."
            cpu = 45.0

        return SREObservation(
            done=False,
            reward=0.0,
            server_status="CRITICAL",
            cpu_usage=cpu,
            recent_logs=logs,
            echoed_message="System initialized. Awaiting SRE commands."
        )

    def step(self, action: SREAction, timeout_s=None, **kwargs) -> SREObservation:
        command = action.command.strip().lower()
        self._state.step_count += 1

        reward = 0.0
        feedback = ""
        cpu = 10.0

        # State Evaluation
        if self._state.incident_type == "EASY_CPU_SPIKE":
            if "kill" in command and "4052" in command:
                self._is_resolved = True
                reward = 1.0
                feedback = "Process 4052 terminated. CPU stabilized."
            else:
                cpu = 99.0
                feedback = f"Command '{command}' ineffective. CPU still 99%."

        elif self._state.incident_type == "MEDIUM_SERVICE_CRASH":
            if "restart" in command and "api" in command:
                self._is_resolved = True
                reward = 1.0
                feedback = "api-gateway.service restarted successfully."
            else:
                feedback = f"Command '{command}' ineffective. Service down."

        elif self._state.incident_type == "HARD_DB_DEADLOCK":
            if ("terminate" in command or "kill" in command) and "8991" in command:
                self._is_resolved = True
                reward = 1.0
                feedback = "Transaction 8991 terminated. Locks cleared."
            else:
                feedback = f"Command '{command}' ineffective. Deadlock persists."

        # Resolution Check
        done = self._is_resolved or self._state.step_count >= self.MAX_STEPS
        status = "HEALTHY" if self._is_resolved else "CRITICAL"
        logs = "[INFO] Incident resolved." if self._is_resolved else "[ALERT] Incident ongoing."

        if self._state.step_count >= self.MAX_STEPS and not self._is_resolved:
            logs = "[FATAL] SLA breached. System offline."

        return SREObservation(
            done=done,
            reward=reward,
            server_status=status,
            cpu_usage=cpu,
            recent_logs=logs,
            echoed_message=feedback
        )

    @property
    def state(self) -> SREState:
        return self._state