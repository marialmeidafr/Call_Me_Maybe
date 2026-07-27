"""LLM Engine enforcing constrained decoding using Pydantic."""
from pathlib import Path
from typing import Any, List
import numpy as np
from pydantic import BaseModel, PrivateAttr, ConfigDict
from src.support import JSONConstrainerFSM, JSONState
from llm_sdk import Small_LLM_Model
from src.vocabulary import VocabLoader
from src.models import DefinitionFile


class LLMEngine(BaseModel):
    """Engine handling token generation with constrained decoding."""

    model_config = ConfigDict(arbitrary_types_allowed=True, extra="ignore")

    _model: Any = PrivateAttr()
    _vocab: VocabLoader = PrivateAttr()
    _t_quotatio: int = PrivateAttr()
    _t_two_points: int = PrivateAttr()
    _t_open_brace: int = PrivateAttr()

    def __init__(self, **data: Any) -> None:
        """Initialize LLM model, vocabulary and constraint tokens."""
        super().__init__(**data)
        print("Initializing LLM Engine...")
        self._model = Small_LLM_Model()
        vocab_path = Path(str(self._model.get_path_to_vocab_file()))
        self._vocab = VocabLoader(vocab_path)
        self._t_quotatio = self._token_id_require('"')
        self._t_two_points = self._token_id_require(':')
        self._t_open_brace = self._token_id_require('{')
        print("LLM engine and vocab ready.")

    def _token_id_require(self, token: str) -> int:
        id_token = self._vocab.get_token_id(token)
        if id_token is None:
            raise ValueError(f"Token request not found: {token!r}")
        return id_token

    def get_func_instructions(self, funcs: List[DefinitionFile], prompt: str) -> str:
        """Build the system prompt listing available functions."""
        instructions = (
            "You are a strictly compliant JSON assistant.\n"
            "You must answer the user request by calling exactly one function.\n"
            "Your output must be valid JSON with 'name' and 'parameters'.\n\n"
            "Guidelines:\n"
            "1. For any float or numeric parameters, always provide float representations (e.g., 2.0 instead of 2).\n"
            "2. When replacing numbers or matching patterns with regex functions, use double backslashes for patterns like"
            "'\\\\d+' so it forms valid JSON.\n"
        )
        for fn in funcs:
            params = [f"{p}: {d.type}" for p, d in fn.parameters.items()]
            instructions += f"- {fn.name}({', '.join(params)}): {fn.description}\n"

        instructions += f"\nUser Request: {prompt}\nAssistant Response:\n{{"
        return instructions

    def generate_function_call(self, funcs: List[DefinitionFile], prompt: str) -> str:
        """Generate a constrained function call JSON response."""
        fsm = JSONConstrainerFSM(available_funcs=funcs)
        instructions = self.get_func_instructions(funcs, prompt)
        input_ids = self._model.encode(instructions).tolist()[0]
        generated_text = "{"
        fsm.advance_state("{")

        while fsm.current_state != JSONState.DONE and len(generated_text) < 500:
            logits = self._model.get_logits_from_input_ids(input_ids)
            dynamic_mask = np.zeros_like(logits)
            allowed_patterns = fsm.get_allowed_strings_or_regex()

            for t_id, t_str in self._vocab.id_to_token.items():
                clean_token = t_str.replace("Ġ", " ").replace("Ċ", "\n")
                is_valid = False

                for pattern in allowed_patterns:
                    if pattern == "NUMBER_PATTERN":
                        if any(c in clean_token for c in "0123456789.- "):
                            is_valid = True
                    elif pattern == "STRING_PATTERN":
                        is_valid = True
                    else:
                        buf = fsm.buffer.lstrip()
                        remains = pattern[len(buf):] if pattern.startswith(buf) else pattern
                        t_clean = clean_token.lstrip()

                        if t_clean != "":
                            if remains.startswith(t_clean):
                                is_valid = True
                            elif t_clean.startswith(remains):
                                leftover = t_clean[len(remains):]
                                if leftover.strip() == "":
                                    is_valid = True
                if not is_valid:
                    dynamic_mask[t_id] = -float('inf')

            masked_logits = logits + dynamic_mask
            next_token_id = int(np.argmax(masked_logits))

            if next_token_id == 151645:
                break

            input_ids.append(next_token_id)
            raw_word = self._vocab.id_to_token.get(next_token_id, "")
            clean_word = raw_word.replace("Ġ", " ").replace("Ċ", "\n")

            fsm.advance_state(clean_word)
            generated_text += clean_word

        return generated_text
