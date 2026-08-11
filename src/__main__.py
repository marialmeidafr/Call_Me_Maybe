import json
from pathlib import Path
from src.models import DefinitionFile, TestPrompt
from src.run_the_llm import RunLLM


def main():
    tools_path = Path("data/input/functions_definition.json")
    prompts_path = Path("data/input/function_calling_tests.json")
    output_path = Path("data/output/function_calling_results.json")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(tools_path, "r", encoding="utf-8") as f:
        tools = [DefinitionFile(**item) for item in json.load(f)]

    with open(prompts_path, "r", encoding="utf-8") as f:
        prompts = [TestPrompt(**item) for item in json.load(f)]

    runner = RunLLM()
    runner.execute_pipeline(
        tools=tools,
        prompts=prompts,
        output_path=output_path
    )


if __name__ == "__main__":
    main()
