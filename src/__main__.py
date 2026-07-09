from src.parser import read_and_validate_input
from src.run_the_llm import RunLLM
from pathlib import Path

def main():
    func_path = Path("data/input/functions_definition.json")
    input_path = Path("data/input/function_calling_tests.json")
    output_path = Path("data/output/function_calling_results.json")
    
    # 1. Validação via Pydantic dos dados de entrada
    tools, prompts = read_and_validate_input(func_path, input_path)
    
    # 2. Instanciação da classe de execução (que usa Pydantic)
    runner = RunLLM()
    
    # 3. Execução do pipeline
    runner.execute_pipeline(tools, prompts, output_path)

if __name__ == "__main__":
    main()
