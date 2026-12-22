"""Command line entry point: ``memwell serve`` and ``memwell mcp``."""

from __future__ import annotations

import argparse
import logging
import os
import sys

from memwell import __version__


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="memwell", description="Self-hosted agent memory server")
    parser.add_argument("--version", action="version", version=f"memwell {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    serve = sub.add_parser("serve", help="run the HTTP server")
    serve.add_argument("--host", help="bind address (default: MEMWELL_HOST or 127.0.0.1)")
    serve.add_argument("--port", type=int, help="port (default: MEMWELL_PORT or 8000)")
    serve.add_argument(
        "--data-dir", help="where data is stored (default: MEMWELL_DATA_DIR or ./data)"
    )

    mcp_cmd = sub.add_parser("mcp", help="run the MCP server over stdio")
    mcp_cmd.add_argument(
        "--url",
        help="connect to a running memwell server instead of opening local data (default: MEMWELL_URL)",
    )
    mcp_cmd.add_argument(
        "--collection",
        default="default",
        help="default collection for remember and recall (default: default)",
    )
    mcp_cmd.add_argument(
        "--data-dir",
        help="where data is stored in local mode (default: MEMWELL_DATA_DIR or ./data)",
    )

    args = parser.parse_args(argv)

    if args.command == "serve":
        import uvicorn

        from memwell.config import Settings
        from memwell.server import create_app

        if args.data_dir:
            os.environ["MEMWELL_DATA_DIR"] = args.data_dir
        settings = Settings.from_env()
        uvicorn.run(
            create_app(settings),
            host=args.host or settings.host,
            port=args.port or settings.port,
        )
    elif args.command == "mcp":
        if args.url and args.data_dir:
            parser.error("Cannot combine --url with --data-dir")
        # Never let logs write to stdout when serving MCP over stdio.
        logging.basicConfig(stream=sys.stderr, level=logging.WARNING)
        try:
            from memwell.mcp import create_mcp_server
        except ImportError as exc:
            print(str(exc), file=sys.stderr)
            raise SystemExit(1) from exc

        from memwell.config import Settings

        settings = Settings.from_env()
        if args.data_dir:
            settings.data_dir = args.data_dir
        url = args.url or (None if args.data_dir else (os.environ.get("MEMWELL_URL") or None))
        try:
            server = create_mcp_server(
                url=url,
                api_key=settings.api_key,
                settings=settings,
                default_collection=args.collection,
            )
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            raise SystemExit(2) from exc
        server.run(transport="stdio")


if __name__ == "__main__":
    main()
