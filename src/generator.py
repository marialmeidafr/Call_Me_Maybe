import json
import sys
from pathlib import Path
from typing import Any
import numpy as np

from llm_sdk import Small_LLM_Model
from src.vocab_loader import VocabLoader
from src.models import FunctionDefinition, TestPrompt

class LLMEngine:
    def __init__(self) -> None:
        print("Initializing a LLM engine...")
        self.model: Any = Small_LLM_Model()
        vocab_path_str: str = str(self.model.get_path_to_vocab_file())
        self.vocab = VocabLoader(Path(vocab_path_str))
        self.quotation = self._require_token_id('"')
        self.two_points = self._require_token_id(':')
        self.open_brace = self._require_token_id('{')
        allowed_chars = set("abcdefghijklmnopqrstuvwxyzABCDEF"
                            "GHIJKLMNOPQRSTUVWXYZ0123456789"
                            "\"{}:,.-_()[]+*?!'\\/|@#$%&=")
        json_allowed_tokens = set()
        
        