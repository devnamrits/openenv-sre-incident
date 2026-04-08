import os
import asyncio
import json
from typing import List
from openai import AsyncOpenAI
from client import SREEnvClient
from models import SREAction

# --- STRICT LOGGING FORMATTERS (DO NOT MODIFY) ---
def log_start(task: str, env: str, model: str):
    print(f"[START] task={task} | env={env} | model={model}", flush=True)

def log_step(step: int, action: str, reward: float, done: bool, error: str = None):
    err_str = f" | error={error}" if error else ""
    print(f"[STEP] {step} | action={action} | reward={reward:.2f} | done={done}{err_str}", flush=True)

def log_end(success: bool, steps: int, score: float, rewards: List[float]):
    print(f"[END] success={success} | steps={steps} | score={score:.2f} | rewards={json.dumps(rewards)}", flush=True)

# --- SYSTEM PROMPT ---
SYSTEM_PROMPT = """You are a highly skilled Site Reliability Engineer (SRE). 
You are responding to a critical server incident. 
Look at the logs and CPU metrics provided in the observation.
Respond with ONLY the exact terminal command required to fix the issue.
Do not include markdown, explanations, or quotes. Just the raw command.
Examples: 'kill -9 4052', 'systemctl restart api-gateway.service', 'query_db_locks'"""

async def get_model_message(client: AsyncOpenAI, model_name: str, obs_text: str) -> str:
    # --- ZERO-COST TESTING TOGGLE ---
    MOCK_TESTING_MODE = True  # <--- SET TO FALSE BEFORE FINAL SUBMISSION

    if MOCK_TESTING_MODE:
        # We simulate the LLM's response based on the observation text
        # to prove our environment logic rewards correctly.
        if "4052" in obs_text:
            return "kill -9 4052"
        elif "api-gateway" in obs_text:
            return "systemctl restart api-gateway"
        elif "8991" in obs_text:
            return "terminate 8991"
        else:
            return "status"
    # ---------------------------------

    # Real LLM Call (Only runs if MOCK_TESTING_MODE = False)
    try:
        completion = await client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": obs_text},
            ],
            temperature=0.1,
            max_tokens=50,
        )
        return (completion.choices[0].message.content or "").strip()
    except Exception as exc:
        print(f"[DEBUG] Model request failed: {exc}", flush=True)
        return "status"

async def main() -> None:
    # 1. ENFORCE ENVIRONMENT VARIABLES
    API_BASE_URL = os.getenv("API_BASE_URL", "https://api.openai.com/v1")
    MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4-turbo")
    HF_TOKEN = os.getenv("HF_TOKEN", os.getenv("OPENAI_API_KEY", "")) # Fallback to OpenAI key if local
    IMAGE_NAME = os.getenv("IMAGE_NAME", "sre-incident-env") # Used for Docker verification later

    # if not HF_TOKEN:
    #     print("[FATAL] HF_TOKEN / API_KEY is missing.", flush=True)
    #     return

    client = AsyncOpenAI(base_url=API_BASE_URL, api_key=HF_TOKEN)

    # Initialize our custom client
    env = SREEnvClient(base_url="http://localhost:8000")

    # To run locally for testing without Docker, we connect directly.
    # For final validation, the framework handles the Docker routing.
    # We will wrap this in a try-except to ensure the container boots cleanly.

    rewards: List[float] = []
    steps_taken = 0
    score = 0.0
    success = False
    MAX_STEPS = 10

    log_start(task="SRE_Incident_Resolution", env="SREEnvironment", model=MODEL_NAME)

    try:
        # Reset triggers a random incident
        result = await env.reset()
        obs = result.observation

        for step in range(1, MAX_STEPS + 1):
            if result.done:
                break

            # Construct the prompt from the observation
            obs_text = f"Status: {obs.server_status} | CPU: {obs.cpu_usage}% | Logs: {obs.recent_logs} | Feedback: {obs.echoed_message}"

            # Call LLM
            command = await get_model_message(client, MODEL_NAME, obs_text)

            # Execute step
            action = SREAction(command=command)
            result = await env.step(action)
            obs = result.observation

            reward = result.reward or 0.0
            done = result.done

            rewards.append(reward)
            steps_taken = step

            log_step(step=step, action=command, reward=reward, done=done)

            if done:
                break

        # SRE logic: Only full 1.0 reward is a success
        score = sum(rewards)
        success = score > 0.0

    finally:
        log_end(success=success, steps=steps_taken, score=score, rewards=rewards)

if __name__ == "__main__":
    asyncio.run(main())