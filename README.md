# OpenEnv: SRE Incident Resolution Simulation

An infrastructure simulation environment built on Meta's [OpenEnv](https://github.com/meta-pytorch/OpenEnv) framework. In this environment, an LLM agent acts as a Site Reliability Engineer (SRE), diagnosing server telemetry and executing bash/system operations to resolve high-severity infrastructure incidents.

This project implements a complete Client/Server ASGI architecture using FastAPI, WebSockets, and strictly typed Pydantic data contracts, packaged within an optimized Docker container.

## 🏗️ Architecture & State Machine

The environment departs from traditional "toy" RL games and simulates realistic infrastructure bottlenecks. The state machine evaluates terminal commands sent by the agent against three specific failure conditions:

1. **Task 1: The Compute Bottleneck (Easy)**
    * **State:** CPU pinned at 99% due to a rogue process (PID 4052).
    * **Resolution Contract:** Agent must identify the PID from the logs and execute a `kill -9 4052` command.
2. **Task 2: Service Orchestration Failure (Medium)**
    * **State:** `api-gateway.service` has crashed, returning connection refused errors.
    * **Resolution Contract:** Agent must execute a `systemctl restart api-gateway` command.
3. **Task 3: Transaction Deadlock (Hard)**
    * **State:** PostgreSQL lock timeout caused by a blocking transaction (ID 8991).
    * **Resolution Contract:** Agent must identify the blocking transaction and issue a `terminate 8991` command.

**Reward Function:** The environment operates on a strict binary evaluation. A successful resolution command yields a `1.0` reward and a `done=True` state. Invalid commands yield `0.0` and progress the step counter until the SLA is breached (Max Steps = 10).

## 🗄️ API Data Contracts

The Observation and Action spaces are strictly typed to guarantee interface compliance between the LLM client and the environment server.

**Observation Space (What the Agent Sees):**
class SREObservation(Observation):
server_status: str     # "CRITICAL" | "HEALTHY"
cpu_usage: float       # 0.0 - 100.0
recent_logs: str       # Tail of server logs / error traces
echoed_message: str    # System feedback from the previous action

**Action Space (What the Agent Executes):**
class SREAction(Action):
command: str           # The raw terminal command to execute

## 🚀 Local Execution & Testing

The project utilizes `uv` for hyper-fast dependency resolution and Python 3.10 to guarantee ML ecosystem stability.

### 1. Environment Setup
# Clone the repository
git clone <your-repo-url>
cd openenv-sre-incident

# Initialize the uv environment
uv venv --python 3.10
source .venv/bin/activate

# Install dependencies
uv pip install -r requirements.txt

### 2. Running the Infrastructure
To run the environment, you must execute the Server (FastAPI) and the Client (Inference logic) concurrently.

**Terminal 1 (Backend Server):**
uvicorn server.app:app --host 0.0.0.0 --port 8000

**Terminal 2 (Agent Inference):**
Ensure your API keys are exported before running the client.
```bash
export API_BASE_URL="https://api-inference.huggingface.co/v1/"
export MODEL_NAME="meta-llama/Meta-Llama-3-8B-Instruct"
export HF_TOKEN="your_hf_token_here"
```

python inference.py

## 🐳 Containerization

The environment is built on a lightweight `python:3.10-slim` base image, guaranteeing an execution footprint of <8GB RAM and <2 vCPUs, fully compliant with Hugging Face Space deployment constraints.

# Build the image
``
docker build -t sre-incident-env -f server/Dockerfile .
``

# Run the container (maps port 8000)
``
docker run -p 8000:8000 sre-incident-env
``

## 📂 Project Structure

```text
├── inference.py            # Async OpenAI client and evaluation loop
├── models.py               # Pydantic data contracts (Action/Observation)
├── client.py               # WebSocket client translator
├── openenv.yaml            # Environment deployment manifest
├── requirements.txt        # Locked dependency graph
└── server/
   ├── app.py              # ASGI FastAPI application
   ├── environment.py      # Core state machine and game logic
   └── Dockerfile          # Container build instructions
```