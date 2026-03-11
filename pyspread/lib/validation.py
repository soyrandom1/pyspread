# -*- coding: utf-8 -*-

# Copyright Martin Manns
# Distributed under the terms of the GNU General Public License

# --------------------------------------------------------------------
# pyspread is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# pyspread is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with pyspread.  If not, see <http://www.gnu.org/licenses/>.
# --------------------------------------------------------------------

"""
Data validation for spreadsheet cells.

Provides validation rules that can be applied to cells to ensure data
entered meets specific criteria. Supported validation types include:
- Number ranges (min/max values)
- Text length constraints
- Text patterns (regular expressions)
- List of allowed values
- Custom Python expressions

**Provides**

* :class:`ValidationRule`: Defines a single validation rule
* :class:`ValidationResult`: Result of validating a value
* :class:`CellValidations`: Storage for all cell validation rules

"""

from __future__ import annotations
import re
from enum import Enum
from typing import Any, Dict, List, NamedTuple, Optional, Tuple, Union

try:
    from pyspread.lib.selection import Selection
except ImportError:
    from lib.selection import Selection


class ValidationType(Enum):
    """Types of validation rules"""
    NUMBER_RANGE = "number_range"
    TEXT_LENGTH = "text_length"
    TEXT_PATTERN = "text_pattern"
    VALUE_LIST = "value_list"
    CUSTOM = "custom"


class ValidationResult(NamedTuple):
    """Result of a validation check"""
    is_valid: bool
    error_message: str = ""


class ValidationRule:
    """Defines a validation rule for cells.
    
    A validation rule specifies constraints that cell values must satisfy.
    Rules can be applied to individual cells, ranges, rows, or columns.
    """

    def __init__(self,
                 validation_type: ValidationType,
                 params: Dict[str, Any],
                 error_message: str = "",
                 allow_blank: bool = True):
        """
        :param validation_type: Type of validation to perform
        :param params: Parameters for the validation rule (type-specific)
        :param error_message: Custom error message to display on failure
        :param allow_blank: If True, empty/None values pass validation
        """
        self.validation_type = validation_type
        self.params = params
        self.error_message = error_message
        self.allow_blank = allow_blank

    def validate(self, value: Any) -> ValidationResult:
        """Validate a value against this rule.
        
        :param value: The value to validate
        :return: ValidationResult indicating success or failure
        """
        if value is None or (isinstance(value, str) and value.strip() == ""):
            if self.allow_blank:
                return ValidationResult(True)
            return ValidationResult(False, 
                self.error_message or "Value cannot be blank")

        try:
            if self.validation_type == ValidationType.NUMBER_RANGE:
                return self._validate_number_range(value)
            elif self.validation_type == ValidationType.TEXT_LENGTH:
                return self._validate_text_length(value)
            elif self.validation_type == ValidationType.TEXT_PATTERN:
                return self._validate_text_pattern(value)
            elif self.validation_type == ValidationType.VALUE_LIST:
                return self._validate_value_list(value)
            elif self.validation_type == ValidationType.CUSTOM:
                return self._validate_custom(value)
            else:
                return ValidationResult(True)
        except Exception as e:
            return ValidationResult(False, f"Validation error: {e}")

    def _validate_number_range(self, value: Any) -> ValidationResult:
        """Validate that value is a number within the specified range."""
        try:
            num_value = float(value)
        except (ValueError, TypeError):
            msg = self.error_message or f"Value must be a number"
            return ValidationResult(False, msg)

        min_val = self.params.get("min")
        max_val = self.params.get("max")

        if min_val is not None and num_value < min_val:
            msg = self.error_message or f"Value must be at least {min_val}"
            return ValidationResult(False, msg)

        if max_val is not None and num_value > max_val:
            msg = self.error_message or f"Value must be at most {max_val}"
            return ValidationResult(False, msg)

        return ValidationResult(True)

    def _validate_text_length(self, value: Any) -> ValidationResult:
        """Validate text length is within specified bounds."""
        text = str(value)
        length = len(text)

        min_len = self.params.get("min_length", 0)
        max_len = self.params.get("max_length")

        if length < min_len:
            msg = self.error_message or f"Text must be at least {min_len} characters"
            return ValidationResult(False, msg)

        if max_len is not None and length > max_len:
            msg = self.error_message or f"Text must be at most {max_len} characters"
            return ValidationResult(False, msg)

        return ValidationResult(True)

    def _validate_text_pattern(self, value: Any) -> ValidationResult:
        """Validate that text matches the specified regex pattern."""
        text = str(value)
        pattern = self.params.get("pattern", "")

        try:
            if not re.match(pattern, text):
                msg = self.error_message or f"Text must match pattern: {pattern}"
                return ValidationResult(False, msg)
        except re.error as e:
            return ValidationResult(False, f"Invalid pattern: {e}")

        return ValidationResult(True)

    def _validate_value_list(self, value: Any) -> ValidationResult:
        """Validate that value is in the allowed list."""
        allowed_values = self.params.get("values", [])
        
        # Try both the original value and string conversion
        if value in allowed_values or str(value) in allowed_values:
            return ValidationResult(True)

        msg = self.error_message or f"Value must be one of: {', '.join(str(v) for v in allowed_values)}"
        return ValidationResult(False, msg)

    def _validate_custom(self, value: Any) -> ValidationResult:
        """Validate using a custom Python expression.
        
        The expression can reference 'value' as the cell value being validated.
        """
        expression = self.params.get("expression", "True")

        try:
            # Create a safe evaluation context
            eval_context = {"value": value, "len": len, "str": str, "int": int, 
                           "float": float, "abs": abs, "min": min, "max": max}
            result = eval(expression, {"__builtins__": {}}, eval_context)
            if result:
                return ValidationResult(True)
            msg = self.error_message or f"Custom validation failed"
            return ValidationResult(False, msg)
        except Exception as e:
            return ValidationResult(False, f"Validation expression error: {e}")

    def to_dict(self) -> Dict[str, Any]:
        """Serialize rule to dictionary for storage."""
        return {
            "validation_type": self.validation_type.value,
            "params": self.params,
            "error_message": self.error_message,
            "allow_blank": self.allow_blank
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ValidationRule":
        """Deserialize rule from dictionary."""
        return cls(
            validation_type=ValidationType(data["validation_type"]),
            params=data["params"],
            error_message=data.get("error_message", ""),
            allow_blank=data.get("allow_blank", True)
        )

    def __repr__(self) -> str:
        return f"ValidationRule({self.validation_type.value}, {self.params})"

    def __eq__(self, other) -> bool:
        if not isinstance(other, ValidationRule):
            return False
        return (self.validation_type == other.validation_type and
                self.params == other.params and
                self.error_message == other.error_message and
                self.allow_blank == other.allow_blank)


class CellValidation(NamedTuple):
    """Associates a validation rule with a cell selection."""
    selection: Selection
    table: int
    rule: ValidationRule


class CellValidations(list):
    """Storage for cell validation rules.
    
    Similar to CellAttributes, this stores validation rules as a list of
    layers. Each layer describes validation for one selection in one table.
    A cell's validation is determined by the last matching rule.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._cache: Dict[Tuple[int, int, int], Optional[ValidationRule]] = {}

    def append(self, cell_validation: CellValidation):
        """Append a validation rule, clearing cache.
        
        :param cell_validation: Validation to be appended
        """
        if not isinstance(cell_validation, CellValidation):
            raise TypeError(f"{cell_validation} is not a CellValidation")
        
        super().append(cell_validation)
        self._cache.clear()

    def get_rule(self, key: Tuple[int, int, int]) -> Optional[ValidationRule]:
        """Get the validation rule for a cell, if any.
        
        :param key: Cell key (row, column, table)
        :return: ValidationRule or None
        """
        if key in self._cache:
            return self._cache[key]

        row, col, tab = key
        result = None

        for selection, table, rule in self:
            if table == tab and (row, col) in selection:
                result = rule

        self._cache[key] = result
        return result

    def validate_cell(self, key: Tuple[int, int, int], value: Any) -> ValidationResult:
        """Validate a cell value against its rule.
        
        :param key: Cell key (row, column, table)
        :param value: Value to validate
        :return: ValidationResult
        """
        rule = self.get_rule(key)
        if rule is None:
            return ValidationResult(True)
        return rule.validate(value)

    def remove_for_selection(self, selection: Selection, table: int):
        """Remove all validations for a specific selection and table.
        
        :param selection: Selection to remove validations for
        :param table: Table number
        """
        indices_to_remove = []
        for i, (sel, tab, _) in enumerate(self):
            if sel == selection and tab == table:
                indices_to_remove.append(i)
        
        for i in reversed(indices_to_remove):
            self.pop(i)
        
        self._cache.clear()

    def clear_cache(self):
        """Clear the validation cache."""
        self._cache.clear()

    def for_table(self, table: int) -> List[CellValidation]:
        """Return validations for a given table.
        
        :param table: Table to get validations for
        :return: List of CellValidation for the table
        """
        return [cv for cv in self if cv.table == table]

    def get_invalid_cells(self, code_array, table: int) -> Dict[Tuple[int, int, int], str]:
        """Get all cells with validation errors on a table.
        
        :param code_array: The code array to get cell values from
        :param table: Table to check
        :return: Dict mapping cell keys to error messages
        """
        invalid_cells = {}
        
        for selection, tab, rule in self:
            if tab != table:
                continue
            
            # Get the cells covered by this validation
            shape = code_array.shape
            for row, col in selection.cell_generator(shape):
                key = (row, col, table)
                try:
                    value = code_array[key]
                    result = rule.validate(value)
                    if not result.is_valid:
                        invalid_cells[key] = result.error_message
                except Exception:
                    pass
        
        return invalid_cells
