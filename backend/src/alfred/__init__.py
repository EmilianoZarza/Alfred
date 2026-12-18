"""Alfred - Personal AI Voice Assistant with Silver Pearl Neural Orb."""

__version__ = "0.1.0"
__author__ = "Emiliano"
__description__ = "Alfred - Your personal AI voice assistant"

from alfred.config.settings import settings
from alfred.agents.agent import alfred_agent

__all__ = [
    "settings",
    "alfred_agent",
]