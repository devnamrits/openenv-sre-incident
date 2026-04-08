from openenv.core.env_server import create_fastapi_app
from .environment import SREEnvironment
from models import SREAction, SREObservation

# Pass the environment and the required Pydantic typing classes
app = create_fastapi_app(SREEnvironment, SREAction, SREObservation)