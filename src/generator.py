from pathlib import Path
from typing import Any, List
import numpy as np
from pydantic import BaseModel, ConfigDict
from src.support import JSONConstrainerFSM, JSONState
from llm_sdk import Small_LLM_Model
from src.vocabulary import VocabLoader
from src.models import DefinitionFile

class LLMEngine(BaseModel):   
    model_config = ConfigDict(extra="ignore")
    def __init__(self) -> None:
        print("Initializing a LLM engine...")
        self.model: Any = Small_LLM_Model()
        vocab_path_str: str = str(self.model.get_path_to_vocab_file())
        self.vocab = VocabLoader(Path(vocab_path_str))
        self.t_quotatio = self._token_id_require('"')
        self.t_two_points = self._token_id_require(':')
        self.t_open_brace = self._token_id_require('{')
        allowed_chars = set("abcdefghijklmnopqrstuvwxyzABCDEF"
                            "GHIJKLMNOPQRSTUVWXYZ0123456789_ "
                            "\"{}:,.-_()[]+*?!'\\/|@#$%&=") #para JSON normal
        json_allowed_tokens = set()
        for t_id, t_str in self.vocab.id_to_token.items():
            clean_str = t_str.replace("Ġ", "").replace("Ċ", "")
            if clean_str and all(char in allowed_chars for char in clean_str):
                json_allowed_tokens.add(t_id)
        json_allowed_tokens.add(151645) # id relacionado a fim de texto
        restrict_keys_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFG"
                                "HIJKLMNOPQRSTUVWXYZ0123456789_ \":,") # apenas para chaver
        restrict_keys_tokens = set()
        for t_id, t_str in self.vocab.id_to_token.items():
            clean_str = t_str.replace("Ġ", "").replace("Ċ", "")
            if clean_str and all(char in restrict_keys_chars for char in clean_str):
                restrict_keys_tokens.add(t_id)
        example_logits = self.model.get_logits_from_input_ids([151645])
        if hasattr(example_logits, "tolist"):
            example_logits = example_logits.tolist()
        vocab_size = len(example_logits)        
        print("LLM engine and vocab ready")
    
    def _token_id_require(self, token: str) -> int:
        id_token = self.vocab.get_token_id(token)
        if id_token is None:
            raise ValueError(f"Token request not found: {token!r}")
        return id_token
    
    def _reverse_encode(self, list_token_ids: list[int]) -> str: # pega os ids e tranforma em str legiveis
        raw_list = "".join(self.vocab.id_to_token.get(t_id, "")
                           for t_id in list_token_ids)
        clear_list = raw_list.replace("Ġ", " ").replace("Ċ", "\n") # limpa as linhas
        return clear_list

    def get_func_instructions(self, funcs: List[DefinitionFile], prompt: str) -> str:
        instructions = (
            "You are a strictly compliant JSON assistant.\n"
            "You must answer the user's request by calling exactly one of the available functions below.\n"
            "Your output must be strictly valid JSON containing a 'name' key and a 'parameters' key.\n\n"
            "Available functions:\n"
        )
        for fn in funcs:
            params = [f"{p_name}: {p_def.type}" for p_name, p_def in fn.parameters.items()]
            instructions += f"- {fn.name}({', '.join(params)}): {fn.description}\n"
            
        instructions += f"\nUser Request: {prompt}\nAssistant Response:\n{{"
        return instructions

    def generate_function_call(self, funcs: List[DefinitionFile], prompt: str) -> str:
        fsm = JSONConstrainerFSM(funcs)
        
        instructions = self.get_func_instructions(funcs, prompt)
        input_ids = self.model.encode(instructions).tolist()[0]
        
        generated_text = ""
        
        while fsm.current_state != JSONState.DONE and len(generated_text) < 500:
            logits = self.model.get_logits_from_input_ids(input_ids)
            
            dynamic_mask = np.zeros_like(logits)
            
            allowed_patterns = fsm.get_allowed_strings_or_regex()
            
            for t_id, t_str in self.vocab.id_to_token.items():
                clean_token = t_str.replace("Ġ", " ").replace("Ċ", "\n")
                
                is_valid = False
                for pattern in allowed_patterns:
                    if pattern == "NUMBER_PATTERN":
                        if any(c in clean_token for c in "0123456789.- "):
                            is_valid = True
                    elif pattern == "STRING_PATTERN":
                        is_valid = True # deixa fluir strings genéricas
                    else:
                        expected_remains = pattern[len(fsm.buffer):]
                        if pattern.startswith(fsm.buffer + clean_token) or clean_token.startswith(expected_remains):
                            is_valid = True
                            
                if not is_valid:
                    dynamic_mask[t_id] = -float('inf')
                    
            masked_logits = logits + dynamic_mask
            
            next_token_id = int(np.argmax(masked_logits))
            
            if next_token_id == 151645: 
                break
                
            input_ids.append(next_token_id)
            
            raw_word = self.vocab.id_to_token.get(next_token_id, "")
            clean_word = raw_word.replace("Ġ", " ").replace("Ċ", "\n")
            
            fsm.advance_state(clean_word)
            generated_text += clean_word
            
            print(clean_word, end="", flush=True)

        return generated_text