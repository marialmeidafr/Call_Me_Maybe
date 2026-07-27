"""Pipeline runner executing function calls using Pydantic."""
import json
from pathlib import Path
from typing import List, Dict, Any
from pydantic import BaseModel, PrivateAttr
from src.generator import LLMEngine
from src.models import TestPrompt, DefinitionFile


class RunLLM(BaseModel):
    """Pipeline manager for batch LLM execution."""

    _engine: LLMEngine = PrivateAttr()

    def __init__(self, **data: Any) -> None:
        """Initialize pipeline runner with LLM Engine."""
        super().__init__(**data)
        self._engine = LLMEngine()

    def execute_pipeline(
        self,
        tools: List[DefinitionFile],
        prompts: List[TestPrompt],
        output_path: Path
    ) -> None:
        """Execute constrained generation over test prompts and save results."""
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
        except Exception as error:
            print(f"[FATAL ERROR] Could not create output dir: {error}")
            return

        results: List[Dict[str, Any]] = []

        for index, test_prompt in enumerate(prompts):
            prompt = test_prompt.prompt
            print(f"[{index + 1}/{len(prompts)}] Processing prompt: {prompt}")

            try:
                gen_json = self._engine.generate_function_call(tools, prompt)
                full_str = gen_json if gen_json.strip().startswith("{") else "{" + gen_json
                parsed = json.loads(full_str)

                results.append({
                    "prompt": prompt,
                    "name": parsed.get("name", "fn_none"),
                    "parameters": parsed.get("parameters", {})
                })
            except json.JSONDecodeError as error:
                print(f" -> [SKIP] Invalid JSON generated: {error}")
            except Exception as error:
                print(f" -> [ERROR] Unexpected failure: {error}")

        try:
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=4, ensure_ascii=False)
                print(f"\nResults successfully saved to: {output_path}")
        except Exception as error:
            print(f"[FATAL ERROR] Failed writing output file: {error}")
        