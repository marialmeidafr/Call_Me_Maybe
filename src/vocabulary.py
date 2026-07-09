import json
from typing import Dict, List


class VocabularyManager:
    def __init__(self, filepath: str) -> None:
        self._token_to_string: Dict[int, str] = {}

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                raw_vocab: Dict[str, int] = json.load(f)
        except FileNotFoundError:
            raise RuntimeError(f"Vocabulary file not found at {filepath}")
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Error parsing vocabulary JSON: {e}")

        for token_str, token_id in raw_vocab.items():
            try:
                clean_str = token_str.replace('Ġ', ' ').replace('ĉ', '\n')

                self._token_to_string[token_id] = clean_str
            except ValueError:
                continue

    def get_string(self, token_id: int) -> str:
        return self._token_to_string.get(token_id, "")

    def get_all_ids(self) -> List[int]:
        return list(self._token_to_string.keys())