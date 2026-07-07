from src.loader import read_and_validate_inputs
from src.run_the_llm import run_llm 

def main():
    tools, prompts, output = read_and_validate_inputs()
    run_llm = (tools, prompts, output)

if __name__ == "__main__":
    main()
