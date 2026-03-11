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
Data validation module for pyspread.

Provides validation rules that can be applied to cells to restrict
what values they can contain.

**Provides**

 * :class:`ValidationRuleType`: Enum of validation rule types
 * :class:`ValidationRule`: Single validation rule definition
 * :class:`CellValidation`: Validation rules storage with cell key lookup
 * :class:`ValidationResult`: Result of validating a cell value

"""

from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union
import re
import ast

try:
    from pyspread.lib.selection import Selection
except ImportError:
    from lib.selection import Selection


class ValidationRuleType(Enum):
    """Types of validation rules that can be applied to cells"""
    
    NONE = "none"
    NUMBER_RANGE = "number_range"
    INTEGER_ONLY = "integer_only"
    DECIMAL_PLACES = "decimal_places"
    TEXT_LENGTH = "text_length"
    REGEX_PATTERN = "regex_pattern"
    LIST_VALUES = "list_values"
    CUSTOM_FORMULA = "custom_formula"
    DATE_RANGE = "date_range"
    NOT_EMPTY = "not_empty"


class ValidationResult:
    """Result of validating a cell value"""
    
    def __init__(self, is_valid: bool, error_message: str = None):
        self.is_valid = is_valid
        self.error_message = error_message if not is_valid else None
    
    def __bool__(self) -> bool:
        return self.is_valid
    
    def __repr__(self) -> str:
        if self.is_valid:
            return "ValidationResult(valid=True)"
        return f"ValidationResult(valid=False, error='{self.error_message}')"


class ValidationRule:
    """A single validation rule that can be applied to cells"""
    
    def __init__(self, 
                 rule_type: ValidationRuleType = ValidationRuleType.NONE,
                 parameters: Dict[str, Any] = None,
                 error_message: str = None,
                 allow_empty: bool = True):
        """
        :param rule_type: Type of validation rule
        :param parameters: Rule-specific parameters
        :param error_message: Custom error message to display on validation failure
        :param allow_empty: Whether empty cells pass validation
        """
        self.rule_type = rule_type
        self.parameters = parameters or {}
        self.custom_error_message = error_message
        self.allow_empty = allow_empty
    
    def validate(self, value: Any, cell_key: Tuple[int, int, int] = None,
                 code_array: Any = None) -> ValidationResult:
        """Validate a cell value against this rule
        
        :param value: The value to validate
        :param cell_key: Key of the cell being validated (row, col, table)
        :param code_array: CodeArray for custom formula evaluation
        :returns: ValidationResult indicating if value is valid
        """
        if value is None or (isinstance(value, str) and value.strip() == ""):
            if self.allow_empty:
                return ValidationResult(True)
            if self.rule_type == ValidationRuleType.NOT_EMPTY:
                return self._make_error("Cell cannot be empty")
            if not self.allow_empty:
                return self._make_error("Cell cannot be empty")
        
        validators = {
            ValidationRuleType.NONE: self._validate_none,
            ValidationRuleType.NUMBER_RANGE: self._validate_number_range,
            ValidationRuleType.INTEGER_ONLY: self._validate_integer_only,
            ValidationRuleType.DECIMAL_PLACES: self._validate_decimal_places,
            ValidationRuleType.TEXT_LENGTH: self._validate_text_length,
            ValidationRuleType.REGEX_PATTERN: self._validate_regex_pattern,
            ValidationRuleType.LIST_VALUES: self._validate_list_values,
            ValidationRuleType.CUSTOM_FORMULA: lambda v: self._validate_custom_formula(
                v, cell_key, code_array),
            ValidationRuleType.DATE_RANGE: self._validate_date_range,
            ValidationRuleType.NOT_EMPTY: self._validate_not_empty,
        }
        
        validator = validators.get(self.rule_type, self._validate_none)
        return validator(value)
    
    def _make_error(self, default_message: str) -> ValidationResult:
        """Create an error result with custom or default message"""
        message = self.custom_error_message or default_message
        return ValidationResult(False, message)
    
    def _validate_none(self, value: Any) -> ValidationResult:
        """No validation - always passes"""
        return ValidationResult(True)
    
    def _validate_number_range(self, value: Any) -> ValidationResult:
        """Validate that value is a number within specified range"""
        min_val = self.parameters.get("min")
        max_val = self.parameters.get("max")
        
        try:
            num_value = float(value)
        except (ValueError, TypeError):
            return self._make_error(f"Value must be a number")
        
        if min_val is not None and num_value < min_val:
            return self._make_error(f"Value must be at least {min_val}")
        
        if max_val is not None and num_value > max_val:
            return self._make_error(f"Value must be at most {max_val}")
        
        return ValidationResult(True)
    
    def _validate_integer_only(self, value: Any) -> ValidationResult:
        """Validate that value is an integer"""
        try:
            float_val = float(value)
            if float_val != int(float_val):
                return self._make_error("Value must be a whole number")
        except (ValueError, TypeError):
            return self._make_error("Value must be a whole number")
        
        return ValidationResult(True)
    
    def _validate_decimal_places(self, value: Any) -> ValidationResult:
        """Validate decimal places"""
        max_decimals = self.parameters.get("max_decimals", 2)
        
        try:
            float_val = float(value)
            str_val = str(value)
            if '.' in str_val:
                decimals = len(str_val.split('.')[1])
                if decimals > max_decimals:
                    return self._make_error(
                        f"Value must have at most {max_decimals} decimal places")
        except (ValueError, TypeError):
            return self._make_error("Value must be a number")
        
        return ValidationResult(True)
    
    def _validate_text_length(self, value: Any) -> ValidationResult:
        """Validate text length"""
        min_length = self.parameters.get("min_length", 0)
        max_length = self.parameters.get("max_length")
        
        text = str(value)
        
        if len(text) < min_length:
            return self._make_error(
                f"Text must be at least {min_length} characters")
        
        if max_length is not None and len(text) > max_length:
            return self._make_error(
                f"Text must be at most {max_length} characters")
        
        return ValidationResult(True)
    
    def _validate_regex_pattern(self, value: Any) -> ValidationResult:
        """Validate value against regex pattern"""
        pattern = self.parameters.get("pattern", ".*")
        
        try:
            if not re.match(pattern, str(value)):
                return self._make_error(
                    f"Value does not match required pattern")
        except re.error:
            return self._make_error("Invalid validation pattern")
        
        return ValidationResult(True)
    
    def _validate_list_values(self, value: Any) -> ValidationResult:
        """Validate that value is in allowed list"""
        allowed_values = self.parameters.get("values", [])
        case_sensitive = self.parameters.get("case_sensitive", True)
        
        str_value = str(value)
        
        if case_sensitive:
            if str_value not in allowed_values:
                values_str = ", ".join(str(v) for v in allowed_values[:5])
                if len(allowed_values) > 5:
                    values_str += ", ..."
                return self._make_error(
                    f"Value must be one of: {values_str}")
        else:
            lower_allowed = [str(v).lower() for v in allowed_values]
            if str_value.lower() not in lower_allowed:
                values_str = ", ".join(str(v) for v in allowed_values[:5])
                if len(allowed_values) > 5:
                    values_str += ", ..."
                return self._make_error(
                    f"Value must be one of: {values_str}")
        
        return ValidationResult(True)
    
    def _validate_custom_formula(self, value: Any, 
                                  cell_key: Tuple[int, int, int],
                                  code_array: Any) -> ValidationResult:
        """Validate using custom Python expression"""
        formula = self.parameters.get("formula", "True")
        
        if code_array is None:
            return ValidationResult(True)
        
        try:
            env = {
                'value': value,
                'V': value,
                'row': cell_key[0] if cell_key else 0,
                'col': cell_key[1] if cell_key else 0,
                'table': cell_key[2] if cell_key else 0,
                'R': cell_key[0] if cell_key else 0,
                'C': cell_key[1] if cell_key else 0,
                'T': cell_key[2] if cell_key else 0,
                'S': code_array,
            }
            result = eval(formula, {"__builtins__": {}}, env)
            
            if not result:
                return self._make_error("Value does not satisfy validation rule")
            
        except Exception as e:
            return self._make_error(f"Validation error: {str(e)}")
        
        return ValidationResult(True)
    
    def _validate_date_range(self, value: Any) -> ValidationResult:
        """Validate date is within range"""
        from datetime import datetime, date
        
        min_date_str = self.parameters.get("min_date")
        max_date_str = self.parameters.get("max_date")
        date_format = self.parameters.get("format", "%Y-%m-%d")
        
        try:
            if isinstance(value, (datetime, date)):
                date_val = value if isinstance(value, date) else value.date()
            else:
                date_val = datetime.strptime(str(value), date_format).date()
        except ValueError:
            return self._make_error(f"Value must be a valid date ({date_format})")
        
        if min_date_str:
            try:
                min_date = datetime.strptime(min_date_str, date_format).date()
                if date_val < min_date:
                    return self._make_error(f"Date must be on or after {min_date_str}")
            except ValueError:
                pass
        
        if max_date_str:
            try:
                max_date = datetime.strptime(max_date_str, date_format).date()
                if date_val > max_date:
                    return self._make_error(f"Date must be on or before {max_date_str}")
            except ValueError:
                pass
        
        return ValidationResult(True)
    
    def _validate_not_empty(self, value: Any) -> ValidationResult:
        """Validate that cell is not empty"""
        if value is None or (isinstance(value, str) and value.strip() == ""):
            return self._make_error("Cell cannot be empty")
        return ValidationResult(True)
    
    def to_dict(self) -> Dict:
        """Serialize rule to dictionary for storage"""
        return {
            "rule_type": self.rule_type.value,
            "parameters": self.parameters,
            "error_message": self.custom_error_message,
            "allow_empty": self.allow_empty,
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "ValidationRule":
        """Deserialize rule from dictionary"""
        rule_type = ValidationRuleType(data.get("rule_type", "none"))
        return cls(
            rule_type=rule_type,
            parameters=data.get("parameters", {}),
            error_message=data.get("error_message"),
            allow_empty=data.get("allow_empty", True),
        )
    
    def get_description(self) -> str:
        """Get human-readable description of the rule"""
        descriptions = {
            ValidationRuleType.NONE: "No validation",
            ValidationRuleType.NUMBER_RANGE: self._describe_number_range(),
            ValidationRuleType.INTEGER_ONLY: "Integer numbers only",
            ValidationRuleType.DECIMAL_PLACES: self._describe_decimal_places(),
            ValidationRuleType.TEXT_LENGTH: self._describe_text_length(),
            ValidationRuleType.REGEX_PATTERN: f"Pattern: {self.parameters.get('pattern', '')}",
            ValidationRuleType.LIST_VALUES: self._describe_list_values(),
            ValidationRuleType.CUSTOM_FORMULA: "Custom formula",
            ValidationRuleType.DATE_RANGE: self._describe_date_range(),
            ValidationRuleType.NOT_EMPTY: "Cannot be empty",
        }
        return descriptions.get(self.rule_type, "Unknown rule")
    
    def _describe_number_range(self) -> str:
        min_val = self.parameters.get("min")
        max_val = self.parameters.get("max")
        if min_val is not None and max_val is not None:
            return f"Number between {min_val} and {max_val}"
        elif min_val is not None:
            return f"Number >= {min_val}"
        elif max_val is not None:
            return f"Number <= {max_val}"
        return "Any number"
    
    def _describe_decimal_places(self) -> str:
        max_decimals = self.parameters.get("max_decimals", 2)
        return f"Max {max_decimals} decimal places"
    
    def _describe_text_length(self) -> str:
        min_len = self.parameters.get("min_length", 0)
        max_len = self.parameters.get("max_length")
        if min_len > 0 and max_len:
            return f"Text length {min_len}-{max_len}"
        elif min_len > 0:
            return f"Text length >= {min_len}"
        elif max_len:
            return f"Text length <= {max_len}"
        return "Any text length"
    
    def _describe_list_values(self) -> str:
        values = self.parameters.get("values", [])
        if len(values) <= 3:
            return f"One of: {', '.join(str(v) for v in values)}"
        return f"One of {len(values)} allowed values"
    
    def _describe_date_range(self) -> str:
        min_date = self.parameters.get("min_date")
        max_date = self.parameters.get("max_date")
        if min_date and max_date:
            return f"Date {min_date} to {max_date}"
        elif min_date:
            return f"Date >= {min_date}"
        elif max_date:
            return f"Date <= {max_date}"
        return "Any date"


class CellValidationEntry:
    """Entry storing a validation rule for a selection of cells"""
    
    def __init__(self, selection: Selection, table: int, rule: ValidationRule):
        self.selection = selection
        self.table = table
        self.rule = rule
    
    def to_dict(self) -> Dict:
        """Serialize entry to dictionary"""
        return {
            "selection": {
                "block_tl": self.selection.block_tl,
                "block_br": self.selection.block_br,
                "rows": self.selection.rows,
                "columns": self.selection.columns,
                "cells": self.selection.cells,
            },
            "table": self.table,
            "rule": self.rule.to_dict(),
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "CellValidationEntry":
        """Deserialize entry from dictionary"""
        sel_data = data.get("selection", {})
        selection = Selection(
            sel_data.get("block_tl", []),
            sel_data.get("block_br", []),
            sel_data.get("rows", []),
            sel_data.get("columns", []),
            sel_data.get("cells", []),
        )
        table = data.get("table", 0)
        rule = ValidationRule.from_dict(data.get("rule", {}))
        return cls(selection, table, rule)


class CellValidation:
    """Storage for cell validation rules with efficient lookup"""
    
    def __init__(self):
        self._entries: List[CellValidationEntry] = []
        self._cache: Dict[Tuple[int, int, int], ValidationRule] = {}
        self._validation_results_cache: Dict[Tuple[int, int, int], ValidationResult] = {}
    
    def add_rule(self, selection: Selection, table: int, rule: ValidationRule):
        """Add a validation rule for a selection of cells
        
        :param selection: Selection of cells to apply rule to
        :param table: Table index
        :param rule: Validation rule to apply
        """
        entry = CellValidationEntry(selection, table, rule)
        self._entries.append(entry)
        self._clear_cache()
    
    def remove_rule(self, index: int):
        """Remove validation rule at given index"""
        if 0 <= index < len(self._entries):
            del self._entries[index]
            self._clear_cache()
    
    def clear(self):
        """Remove all validation rules"""
        self._entries.clear()
        self._clear_cache()
    
    def _clear_cache(self):
        """Clear internal caches"""
        self._cache.clear()
        self._validation_results_cache.clear()
    
    def get_rule(self, key: Tuple[int, int, int]) -> Optional[ValidationRule]:
        """Get validation rule for a cell
        
        :param key: Cell key (row, column, table)
        :returns: ValidationRule if one applies, None otherwise
        """
        if key in self._cache:
            return self._cache[key]
        
        row, col, table = key
        
        # Find the last applicable rule (later rules override earlier ones)
        applicable_rule = None
        for entry in self._entries:
            if entry.table == table and (row, col) in entry.selection:
                applicable_rule = entry.rule
        
        self._cache[key] = applicable_rule
        return applicable_rule
    
    def validate_cell(self, key: Tuple[int, int, int], value: Any,
                      code_array: Any = None) -> ValidationResult:
        """Validate a cell value
        
        :param key: Cell key (row, column, table)
        :param value: Value to validate
        :param code_array: CodeArray for custom formula evaluation
        :returns: ValidationResult
        """
        rule = self.get_rule(key)
        if rule is None or rule.rule_type == ValidationRuleType.NONE:
            return ValidationResult(True)
        
        return rule.validate(value, key, code_array)
    
    def invalidate_cell_result(self, key: Tuple[int, int, int]):
        """Invalidate cached validation result for a cell"""
        self._validation_results_cache.pop(key, None)
    
    def get_entries(self) -> List[CellValidationEntry]:
        """Get all validation entries"""
        return list(self._entries)
    
    def get_entries_for_table(self, table: int) -> List[CellValidationEntry]:
        """Get validation entries for a specific table"""
        return [e for e in self._entries if e.table == table]
    
    def to_list(self) -> List[Dict]:
        """Serialize all entries to list of dicts"""
        return [entry.to_dict() for entry in self._entries]
    
    def from_list(self, data: List[Dict]):
        """Load entries from list of dicts"""
        self.clear()
        for entry_data in data:
            entry = CellValidationEntry.from_dict(entry_data)
            self._entries.append(entry)
    
    def __len__(self) -> int:
        return len(self._entries)
    
    def __iter__(self):
        return iter(self._entries)
