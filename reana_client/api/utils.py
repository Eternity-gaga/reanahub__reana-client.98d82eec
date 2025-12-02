# -*- coding: utf-8 -*-
#
# This file is part of REANA.
# Copyright (C) 2019, 2020, 2021 CERN.
#
# REANA is free software; you can redistribute it and/or modify it
# under the terms of the MIT License; see LICENSE file for more details.
"""REANA client API utils."""


def get_path_from_operation_id(paths_dict, operation_id):
    """Find API path based on operation id."""
    """TODO: Implement this function"""
    for path, operations in paths_dict.items():
        for method, operation_details in operations.items():
            if operation_details.get('operationId') == operation_id:
                return path
    return None
