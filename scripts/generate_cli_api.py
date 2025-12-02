# -*- coding: utf-8 -*-
#
# This file is part of REANA.
# Copyright (C) 2020 CERN.
#
# REANA is free software; you can redistribute it and/or modify it
# under the terms of the MIT License; see LICENSE file for more details.
"""REANA client CLI API docs generation."""

from inspect import cleandoc

import click

from reana_client.cli import cli

CLI_API_URL = "https://reana-client.readthedocs.io/en/latest/#cli-api"


def _print_code_block(content, lang=""):
    print("```{}".format(lang))
    print(content)
    print("```")


def generate_cli_docs():
    """Generate Markdown friendly CLI API documentation."""
    # Print header
    print("# REANA Client CLI API Reference")
    print("\nThis document is auto-generated from the REANA client CLI commands.")
    print(f"\nFor more details, see [the full documentation]({CLI_API_URL}).\n")

    # Get the root command group
    ctx = click.Context(cli, info_name="reana-client")
    
    # Print each command and its subcommands recursively
    def print_command(cmd, parent=None):
        # Build command path
        cmd_path = f"{parent} {cmd.name}" if parent else cmd.name
        
        # Print command header
        print(f"## `{cmd_path}`\n")
        
        # Print command help if available
        if cmd.help:
            _print_code_block(cleandoc(cmd.help), lang="text")
            print()
        
        # Print command usage
        print("**Usage:**\n")
        formatter = cmd.make_formatter(ctx)
        pieces = cmd.collect_usage_pieces(ctx)
        _print_code_block(f"{cmd_path} {' '.join(pieces)}", lang="bash")
        print()
        
        # Print options if any
        if cmd.params:
            print("**Options:**\n")
            for param in cmd.params:
                if isinstance(param, click.Option):
                    opt_names = ", ".join(param.opts)
                    help_text = cleandoc(param.help) if param.help else ""
                    print(f"- `{opt_names}`: {help_text}")
                    if param.default is not None and not param.is_flag:
                        print(f"  (default: `{param.default}`)")
            print()
        
        # If it's a group, print subcommands
        if isinstance(cmd, click.Group):
            print("**Commands:**\n")
            for subcmd_name in cmd.list_commands(ctx):
                subcmd = cmd.get_command(ctx, subcmd_name)
                if subcmd.help:
                    help_text = cleandoc(subcmd.help).split('\n')[0]
                else:
                    help_text = ""
                print(f"- `{subcmd_name}`: {help_text}")
            print("\n---\n")
            
            # Recursively print subcommands
            for subcmd_name in cmd.list_commands(ctx):
                subcmd = cmd.get_command(ctx, subcmd_name)
                print_command(subcmd, cmd_path)
    
    # Start with the root command
    print_command(cli)


if __name__ == "__main__":
    generate_cli_docs()
