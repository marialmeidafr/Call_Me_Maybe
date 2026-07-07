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
        self.quotation = self._token_id_require('"')
        self.two_points = self._token_id_require(':')
        self.open_brace = self._token_id_require('{')
        allowed_chars = set("abcdefghijklmnopqrstuvwxyzABCDEF"
                            "GHIJKLMNOPQRSTUVWXYZ0123456789_ "
                            "\"{}:,.-_()[]+*?!'\\/|@#$%&=") #para JSON normal
        json_allowed_tokens = set()
        for t_id, t_str in self.vocab.id_to_token.items():
            clean_str = t_str.replace("Ġ", "").replace("Ċ", "")
            if not clean_str and all(char in allowed_chars for char in clean_str):
                json_allowed_tokens.add(t_id)
        json_allowed_tokens.add(151645) # id relacionado a fim de texto
        restrict_keys_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFG"
                                "HIJKLMNOPQRSTUVWXYZ0123456789_ \":,") # apenas para chaver
        restrict_keys_tokens = set()
        for t_id, t_str in self.vocab.id_to_token.items():
            clean_str = t_str.replace("Ġ", "").replace("Ċ", "")
            if not clean_str and all(char in restrict_keys_chars for char in clean_str):
                restrict_keys_tokens.add(t_id)
        example_logits = self.model.get_logits_from_input_ids([151645])
        if hasattr(example_logits, "tolist"):
            example_logits = example_logits.tolist()
        vocab_size = len(example_logits)
        self.mask_json = np.full(vocab_size, -np.inf) # todas as palavras estao proibidas
        for t_id in allowed_chars: # checka as validas
            self.mask_json[t_id] = 0.0 # asinala as validas
        self.mask_strict_keys = np.full(vocab_size, -np.inf)
        for t_id in restrict_keys_tokens:
            self.mask_strict_keys[t_id] = 0.0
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
    
    def generate(self, prompt: str, max_tokens: int = 100) -> str: # obrigando a ia a escrever o que eu quero
        print("Initialization...")
        input_user = self.model.encode(prompt) # pega meu prompt e traduz pra uma lista de numeros que o modelo entende
        input_ids = input_user[0].tolist()
        prefix = '{"name":"'
        prefix_user = self.model.encode(prefix) # traduz as strings para numeros
        prefix_ids = prefix_user[0].tolist()
        input_ids.extend(prefix_ids) # junta as duas listas
        generated_ids: list[int] = list(prefix_ids) # guarda numa lista o que esta sendo gerado
        open_brackets = 1
        generated_text = prefix
        inside_string = True
        first_structural_char = '{'
        prev_char = ''
        print(prefix, end="", flush=True)
        for _ in range(max_tokens):
            delete_whitespace = generated_text.strip()
            if(delete_whitespace.endswith('"parameters')):
                next_token_id = self.t_quotation
            if(delete_whitespace.endswith('"parameters"')):
                next_token_id = self.t_two_points
            elif delete_whitespace.endswith('"parameters":'):
                next_token_id = self.t_open_brace
            elif not inside_string and delete_whitespace.endswith('{'):
                next_token_id = self.t_quotation
            elif not inside_string and delete_whitespace.endswith(','):
                next_token_id = self.t_quotation
            else:
                raw_inputs = (self.model.get_logits_from_input_ids(input_ids))
            if hasattr(raw_inputs, "detach"):
                    logits = raw_inputs.detach().cpu().numpy()
            elif hasattr(raw_inputs, "numpy"):
                logits = raw_inputs.numpy()
            else:
                logits = np.array(raw_inputs.tolist() if hasattr(raw_inputs, "tolist") else raw_inputs)
            if (not first_structural_char or first_structural_char in '{,'):
                masked_logits = logits + self.mask_strict_keys
            else:
                masked_logits = logits + self.mask_json
            next_token_id = int(np.argmax(masked_logits))
            if next_token_id == 151645:
                break
            generated_ids.append(next_token_id)
            input_ids.append(next_token_id)
            raw_word = self.vocab.id_to_token.get(next_token_id, "")
            clean_word = raw_word.replace("Ġ", " ").replace("Ċ", "\n")
            print(clean_word, end="", flush=True)
            generated_text += clean_word
            for char in clean_word:
                if char == '"':
                    finished = (prev_char == '\\')
                    if not finished:
                        inside_string = not inside_string
                if not inside_string:
                    if char == '{':
                        open_brackets += 1
                        first_structural_char = char
                    elif char == '}':
                        open_brackets -= 1
                        first_structural_char = char
                    elif char in ':,':
                        first_structural_char = char
                if prev_char == '\\' and char == '\\':
                    prev_char = ''
                else:
                    prev_char = char
            if open_brackets == 0:
                break
        print("Finish...")
        return str(self._reverse_encode(generated_ids))
