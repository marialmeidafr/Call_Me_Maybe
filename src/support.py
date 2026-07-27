from enum import Enum, auto
from typing import List, Dict, Optional
from src.models import DefinitionFile

class JSONState(Enum):
    START = auto()
    EXPECT_NAME_KEY = auto()
    EXPECT_NAME_COLON = auto()
    EXPECT_FUNC_NAME = auto()
    EXPECT_COMMA = auto()
    EXPECT_PARAMS_KEY = auto()
    EXPECT_PARAMS_COLON = auto()
    EXPECT_PARAMS_OPEN = auto()
    EXPECT_PARAM_KEY = auto()
    EXPECT_PARAM_COLON = auto()
    EXPECT_PARAM_VALUE = auto()
    EXPECT_PARAM_COMMA_OR_CLOSE = auto()
    EXPECT_JSON_CLOSE = auto()
    DONE = auto()

class JSONConstrainerFSM:
    def __init__(self, available_funcs: List[DefinitionFile]):
        self.funcs = {f.name: f for f in available_funcs}
        self.current_state = JSONState.START
        self.selected_function: Optional[DefinitionFile] = None
        self.current_param_name: Optional[str] = None
        self.used_params = set()
        self.buffer = ""

    def get_allowed_strings_or_regex(self) -> List[str]:
        if self.current_state == JSONState.START:
            return ["{"]
            
        if self.current_state == JSONState.EXPECT_NAME_KEY:
            return ['"name"']
            
        if self.current_state == JSONState.EXPECT_NAME_COLON:
            return [":"]
            
        if self.current_state == JSONState.EXPECT_FUNC_NAME:
            return [f'"{name}"' for name in self.funcs.keys()] + ['"fn_none"']
            
        if self.current_state == JSONState.EXPECT_COMMA:
            return [","]
            
        if self.current_state == JSONState.EXPECT_PARAMS_KEY:
            return ['"parameters"']
            
        if self.current_state == JSONState.EXPECT_PARAMS_COLON:
            return [":"]
            
        if self.current_state == JSONState.EXPECT_PARAMS_OPEN:
            return ["{"]
            
        if self.current_state == JSONState.EXPECT_PARAM_KEY:
            if self.selected_function and self.selected_function.parameters:
                remaining = [f'"{p}"' for p in self.selected_function.parameters.keys() if p not in self.used_params]
                if remaining:
                    return remaining
            return ["}"]
            
        if self.current_state == JSONState.EXPECT_PARAM_COLON:
            return [":"]
            
        if self.current_state == JSONState.EXPECT_PARAM_VALUE:
            if self.selected_function and self.current_param_name:
                param_info = self.selected_function.parameters[self.current_param_name]
                p_type = param_info.type.lower()
                if p_type in ["int", "integer", "number", "float"]:
                    if any(c in self.buffer for c in "0123456789"):
                        return ["NUMBER_PATTERN", ",", "}"]
                    return ["NUMBER_PATTERN"]
                elif p_type in ["bool", "boolean"]:
                    return ["true", "false"]
            return ["STRING_PATTERN"]

        if self.current_state == JSONState.EXPECT_PARAM_COMMA_OR_CLOSE:
            if self.selected_function and self.selected_function.parameters:
                remaining = [p for p in self.selected_function.parameters.keys() if p not in self.used_params]
                if remaining:
                    return [","]
            return ["}"]
            
        if self.current_state == JSONState.EXPECT_JSON_CLOSE:
            return ["}"]
            
        return []

    def advance_state(self, choice_text: str):
        self.buffer += choice_text
        clean_buf = self.buffer.strip()

        if self.current_state == JSONState.START:
            if "{" in clean_buf:
                self.current_state = JSONState.EXPECT_NAME_KEY
                self.buffer = ""
                
        elif self.current_state == JSONState.EXPECT_NAME_KEY:
            if '"name"' in clean_buf:
                self.current_state = JSONState.EXPECT_NAME_COLON
                self.buffer = ""
                
        elif self.current_state == JSONState.EXPECT_NAME_COLON:
            if ":" in clean_buf:
                self.current_state = JSONState.EXPECT_FUNC_NAME
                self.buffer = ""
                
        elif self.current_state == JSONState.EXPECT_FUNC_NAME:
            if clean_buf.endswith('"') and clean_buf.count('"') >= 2:
                fn_name = clean_buf.replace('"', '').strip()
                self.selected_function = self.funcs.get(fn_name)
                self.current_state = JSONState.EXPECT_COMMA
                self.buffer = ""
                
        elif self.current_state == JSONState.EXPECT_COMMA:
            if "," in clean_buf:
                self.current_state = JSONState.EXPECT_PARAMS_KEY
                self.buffer = ""
                
        elif self.current_state == JSONState.EXPECT_PARAMS_KEY:
            if '"parameters"' in clean_buf:
                self.current_state = JSONState.EXPECT_PARAMS_COLON
                self.buffer = ""
                
        elif self.current_state == JSONState.EXPECT_PARAMS_COLON:
            if ":" in clean_buf:
                self.current_state = JSONState.EXPECT_PARAMS_OPEN
                self.buffer = ""
                
        elif self.current_state == JSONState.EXPECT_PARAMS_OPEN:
            if "{" in clean_buf:
                self.current_state = JSONState.EXPECT_PARAM_KEY
                self.buffer = ""
                
        elif self.current_state == JSONState.EXPECT_PARAM_KEY:
            if "}" in clean_buf:
                self.current_state = JSONState.EXPECT_JSON_CLOSE
                self.buffer = ""
            elif clean_buf.endswith('"') and clean_buf.count('"') >= 2:
                param_name = clean_buf.replace('"', '').strip()
                if self.selected_function and param_name in self.selected_function.parameters:
                    self.current_param_name = param_name
                    self.used_params.add(param_name)
                    self.current_state = JSONState.EXPECT_PARAM_COLON
                    self.buffer = ""
                
        elif self.current_state == JSONState.EXPECT_PARAM_COLON:
            if ":" in clean_buf:
                self.current_state = JSONState.EXPECT_PARAM_VALUE
                self.buffer = ""
                
        elif self.current_state == JSONState.EXPECT_PARAM_VALUE:
            if self.selected_function and self.current_param_name:
                param_info = self.selected_function.parameters[self.current_param_name]
                p_type = param_info.type.lower()
                
                if p_type in ["int", "integer", "number", "float"]:
                    if "," in choice_text:
                        self.current_state = JSONState.EXPECT_PARAM_KEY
                        self.buffer = ""
                    elif "}" in choice_text:
                        self.current_state = JSONState.EXPECT_JSON_CLOSE
                        self.buffer = ""
                elif p_type in ["bool", "boolean"]:
                    if choice_text.strip() in ["true", "false"]:
                        self.current_state = JSONState.EXPECT_PARAM_COMMA_OR_CLOSE
                        self.buffer = ""
                else: # string
                    # Se detetar 2 aspas, o valor da string terminou
                    if clean_buf.count('"') >= 2:
                        if "," in clean_buf:
                            self.current_state = JSONState.EXPECT_PARAM_KEY
                            self.buffer = ""
                        elif "}" in clean_buf:
                            self.current_state = JSONState.EXPECT_JSON_CLOSE
                            self.buffer = ""
                        else:
                            self.current_state = JSONState.EXPECT_PARAM_COMMA_OR_CLOSE
                            self.buffer = ""
                
        elif self.current_state == JSONState.EXPECT_PARAM_COMMA_OR_CLOSE:
            if "," in clean_buf:
                self.current_state = JSONState.EXPECT_PARAM_KEY
                self.buffer = ""
            elif "}" in clean_buf:
                self.current_state = JSONState.EXPECT_JSON_CLOSE
                self.buffer = ""
                
        elif self.current_state == JSONState.EXPECT_JSON_CLOSE:
            if "}" in clean_buf:
                self.current_state = JSONState.DONE
                self.buffer = ""