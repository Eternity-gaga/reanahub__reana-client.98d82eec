# -*- coding: utf-8 -*-
#
# This file is part of REANA.
# Copyright (C) 2021 CERN.
#
# REANA is free software; you can redistribute it and/or modify it
# under the terms of the MIT License; see LICENSE file for more details.

"""reana-client output print configuration."""

import click

from reana_client.config import (
    PRINTER_COLOUR_ERROR,
    PRINTER_COLOUR_INFO,
    PRINTER_COLOUR_SUCCESS,
    PRINTER_COLOUR_WARNING,
)


def display_message(msg, msg_type=None, indented=False):
    """Display messages in console.

    :param msg: Message to display
    :param msg_type: Type of message (info/note/warning/error)
    :param indented: Message indented or not
    :type msg: str
    :type msg_type: str
    :type indented: bool
    """
    prefix = "    " if indented else ""
    if msg_type == "error":
        click.secho(prefix + msg, fg=PRINTER_COLOUR_ERROR)
    elif msg_type == "warning":
        click.secho(prefix + msg, fg=PRINTER_COLOUR_WARNING)
    elif msg_type == "success":
        click.secho(prefix + msg, fg=PRINTER_COLOUR_SUCCESS)
    else:  # default to info
        click.secho(prefix + msg, fg=PRINTER_COLOUR_INFO)
