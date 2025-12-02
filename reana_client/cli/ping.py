# -*- coding: utf-8 -*-
#
# This file is part of REANA.
# Copyright (C) 2017, 2018, 2019, 2020, 2021, 2022 CERN.
#
# REANA is free software; you can redistribute it and/or modify it
# under the terms of the MIT License; see LICENSE file for more details.
"""REANA client configuration commands."""

import json
import logging
import sys
import traceback

import click
from reana_client.cli.utils import add_access_token_options, check_connection
from reana_client.config import JSON
from reana_client.printer import display_message
from reana_client.version import __version__


@click.group(help="Configuration commands")
def configuration_group():
    """Configuration commands."""
    pass


@configuration_group.command("ping")
@click.pass_context
@add_access_token_options
@check_connection
def ping(ctx, access_token):  # noqa: D301
    """Check connection to REANA server.

    The ``ping`` command allows to test connection to REANA server.

    Examples:\n
    \t $ reana-client ping
    """
    try:
        from reana_client.api.client import ping as rs_ping
        from reana_client.utils import get_api_url

        logging.info("Connecting to {0}".format(get_api_url()))
        response = rs_ping(access_token)
        error = response.get("error")
        msg_color = "red" if error else "green"
        click.secho(
            "REANA server: {0}\n"
            "REANA server version: {1}\n"
            "REANA client version: {2}\n"
            "Authenticated as: {3} <{4}>\n"
            "Status: {5}".format(
                get_api_url(),
                response.get("reana_server_version", ""),
                __version__,
                response.get("full_name", ""),
                response.get("email"),
                response.get("status"),
            ),
            fg=msg_color,
        )
        logging.debug("Server response:\n{}".format(response))
        if error:
            sys.exit(1)
    except Exception as e:
        logging.debug(traceback.format_exc())
        logging.debug(str(e))
        display_message(
            "Could not connect to the selected REANA cluster "
            "server at {0}:\n{1}".format(get_api_url(), e),
            msg_type="error",
        )
        ctx.exit(1)


@configuration_group.command("version")
@click.pass_context
def version(ctx):  # noqa: D301
    """Show version.

    The ``version`` command shows REANA client version.

    Examples:\n
    \t $ reana-client version
    """
    display_message(__version__)


@configuration_group.command("info")
@click.option(
    "--json",
    "output_format",
    flag_value="json",
    default=None,
    help="Get output in JSON format.",
)
@click.pass_context
@add_access_token_options
@check_connection
def info(ctx, access_token: str, output_format: str):
    """List cluster general information.

    The ``info`` command lists general information about the cluster.

    Lists all the available workspaces. It also returns the default workspace
    defined by the admin.

    Examples:

    	 $ reana-client info
    """
    try:
        from reana_client.api.client import info as rs_info
        from reana_client.utils import get_api_url

        response = rs_info(access_token)
        error = response.get("error")
        
        if output_format == "json":
            click.echo(json.dumps(response))
        else:
            msg_color = "red" if error else "green"
            workspaces = response.get("workspaces_available", [])
            default_workspace = response.get("default_workspace", "")
            
            click.secho(
                "REANA cluster info:\n"
                "Available workspaces: {0}\n"
                "Default workspace: {1}\n"
                "Status: {2}".format(
                    ", ".join(workspaces) if workspaces else "None",
                    default_workspace if default_workspace else "Not specified",
                    response.get("status", "N/A")
                ),
                fg=msg_color
            )
            
        if error:
            sys.exit(1)
            
    except Exception as e:
        logging.debug(traceback.format_exc())
        logging.debug(str(e))
        display_message(
            "Could not retrieve cluster information:\n{0}".format(e),
            msg_type="error",
        )
        ctx.exit(1)
