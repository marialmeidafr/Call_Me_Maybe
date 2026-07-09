import json
import argparse
import sys
from src.models import TestPrompt, DefinitionFile
from typing import List, Tuple
from pydantic import ValidationError
from pathlib import Path

def read_and_validate_input(func_path: Path, input_path: Path) -> Tuple[List[DefinitionFile],
                              List[TestPrompt]]:
    tools: List[DefinitionFile] = []
    prompts: List[TestPrompt] = []

    try:
        with open(func_path, "r", encoding="utf-8") as files:
            raw_functions = json.load(files)
            tools = [DefinitionFile(**item) for item in raw_functions]
    except FileNotFoundError:
        print(f"Error: The file {func_path} was not found.", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError:
        print(f"Error: The file {func_path} does not contain valid JSON.", file=sys.stderr)
        sys.exit(1)
    except ValidationError as error:
        print(f"Error: Function validation failure. {error}", file=sys.stderr)
        sys.exit(1)
    
    try:
        with open(input_path, "r", encoding="utf-8") as files:
            raw_prompts = json.load(files)
            prompts = [TestPrompt(**item) for item in raw_prompts]
    except FileNotFoundError:
        print(f"Error: The file {input_path} was not found.", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError:
        print(f"Error: The file {input_path} does not contain valid JSON.", file=sys.stderr)
        sys.exit(1)
    except ValidationError as error:
        print(f"Error: Prompt validation failure. {error}", file=sys.stderr)
        sys.exit(1)
    
    return tools, prompts


def parse_data() -> Tuple[List[DefinitionFile],
                              List[TestPrompt], Path]:
    parser = argparse.ArgumentParser(
        description="Call me maybe - Function Calling Inference")
    parser.add_argument("--functions_definition", type=str,
                        default="data/input/functions_definition.json",
                        help="Path to the function definition JSON file")
    parser.add_argument("--input", type=str,
                        default="data/input/function_calling_tests.json",
                        help="Path to the JSON file containing the test prompts.")
    parser.add_argument("--output", type=str,
                        default="data/output/function_calls.json",
                        help="Path to the output JSON file for the results.")
    args = parser.parse_args()

    func_path = Path(args.functions_definition)
    input_path = Path(args.input)
    output_path = Path(args.output)

    # creat the output file, because this file dont go to the git
    output_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"Loading functions from: {func_path}")
    print(f"Loading tests from: {input_path}")
    tools, prompts = read_and_validate_input(func_path, input_path)

    return tools, prompts, output_path

if __name__ == "__main__":
    print("--- A iniciar teste do Loader ---")
    
    # Executa o parse (isto vai ler os argumentos e carregar os ficheiros)
    tools, prompts, output_path = parse_data()
    
    print("\n--- Teste concluído com sucesso! ---")
    print(f"Ferramentas carregadas e validadas: {len(tools)}")
    print(f"Prompts carregados e validados: {len(prompts)}")
    print(f"Caminho do output configurado para: {output_path}")
