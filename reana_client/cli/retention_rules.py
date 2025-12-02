# -*- coding: utf-8 -*-
#
# This file is part of REANA.
# Copyright (C) 2022 CERN.
#
# REANA is free software; you can redistribute it and/or modify it
# under the terms of the MIT License; see LICENSE file for more details.
"""REANA client retention-rules related commands."""

import logging
import sys
from typing import Optional, Tuple

import click

from reana_client.api.client import get_workflow_retention_rules
from reana_client.cli.utils import (
    add_access_token_options,
    add_workflow_option,
    check_connection,
    display_formatted_output,
)
from reana_client.printer import display_message


@click.group(help="Workspace file retention commands")
def retention_rules_group():
    """Workspace file retention commands."""
    pass


@retention_rules_group.command()
@add_workflow_option
@add_access_token_options
@check_connection
@click.option(
    "--format",
    "_format",
    multiple=True,
    help="Format output according to column titles or column values. "
    "Use `<columm_name>=<column_value>` format. "
    "E.g. display pattern and status of active retention rules "
    "`--format workspace_files,status=active`.",
)
@click.option(
    "--json",
    "output_format",
    flag_value="json",
    default=None,
    help="Get output in JSON format.",
)
def retention_rules_list(access_token: str, workflow: str, _format: Tuple[
    str], output_format: Optional[str]) ->None:
    """List the retention rules for a workflow.

    Example:

    	 $ reana-client retention-rules-list -w myanalysis.42
    """
    try:
        response = get_workflow_retention_rules(access_token, workflow)
        headers = ["id", "workspace_files", "retention_days", "status", "created_at"]
        data = []
        for rule in response:
            data.append(
                dict(
                    zip(
                        headers,
                        [
                            rule["id"],
                            rule["workspace_files"],
                            rule["retention_days"],
                            rule["status"],
                            rule["created_at"],
                        ],
                    )
                )
            )

        display_formatted_output(data, headers, _format, output_format)
    except Exception as e:
        logging.debug(str(e))
        display_message(
            "Could not list the retention rules for workflow {0}:\n{1}".format(
                workflow, str(e)
            ),
            msg_type="error",
        )
        sys.exit(1)
