# -*- coding: utf-8 -*-
#
# This file is part of REANA.
# Copyright (C) 2020, 2021, 2022 CERN.
#
# REANA is free software; you can redistribute it and/or modify it
# under the terms of the MIT License; see LICENSE file for more details.
"""REANA client quotas related commands."""

import logging
import sys

import click

from reana_commons.config import REANA_RESOURCE_HEALTH_COLORS
from reana_commons.utils import get_quota_resource_usage

from reana_client.cli.utils import (
    NotRequiredIf,
    add_access_token_options,
    check_connection,
    human_readable_or_raw_option,
)
from reana_client.printer import display_message


@click.group(help="Quota commands")
def quota_group():
    """Quota commands."""
    pass


@quota_group.command("quota-show")
@click.option(
    "--resource",
    "resource",
    cls=NotRequiredIf,
    not_required_if="resources",
    help="Specify quota resource. e.g. cpu, disk.",
)
@click.option(
    "--resources",
    "resources",
    is_flag=True,
    cls=NotRequiredIf,
    not_required_if="resource",
    help="Print available resources",
)
@click.option(
    "--report",
    "report",
    type=click.Choice(["limit", "usage"], case_sensitive=False),
    help="Specify quota report type. e.g. limit, usage.",
)
@human_readable_or_raw_option
@add_access_token_options
@click.pass_context
@check_connection
def quota_show(ctx, access_token, resource, resources, report,
    human_readable_or_raw):
    """Show user quota.

    The ``quota-show`` command displays quota usage for the user.

    Examples:

    	 $ reana-client quota-show --resource disk --report limit

    	 $ reana-client quota-show --resource disk --report usage

    	 $ reana-client quota-show --resource disk

    	 $ reana-client quota-show --resources
    """
    try:
        if resources:
            # Display available resources
            available_resources = ['cpu', 'disk']
            display_message('\n'.join(available_resources))
            return

        if not resource:
            display_message('Please specify a resource with --resource or use --resources to list available resources',
                           msg_type='error')
            sys.exit(1)

        quota_info = get_quota_resource_usage(access_token, resource)

        if report == 'limit':
            value = quota_info.get('limit', {}).get('raw', 0)
            if human_readable_or_raw == 'human-readable':
                value = quota_info.get('limit', {}).get('human_readable', 'N/A')
            display_message(f"Limit for {resource}: {value}")
        elif report == 'usage':
            value = quota_info.get('usage', {}).get('raw', 0)
            if human_readable_or_raw == 'human-readable':
                value = quota_info.get('usage', {}).get('human_readable', 'N/A')
            display_message(f"Usage for {resource}: {value}")
        else:
            # Show both limit and usage if no report type specified
            limit = quota_info.get('limit', {}).get('human_readable', 'N/A')
            usage = quota_info.get('usage', {}).get('human_readable', 'N/A')
            if human_readable_or_raw == 'raw':
                limit = quota_info.get('limit', {}).get('raw', 0)
                usage = quota_info.get('usage', {}).get('raw', 0)
            display_message(f"Quota for {resource}:\n"
                           f"  Limit: {limit}\n"
                           f"  Usage: {usage}")

    except Exception as e:
        logging.debug(str(e), exc_info=True)
        display_message('Could not retrieve quota information: {}'.format(str(e)),
                       msg_type='error')
        sys.exit(1)
