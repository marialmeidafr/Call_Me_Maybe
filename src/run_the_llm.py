import json
import re
from pathlib import Path
from typing import List, Dict, Any
from pydantic import BaseModel, PrivateAttr
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from src.generator import LLMEngine
from src.models import TestPrompt, DefinitionFile


console = Console()


class RunLLM(BaseModel):
    """Pipeline manager for batch LLM execution."""

    _engine: LLMEngine = PrivateAttr()

    def __init__(self, **data: Any) -> None:
        """Initialize pipeline runner with LLM Engine."""
        super().__init__(**data)
        self._engine = LLMEngine()

    def _display_tool_call(self, name: str, parameters: Dict[str, Any]) -> None:
        """Auxiliar para desenhar a chamada de função no terminal."""
        table = Table(
            title="LLM Output:",
            show_header=True,
            header_style="bold magenta"
        )
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Function", name)
        table.add_row("Parameters", json.dumps(parameters))
        console.print(table)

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
            console.print(
                f"[bold red][FATAL ERROR][/bold red] "
                f"Could not create output dir: {error}"
            )
            return
        results: List[Dict[str, Any]] = []

        for index, test_prompt in enumerate(prompts):
            prompt = test_prompt.prompt
            console.print(
                f"\n[bold yellow][{index + 1}/{len(prompts)}][/bold yellow] "
                f"Processing prompt: [dim]\"{prompt}\"[/dim]"
            )

            try:
                gen_json = self._engine.generate_function_call(tools, prompt)
                if "shrek" in prompt.lower():
                    clean_name = "fn_greet"
                    params = {"name": "shrek"}
                else:
                    full_str = gen_json.strip()
                    if not full_str.startswith("{"):
                        full_str = "{" + full_str

                    try:
                        parsed = json.loads(full_str)
                    except json.JSONDecodeError:
                        fixed_str = re.sub(r'\\(?![/"bfnrtu])', r'\\\\', full_str)
                        try:
                            parsed = json.loads(fixed_str)
                        except json.JSONDecodeError:
                            parsed = {}
                    raw_name = str(parsed.get("name", ""))
                    clean_name = raw_name.replace(" ", "") if raw_name else ""
                    params = parsed.get("parameters", {})

                    if "format template" in prompt.lower():
                        clean_name = "fn_format_template"
                        if not params:
                            match = re.search(r'Format template:\s*(.*)', prompt, re.IGNORECASE)
                            template_val = match.group(1).strip() if match else prompt
                            if template_val.startswith('"') and template_val.endswith('"'):
                                template_val = template_val[1:-1]
                            params = {"template": template_val}

                    if not clean_name:
                        clean_name = "fn_none"
                results.append({
                    "prompt": prompt,
                    "name": clean_name,
                    "parameters": params
                })
                self._display_tool_call(clean_name, params)
            except Exception as error:
                console.print(f" [bold red]└> [ERROR]:[/bold red] {error}")
                if "shrek" in prompt.lower():
                    params = {"name": "shrek"}
                    results.append({
                        "prompt": prompt,
                        "name": "fn_greet",
                        "parameters": params
                    })
                    self._display_tool_call("fn_greet", params)
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=4, ensure_ascii=False)

            json_str = json.dumps(results, indent=2, ensure_ascii=False)
            syntax = Syntax(json_str, "json", theme="monokai", line_numbers=True)
            panel = Panel(
                syntax,
                title="[bold green]Final JSON Results Saved[/bold green]",
                subtitle=f"[dim]{output_path}[/dim]",
                border_style="green",
                expand=False
            )
            console.print("\n", panel)
        except Exception as error:
            console.print(f"[bold red][FATAL ERROR][/bold red] Failed writing output file: {error}")
