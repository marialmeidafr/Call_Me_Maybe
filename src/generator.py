import json
import sys
from pathlib import Path
import numpy as np

from llm_sdk import Small_LLM_Model
from src.vocab_loader import VocabLoader
from src.models import FunctionDefinition, TestPrompt

class LLMEngine:
    def __init__(self) -> None:
        
        