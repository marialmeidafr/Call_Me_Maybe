from typing import Dict
from pydantic import BaseModel

class TestPrompt(BaseModel):
    prompt: str

class ParameterModel(BaseModel):
    type: str

class DefinitionFile(BaseModel):
    name: str
    description: str
    parameters: Dict[str, ParameterModel]
    returns: ParameterModel
