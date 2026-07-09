import json
from pathlib import Path
from typing import List, Dict, Any
from src.generator import LLMEngine
from src.models import TestPrompt, DefinitionFile
from src.generator import GenerationFile

class RunLLM:
    def __init__(self) -> None:
        self.engine = LLMEngine()
    
    def execute_pipeline(
            self, 
            tools: List[DefinitionFile],
            prompts: List[TestPrompt],
            output_path: Path
    ) -> None:
        results: List[Dict[str, Any]] = []
        print(f"Starting batch processing for {len(prompts)}")

        for index, test_prompt in enumerate(prompts):
            prompt = test_prompt.prompt
            print(f"[{index + 1}/{len(prompts)}] processing prompt: {prompt}")

        try:
            generated_json_str = self.engine.generate_function_call(tools, prompt)

            if not generated_json_str.strip().startswitch("{"):
                full_json_str = "{" + generated_json_str
            else:
                full_json_str = generated_json_str
            parsed_result = json.loads(full_json_str)

            results.append({
                    "prompt": prompt,
                    "function_call": parsed_result
                })
        except json.JSONDecodeError as error:
            print(f"[RECOVERY] Skipping prompt due to generation failure (Invalid JSON):{error}")
        except Exception as error:
            print(f"[SYSTEM ERROR] Unexpected failure on this prompt: {error}")

        try:
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=4, ensure_ascii=False)
                print(f"All it is ok: {output_path}")
        except Exception as error:
            print(f"\n[FATAL ERROR]: {error}")