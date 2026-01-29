# Copyright 2023-present, Argilla, Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from typing import Optional
from unittest.mock import MagicMock

import pytest
from distilabel.mixins.runtime_parameters import (
    RuntimeParameter,
    RuntimeParametersMixin,
)
from pydantic import Field, SecretStr


class DummyNestedClass(RuntimeParametersMixin):
    runtime_param1: RuntimeParameter[str] = Field(
        default=None, description="Runtime param 1"
    )
    runtime_param2: Optional[RuntimeParameter[str]] = Field(
        default=None, description="Runtime param 2"
    )


class DummyClass(RuntimeParametersMixin):
    nested_class: DummyNestedClass

    runtime_param1: RuntimeParameter[SecretStr] = Field(
        default=None, description="Runtime param 1"
    )
    runtime_param2: Optional[RuntimeParameter[SecretStr]] = Field(
        default=None, description="Runtime param 2"
    )


class DummyStep(RuntimeParametersMixin):
    """A dummy step that simulates a pipeline step with runtime parameters."""
    name: str = "dummy_step"
    pipeline: Optional[MagicMock] = None
    
    runtime_param1: RuntimeParameter[str] = Field(
        default=None, description="Runtime param 1"
    )
    runtime_param2: Optional[RuntimeParameter[str]] = Field(
        default=None, description="Runtime param 2"
    )
    
    class Config:
        arbitrary_types_allowed = True


class TestRuntimeParametersMixin:
    def test_runtime_parameters_names(self) -> None:
        dummy = DummyClass(nested_class=DummyNestedClass())

        assert dummy.runtime_parameters_names == {
            "runtime_param1": False,
            "runtime_param2": True,
            "nested_class": {
                "runtime_param1": False,
                "runtime_param2": True,
            },
        }

    def test_get_runtime_parameters_info(self) -> None:
        dummy = DummyClass(nested_class=DummyNestedClass())

        assert dummy.get_runtime_parameters_info() == [
            {
                "name": "nested_class",
                "runtime_parameters_info": [
                    {
                        "name": "runtime_param1",
                        "description": "Runtime param 1",
                        "optional": False,
                    },
                    {
                        "name": "runtime_param2",
                        "description": "Runtime param 2",
                        "optional": True,
                    },
                ],
            },
            {
                "name": "runtime_param1",
                "description": "Runtime param 1",
                "optional": False,
            },
            {
                "name": "runtime_param2",
                "description": "Runtime param 2",
                "optional": True,
            },
        ]

    def test_set_runtime_parameters(self) -> None:
        dummy = DummyClass(nested_class=DummyNestedClass())

        dummy.set_runtime_parameters(
            {
                "runtime_param1": "value1",
                "runtime_param2": "value2",
                "this_one_is_going_to_be_ignored": "for sure",
                "nested_class": {
                    "runtime_param1": "value3",
                    "runtime_param2": "value4",
                },
            }
        )

        assert dummy.runtime_param1.get_secret_value() == "value1"  # type: ignore
        assert dummy.runtime_param2.get_secret_value() == "value2"  # type: ignore
        assert dummy.nested_class.runtime_param1 == "value3"
        assert dummy.nested_class.runtime_param2 == "value4"


class TestRuntimeParametersWarning:
    """Tests for the warning feature when unknown runtime parameters are provided."""
    
    def test_warning_for_unknown_parameter(self) -> None:
        """Test that a warning is logged when an unknown parameter is provided."""
        step = DummyStep()
        mock_logger = MagicMock()
        mock_pipeline = MagicMock()
        mock_pipeline._logger = mock_logger
        step.pipeline = mock_pipeline
        
        step.set_runtime_parameters({
            "runtime_param1": "value1",
            "unknown_param": "value2",
        })
        
        mock_logger.warning.assert_called_once()
        warning_msg = mock_logger.warning.call_args[0][0]
        assert "unknown_param" in warning_msg
        assert "unknown" in warning_msg.lower()
    
    def test_warning_suggests_close_match(self) -> None:
        """Test that warning suggests similar parameter names (typo correction)."""
        step = DummyStep()
        mock_logger = MagicMock()
        mock_pipeline = MagicMock()
        mock_pipeline._logger = mock_logger
        step.pipeline = mock_pipeline
        
        # "runtime_param" is close to "runtime_param1" and "runtime_param2"
        step.set_runtime_parameters({
            "runtime_param": "value1",
        })
        
        mock_logger.warning.assert_called_once()
        warning_msg = mock_logger.warning.call_args[0][0]
        assert "runtime_param" in warning_msg
        assert "Did you mean" in warning_msg
    
    def test_warning_shows_available_params_when_no_close_match(self) -> None:
        """Test that warning shows available params when no close match found."""
        step = DummyStep()
        mock_logger = MagicMock()
        mock_pipeline = MagicMock()
        mock_pipeline._logger = mock_logger
        step.pipeline = mock_pipeline
        
        # "xyz" has no close match to any parameter
        step.set_runtime_parameters({
            "xyz": "value1",
        })
        
        mock_logger.warning.assert_called_once()
        warning_msg = mock_logger.warning.call_args[0][0]
        assert "xyz" in warning_msg
        assert "Available runtime parameters" in warning_msg
    
    def test_no_warning_without_pipeline(self) -> None:
        """Test that no warning is logged when step has no pipeline."""
        step = DummyStep()
        step.pipeline = None
        
        # Should not raise any error even with unknown param
        step.set_runtime_parameters({
            "unknown_param": "value1",
        })
        # No assertion needed - just checking it doesn't crash
