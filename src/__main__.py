"""Main entry point supporting CLI arguments as required by Section IV.3.2."""
from src.parser import parse_data
from src.run_the_llm import RunLLM


def main() -> None:
    """Run the function calling inference pipeline."""
    tools, prompts, output_path = parse_data()
    runner = RunLLM()
    runner.execute_pipeline(tools, prompts, output_path)


if __name__ == "__main__":
    main()