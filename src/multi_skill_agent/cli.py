"""CLI: no API server dependency."""

import argparse
import sys

from pydantic import ValidationError

from .config import Settings
from .errors import AgentError, ConfigurationError, InputError
from .service import AgentService


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Persian/English multi-skill agent")
    p.add_argument("prompt", nargs="?", help="A single standalone request")
    p.add_argument("--interactive", "-i", action="store_true", help="Independent prompt loop")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.add_argument("--route-only", action="store_true", help="Classify without executing")
    p.add_argument("--router", choices=["decision", "llm"], help="Override configured router")
    return p


def main(argv: list[str] | None = None) -> int:
    p = parser()
    args = p.parse_args(argv)
    if args.interactive == (args.prompt is not None):
        p.error("Supply either one prompt or --interactive")
    if args.prompt is not None and not args.prompt.strip():
        print("invalid_input: prompt must not be empty", file=sys.stderr)
        return 2
    try:
        settings = Settings(**({"router_mode": args.router} if args.router else {}))
        with AgentService(settings) as service:

            def run(prompt):
                result = service.route(prompt) if args.route_only else service.run(prompt)
                print(
                    result.model_dump_json(indent=2)
                    if args.json or args.route_only
                    else result.response
                )

            if args.interactive:
                while True:
                    try:
                        prompt = input("> ")
                    except EOFError:
                        break
                    if prompt.strip() in ("/exit", "/quit"):
                        break
                    if not prompt.strip():
                        continue
                    try:
                        run(prompt)
                    except AgentError as exc:
                        print(f"{exc.code}: {exc}", file=sys.stderr)
            else:
                run(args.prompt)
        return 0
    except ValidationError:
        print("configuration_error: invalid settings; check .env.example", file=sys.stderr)
        return 2
    except (InputError, ConfigurationError) as exc:
        print(f"{exc.code}: {exc}", file=sys.stderr)
        return 2
    except AgentError as exc:
        print(f"{exc.code}: {exc}", file=sys.stderr)
        return 3
    except KeyboardInterrupt:
        return 130
