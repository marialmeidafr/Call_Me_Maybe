import json
from pathlib import Path
from typing import Dict, Optional
from pydantic import BaseModel, PrivateAttr


class VocabLoader(BaseModel):
    _id_to_token: Dict[int, str] = PrivateAttr(default_factory=dict)
    _token_to_id: Dict[str, int] = PrivateAttr(default_factory=dict)

    def __init__(self, filepath: Path, **data: str) -> None:
        super().__init__(**data)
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

    @property
    def id_to_token(self) -> Dict[int, str]:
        return self._id_to_token

    def get_token_id(self, token: str) -> Optional[int]:
        return self._token_to_id.get(token)
