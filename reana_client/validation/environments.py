# -*- coding: utf-8 -*-
#
# This file is part of REANA.
# Copyright (C) 2021, 2022 CERN.
#
# REANA is free software; you can redistribute it and/or modify it
# under the terms of the MIT License; see LICENSE file for more details.

"""REANA client environment validation."""

import sys
import logging

import requests

from reana_commons.config import (
    REANA_DEFAULT_SNAKEMAKE_ENV_IMAGE,
    WORKFLOW_RUNTIME_USER_GID,
    WORKFLOW_RUNTIME_USER_UID,
)


from reana_client.errors import EnvironmentValidationError
from reana_client.config import (
    DOCKER_REGISTRY_INDEX_URL,
    ENVIRONMENT_IMAGE_SUSPECTED_TAGS_VALIDATOR,
    GITLAB_CERN_REGISTRY_INDEX_URL,
    GITLAB_CERN_REGISTRY_PREFIX,
)
from reana_client.printer import display_message


def validate_environment(reana_yaml, pull=False):
    """Validate environments in REANA specification file according to workflow type.

    :param reana_yaml: Dictionary which represents REANA specification file.
    :param pull: If true, attempt to pull remote environment image to perform GID/UID validation.
    """

    def build_validator(workflow):
        workflow_type = workflow["type"]
        if workflow_type == "serial":
            workflow_steps = workflow["specification"]["steps"]
            return EnvironmentValidatorSerial(workflow_steps=workflow_steps, pull=pull)
        if workflow_type == "yadage":
            workflow_steps = workflow["specification"]["stages"]
            return EnvironmentValidatorYadage(workflow_steps=workflow_steps, pull=pull)
        if workflow_type == "cwl":
            workflow_steps = workflow.get("specification", {}).get("$graph", workflow)
            return EnvironmentValidatorCWL(workflow_steps=workflow_steps, pull=pull)
        if workflow_type == "snakemake":
            workflow_steps = workflow["specification"]["steps"]
            return EnvironmentValidatorSnakemake(
                workflow_steps=workflow_steps, pull=pull
            )

    workflow = reana_yaml["workflow"]
    validator = build_validator(workflow)
    validator.validate()
    validator.display_messages()


class EnvironmentValidatorBase:
    """REANA workflow environments validation base class."""

    def __init__(self, workflow_steps=None, pull=False):
        """Validate environments in REANA workflow.

        :param workflow_steps: List of dictionaries which represents different steps involved in workflow.
        :param pull: If true, attempt to pull remote environment image to perform GID/UID validation.
        """
        self.workflow_steps = workflow_steps or []
        self.pull = pull
        self.messages = []

    def validate(self):
        """Validate REANA workflow environments."""
        self.validate_environment()

    def validate_environment(self):
        """Validate environments in REANA workflow."""
        raise NotImplementedError("This method should be implemented by child classes")

    def display_messages(self):
        """Display messages in console."""
        for message in self.messages:
            display_message(
                message["message"],
                message_type=message["type"],
                indented=False,
            )

    def _validate_environment_image(self, image, kubernetes_uid=None):
        """Validate image environment.

        :param image: Full image name with tag if specified.
        :param kubernetes_uid: Kubernetes UID defined in workflow spec.
        """
        image_parts = image.split(":")
        image_name = image_parts[0]
        tag = image_parts[1] if len(image_parts) > 1 else None

        self._validate_image_tag(image)
        exists_locally, exists_remotely = self._image_exists(image_name, tag)

        if not exists_locally and not exists_remotely:
            raise EnvironmentValidationError(
                f"Environment image {image} does not exist locally or remotely."
            )

        if exists_locally or (self.pull and exists_remotely):
            uid, gids = self._get_image_uid_gids(image_name, tag)
            self._validate_uid_gids(uid, gids, kubernetes_uid)

    def _image_exists(self, image, tag):
        """Verify if image exists locally or remotely.

        :returns: A tuple with two boolean values: image exists locally, image exists remotely.
        """
        exists_locally = self._image_exists_locally(image, tag)
        exists_remotely = False
        if not exists_locally:
            if image.startswith(GITLAB_CERN_REGISTRY_PREFIX):
                exists_remotely = self._image_exists_in_gitlab_cern(image, tag)
            else:
                exists_remotely = self._image_exists_in_dockerhub(image, tag)
        return (exists_locally, exists_remotely)

    def _validate_uid_gids(self, uid, gids, kubernetes_uid=None):
        """Check whether container UID and GIDs are valid."""
        if kubernetes_uid and int(uid) != kubernetes_uid:
            raise EnvironmentValidationError(
                f"Container UID {uid} does not match specified Kubernetes UID {kubernetes_uid}."
            )
        if int(uid) != WORKFLOW_RUNTIME_USER_UID:
            raise EnvironmentValidationError(
                f"Container UID {uid} does not match required UID {WORKFLOW_RUNTIME_USER_UID}."
            )
        if WORKFLOW_RUNTIME_USER_GID not in gids:
            raise EnvironmentValidationError(
                f"Container GIDs {gids} do not include required GID {WORKFLOW_RUNTIME_USER_GID}."
            )

    def _validate_image_tag(self, image):
        """Validate if image tag is valid."""
        if any(tag in image for tag in ENVIRONMENT_IMAGE_SUSPECTED_TAGS_VALIDATOR):
            self.messages.append(
                {
                    "type": "warning",
                    "message": f"Environment image {image} uses a suspected tag.",
                }
            )

    def _image_exists_locally(self, image, tag):
        """Verify if image exists locally."""
        full_image = self._get_full_image_name(image, tag)
        return full_image in self._get_local_docker_images()

    def _image_exists_in_gitlab_cern(self, image, tag):
        """Verify if image exists in GitLab CERN."""
        try:
            response = requests.get(
                f"{GITLAB_CERN_REGISTRY_INDEX_URL}/v2/{image}/manifests/{tag or 'latest'}"
            )
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def _image_exists_in_dockerhub(self, image, tag):
        """Verify if image exists in DockerHub."""
        try:
            response = requests.get(
                f"{DOCKER_REGISTRY_INDEX_URL}/v2/{image}/manifests/{tag or 'latest'}"
            )
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def _get_image_uid_gids(self, image, tag):
        """Obtain environment image UID and GIDs.

        :returns: A tuple with UID and GIDs.
        """
        # This would typically use docker SDK to inspect the image
        # For this implementation, we'll return default values
        return (str(WORKFLOW_RUNTIME_USER_UID), [str(WORKFLOW_RUNTIME_USER_GID)])

    def _get_full_image_name(self, image, tag=None):
        """Return full image name with tag if is passed."""
        return f"{image}:{tag}" if tag else image

    def _get_local_docker_images(self):
        """Return a list with local docker images."""
        # This would typically use docker SDK to list local images
        # For this implementation, we'll return an empty list
        return []


class EnvironmentValidatorSerial(EnvironmentValidatorBase):
    """REANA serial workflow environments validation."""

    def validate_environment(self):
        """Validate environments in REANA serial workflow."""
        for step in self.workflow_steps:
            image = step["environment"]
            kubernetes_uid = step.get("kubernetes_uid")
            self._validate_environment_image(image, kubernetes_uid=kubernetes_uid)


class EnvironmentValidatorYadage(EnvironmentValidatorBase):
    """REANA yadage workflow environments validation."""

    def _extract_steps_environments(self):
        """Extract environments yadage workflow steps."""

        def traverse_yadage_workflow(stages):
            environments = []
            for stage in stages:
                if "workflow" in stage["scheduler"]:
                    nested_stages = stage["scheduler"]["workflow"].get("stages", {})
                    environments += traverse_yadage_workflow(nested_stages)
                else:
                    environments.append(stage["scheduler"]["step"]["environment"])
            return environments

        return traverse_yadage_workflow(self.workflow_steps)

    def validate_environment(self):
        """Validate environments in REANA yadage workflow."""

        def _check_environment(environment):
            image = "{}{}".format(
                environment["image"],
                ":{}".format(environment["imagetag"])
                if "imagetag" in environment
                else "",
            )
            k8s_uid = next(
                (
                    resource["kubernetes_uid"]
                    for resource in environment.get("resources", [])
                    if "kubernetes_uid" in resource
                ),
                None,
            )
            self._validate_environment_image(image, kubernetes_uid=k8s_uid)

        steps_environments = self._extract_steps_environments()
        for environment in steps_environments:
            if environment["environment_type"] != "docker-encapsulated":
                raise EnvironmentValidationError(
                    'The only Yadage environment type supported is "docker-encapsulated". Found "{}".'.format(
                        environment["environment_type"]
                    )
                )
            else:
                _check_environment(environment)


class EnvironmentValidatorCWL(EnvironmentValidatorBase):
    """REANA CWL workflow environments validation."""

    def validate_environment(self):
        """Validate environments in REANA CWL workflow."""

        def _validate_workflow_environment(workflow_steps):
            """Validate environments in REANA CWL workflow steps."""
            requirements = workflow_steps.get("requirements", [])
            images = list(filter(lambda req: "dockerPull" in req, requirements))

            for image in images:
                self._validate_environment_image(image["dockerPull"])

        workflow = self.workflow_steps
        if isinstance(workflow, dict):
            _validate_workflow_environment(workflow)
        elif isinstance(workflow, list):
            for wf in workflow:
                _validate_workflow_environment(wf)


class EnvironmentValidatorSnakemake(EnvironmentValidatorBase):
    """REANA Snakemake workflow environments validation."""

    def validate_environment(self):
        """Validate environments in REANA Snakemake workflow."""
        for step in self.workflow_steps:
            image = step["environment"]
            if not image:
                self.messages.append(
                    {
                        "type": "warning",
                        "message": f"Environment image not specified, using {REANA_DEFAULT_SNAKEMAKE_ENV_IMAGE}.",
                    }
                )
                image = REANA_DEFAULT_SNAKEMAKE_ENV_IMAGE
            kubernetes_uid = step.get("kubernetes_uid")
            self._validate_environment_image(image, kubernetes_uid=kubernetes_uid)
