from enum import Enum, auto
from typing import List, Dict, Optional
from src.models import DefinitionFile

class JSONState(Enum):
    START = auto()                 # Espera '{'
    EXPECT_NAME_KEY = auto()       # Espera '"name"'
    EXPECT_NAME_COLON = auto()     # Espera ':'
    EXPECT_FUNC_NAME = auto()      # Espera '"fn_..."' (um dos nomes válidos)
    EXPECT_COMMA = auto()          # Espera ','
    EXPECT_PARAMS_KEY = auto()     # Espera '"parameters"'
    EXPECT_PARAMS_COLON = auto()   # Espera ':'
    EXPECT_PARAMS_OPEN = auto()    # Espera '{'
    EXPECT_PARAM_KEY = auto()      # Espera '"nome_do_parametro"' ou '}' se fechar
    EXPECT_PARAM_COLON = auto()    # Espera ':'
    EXPECT_PARAM_VALUE = auto()    # Espera valor (String, Número ou Booleano)
    EXPECT_PARAM_COMMA_OR_CLOSE = auto() # Espera ',' para próximo param ou '}' para fechar params
    EXPECT_JSON_CLOSE = auto()     # Espera '}' para fechar o JSON global
    DONE = auto()                  # Fim da geração legítima

class JSONConstrainerFSM:
    def __init__(self, available_funcs: List[DefinitionFile]):
        self.funcs = {f.name: f for f in available_funcs}
        self.current_state = JSONState.START
        self.selected_function: Optional[DefinitionFile] = None
        self.current_param_name: Optional[str] = None
        self.buffer = "" # Acumula o texto do estado atual

    def get_allowed_strings_or_regex(self) -> List[str]:
        """
        Retorna regras textuais ou prefixos permitidos para o estado atual.
        O seu generator usará isso para mascarar os logits.
        """
        if self.current_state == JSONState.START:
            return ["{"]
            
        if self.current_state == JSONState.EXPECT_NAME_KEY:
            return ['"name"']
            
        if self.current_state == JSONState.EXPECT_NAME_COLON:
            return [":"]
            
        if self.current_state == JSONState.EXPECT_FUNC_NAME:
            # Só permite nomes de funções reais do seu arquivo de entrada + "fn_none"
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
                # Permite as chaves dos parâmetros que a função escolhida exige
                return [f'"{p}"' for p in self.selected_function.parameters.keys()] + ["}"]
            return ["}"]
            
        if self.current_state == JSONState.EXPECT_PARAM_COLON:
            return [":"]
            
        if self.current_state == JSONState.EXPECT_PARAM_VALUE:
            # AQUI ESTÁ A MÁGICA: Validação dinâmica de tipo!
            if self.selected_function and self.current_param_name:
                param_info = self.selected_function.parameters[self.current_param_name]
                p_type = param_info.type.lower()
                if p_type in ["int", "integer", "number", "float"]:
                    return ["NUMBER_PATTERN"] # Sinaliza ao generator para aceitar regex numérico
                elif p_type in ["bool", "boolean"]:
                    return ["true", "false"]
            return ["STRING_PATTERN"] # Default para string '"..."'

        if self.current_state == JSONState.EXPECT_PARAM_COMMA_OR_CLOSE:
            return [",", "}"]
            
        if self.current_state == JSONState.EXPECT_JSON_CLOSE:
            return ["}"]
            
        return []

    def advance_state(self, choice_text: str):
        """
        Atualiza o estado interno da FSM com base na string que o modelo escolheu.
        """
        self.buffer += choice_text
        clean_buf = self.buffer.strip()

        # Lógica de transição simplificada baseada no casamento do buffer do estado
        if self.current_state == JSONState.START and "{" in clean_buf:
            self.current_state = JSONState.EXPECT_NAME_KEY
            self.buffer = ""
        elif self.current_state == JSONState.EXPECT_NAME_KEY and '"name"' in clean_buf:
            self.current_state = JSONState.EXPECT_NAME_COLON
            self.buffer = ""
        elif self.current_state == JSONState.EXPECT_NAME_COLON and ":" in clean_buf:
            self.current_state = JSONState.EXPECT_FUNC_NAME
            self.buffer = ""
        elif self.current_state == JSONState.EXPECT_FUNC_NAME and clean_buf.endswith('"') and clean_buf.count('"') >= 2:
            # Extrai o nome da função selecionada
            fn_name = clean_buf.replace('"', '')
            self.selected_function = self.funcs.get(fn_name)
            self.current_state = JSONState.EXPECT_COMMA
            self.buffer = ""
        # ... (Você expande essa árvore de ifs para transicionar por todos os estados)