import json
from pathlib import Path
from typing import Dict, Optional

class VocabLoader:
    def __init__(self, filepath: Path) -> None:
        self.id_to_token: Dict[int, str] = {}
        self._token_to_id: Dict[str, int] = {}

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                raw_vocab: Dict[str, int] = json.load(f)
        except FileNotFoundError:
            raise RuntimeError(f"Vocabulary file not found at {filepath}")
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Error parsing vocabulary JSON: {e}")

        for token_str, token_id in raw_vocab.items():
            self.id_to_token[token_id] = token_str
            self._token_to_id[token_str] = token_id

    def get_token_id(self, token: str) -> Optional[int]:
        return self._token_to_id.get(token)
