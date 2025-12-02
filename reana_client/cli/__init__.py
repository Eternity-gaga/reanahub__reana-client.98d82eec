# -*- coding: utf-8 -*-
#
# This file is part of REANA.
# Copyright (C) 2017, 2018, 2019, 2020, 2021, 2022 CERN.
#
# REANA is free software; you can redistribute it and/or modify it
# under the terms of the MIT License; see LICENSE file for more details.
"""REANA command line interface client."""
import logging
import os
import sys

import click
from urllib3 import disable_warnings

from reana_client.cli import workflow, files, ping, secrets, quotas, retention_rules
from reana_client.utils import get_api_url

DEBUG_LOG_FORMAT = (
    "[%(asctime)s] p%(process)s "
    "{%(pathname)s:%(lineno)d} "
    "%(levelname)s - %(message)s"
)

LOG_FORMAT = "[%(levelname)s] %(message)s"


class Config(object):
    """Configuration object to share across commands."""

    def __init__(self):
        """Initialize config variables."""
        self.reana_server_url = get_api_url()


class ReanaCLI(click.Group):
    """REANA command line interface."""
    cmd_groups = [quotas.quota_group, ping.configuration_group, workflow.
        workflow_management_group, workflow.workflow_execution_group,
        workflow.interactive_group, files.files_group, retention_rules.
        retention_rules_group, secrets.secrets_group]

    def __init__(self, name=None, commands=None, **attrs):
        """Initialize REANA client commands."""
        super(ReanaCLI, self).__init__(name, commands, **attrs)
        for cmd_group in self.cmd_groups:
            self.add_command(cmd_group)

    def format_commands(self, ctx, formatter):
        """Overides default click cmd display."""
        commands = []
        for subcommand in self.list_commands(ctx):
            cmd = self.get_command(ctx, subcommand)
            if cmd.hidden:
                continue
            commands.append((subcommand, cmd))

        if commands:
            with formatter.section('Commands'):
                formatter.write_dl(
                    [(name, cmd.get_short_help_str()) for name, cmd in commands]
                )


@click.command(cls=ReanaCLI)
@click.option(
    "--loglevel",
    "-l",
    help="Sets log level",
    type=click.Choice(["DEBUG", "INFO", "WARNING"]),
    default="WARNING",
)
@click.pass_context
@click.pass_obj
def cli(obj, ctx, loglevel):
    """REANA client for interacting with REANA server."""
    logging.basicConfig(
        format=DEBUG_LOG_FORMAT if loglevel == "DEBUG" else LOG_FORMAT,
        stream=sys.stderr,
        level=loglevel,
    )
    ctx.obj = obj or Config()
