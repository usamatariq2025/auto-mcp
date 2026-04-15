# api_collector_backend/parsers/sdk_parser.py
from __future__ import annotations

from typing import List
import inspect
import importlib
import subprocess
import sys

from .base import BaseSourceParser
from ..models import ToolDescription, ToolParameter, SourceInput


class PythonSDKParser(BaseSourceParser):
    TYPE_NAME = "sdk"

    def can_handle(
        self,
        *,
        raw_bytes: bytes | None,
        filename: str | None,
        source: SourceInput,
    ) -> bool:
        """
        This parser is used whenever sdk_name is provided (and optional source_type is 'sdk').
        """
        if source.source_type and source.source_type.lower() != self.TYPE_NAME:
            return False
        return bool(source.sdk_name)

    def _import_sdk(self, sdk_name: str):
        """
        Import the SDK module; if missing, try to pip install it and import again.
        """
        try:
            return importlib.import_module(sdk_name)
        except ModuleNotFoundError:
            # WARNING: installs arbitrary packages; only enable this on trusted environments.
            try:
                subprocess.check_call(
                    [sys.executable, "-m", "pip", "install", sdk_name]
                )
            except subprocess.CalledProcessError as e:
                raise ValueError(
                    f"Failed to install SDK '{sdk_name}': {e}"
                ) from e

            # Try to import again after installation
            try:
                return importlib.import_module(sdk_name)
            except Exception as e:
                raise ValueError(
                    f"SDK '{sdk_name}' could not be imported even after install: {e}"
                ) from e

    def parse(
        self,
        *,
        raw_bytes: bytes | None,
        filename: str | None,
        source: SourceInput,
    ) -> List[ToolDescription]:
        if not source.sdk_name:
            raise ValueError("sdk_name is required for SDK parser.")

        module = self._import_sdk(source.sdk_name)
        tools: List[ToolDescription] = []

        for name, obj in inspect.getmembers(module, inspect.isfunction):
            # Skip private / dunder functions
            if name.startswith("_"):
                continue

            sig = inspect.signature(obj)
            params: List[ToolParameter] = []
            for pname, param in sig.parameters.items():
                if pname in {"self", "cls"}:
                    continue
                if param.kind in (
                    inspect.Parameter.VAR_POSITIONAL,
                    inspect.Parameter.VAR_KEYWORD,
                ):
                    continue

                ptype = "string"
                if param.annotation in (int, "int"):
                    ptype = "integer"
                elif param.annotation in (float, "float"):
                    ptype = "number"
                elif param.annotation in (bool, "bool"):
                    ptype = "boolean"

                params.append(
                    ToolParameter(
                        name=pname,
                        type=ptype,
                        required=param.default is inspect._empty,
                        default=None
                        if param.default is inspect._empty
                        else str(param.default),
                    )
                )

            doc = (inspect.getdoc(obj) or "").strip()
            description = doc.split("\n\n", 1)[0] if doc else f"SDK function {name}"

            tools.append(
                ToolDescription(
                    name=self._normalize_name(f"{source.sdk_name}_{name}"),
                    description=description,
                    method=None,
                    path=None,
                    tags=[source.sdk_name],
                    parameters=params,
                    metadata={
                        "source": "python_sdk",
                        "sdk_module": source.sdk_name,
                        "sdk_function": name,
                    },
                )
            )

        return tools

    def _normalize_name(self, name: str) -> str:
        sanitized = "".join(
            ch if ch.isalnum() else "_" for ch in name.lower()
        ).strip("_")
        if sanitized and sanitized[0].isdigit():
            sanitized = "e_" + sanitized
        return sanitized[:64]
