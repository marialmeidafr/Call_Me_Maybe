from typing import Dict
from pydantic import BaseModel, ConfigDict


class TestPrompt(BaseModel):
    prompt: str
    model_config = ConfigDict(extra="ignore")


class ParameterModel(BaseModel):
    type: str
    model_config = ConfigDict(extra="ignore")


class DefinitionFile(BaseModel):
    name: str
    description: str
    parameters: Dict[str, ParameterModel]
    returns: ParameterModel
    model_config = ConfigDict(extra="ignore")
