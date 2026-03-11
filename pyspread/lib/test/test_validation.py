#!/usr/bin/env python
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
test_validation
===============

Unit tests for validation.py

"""

import sys
from os.path import abspath, dirname, join

import pytest

pyspread_path = abspath(join(dirname(__file__) + "/../.."))
sys.path.insert(0, pyspread_path)

from lib.validation import (
    ValidationRule, ValidationType, ValidationResult,
    CellValidation, CellValidations
)
from lib.selection import Selection

sys.path.pop(0)


class TestValidationRule:
    """Unit tests for ValidationRule"""

    def test_number_range_valid(self):
        """Test number range validation with valid values"""
        rule = ValidationRule(
            ValidationType.NUMBER_RANGE,
            {"min": 1, "max": 100}
        )
        
        assert rule.validate(50).is_valid
        assert rule.validate(1).is_valid
        assert rule.validate(100).is_valid
        assert rule.validate("50").is_valid  # String that's a number

    def test_number_range_invalid(self):
        """Test number range validation with invalid values"""
        rule = ValidationRule(
            ValidationType.NUMBER_RANGE,
            {"min": 1, "max": 100}
        )
        
        result = rule.validate(0)
        assert not result.is_valid
        assert "at least 1" in result.error_message

        result = rule.validate(101)
        assert not result.is_valid
        assert "at most 100" in result.error_message

        result = rule.validate("not a number")
        assert not result.is_valid
        assert "must be a number" in result.error_message

    def test_number_range_min_only(self):
        """Test number range with only minimum specified"""
        rule = ValidationRule(
            ValidationType.NUMBER_RANGE,
            {"min": 0}
        )
        
        assert rule.validate(0).is_valid
        assert rule.validate(1000000).is_valid
        assert not rule.validate(-1).is_valid

    def test_number_range_max_only(self):
        """Test number range with only maximum specified"""
        rule = ValidationRule(
            ValidationType.NUMBER_RANGE,
            {"max": 100}
        )
        
        assert rule.validate(-1000).is_valid
        assert rule.validate(100).is_valid
        assert not rule.validate(101).is_valid

    def test_text_length_valid(self):
        """Test text length validation with valid values"""
        rule = ValidationRule(
            ValidationType.TEXT_LENGTH,
            {"min_length": 2, "max_length": 10}
        )
        
        assert rule.validate("ab").is_valid
        assert rule.validate("abcdefghij").is_valid
        assert rule.validate("hello").is_valid

    def test_text_length_invalid(self):
        """Test text length validation with invalid values"""
        rule = ValidationRule(
            ValidationType.TEXT_LENGTH,
            {"min_length": 2, "max_length": 10}
        )
        
        result = rule.validate("a")
        assert not result.is_valid
        assert "at least 2" in result.error_message

        result = rule.validate("this is way too long")
        assert not result.is_valid
        assert "at most 10" in result.error_message

    def test_text_pattern_valid(self):
        """Test text pattern validation with valid values"""
        rule = ValidationRule(
            ValidationType.TEXT_PATTERN,
            {"pattern": r"^[A-Z]{2}\d{4}$"}
        )
        
        assert rule.validate("AB1234").is_valid
        assert rule.validate("ZZ9999").is_valid

    def test_text_pattern_invalid(self):
        """Test text pattern validation with invalid values"""
        rule = ValidationRule(
            ValidationType.TEXT_PATTERN,
            {"pattern": r"^[A-Z]{2}\d{4}$"}
        )
        
        result = rule.validate("abc123")
        assert not result.is_valid
        assert "must match pattern" in result.error_message

        result = rule.validate("AB12")
        assert not result.is_valid

    def test_value_list_valid(self):
        """Test value list validation with valid values"""
        rule = ValidationRule(
            ValidationType.VALUE_LIST,
            {"values": ["red", "green", "blue"]}
        )
        
        assert rule.validate("red").is_valid
        assert rule.validate("green").is_valid
        assert rule.validate("blue").is_valid

    def test_value_list_invalid(self):
        """Test value list validation with invalid values"""
        rule = ValidationRule(
            ValidationType.VALUE_LIST,
            {"values": ["red", "green", "blue"]}
        )
        
        result = rule.validate("yellow")
        assert not result.is_valid
        assert "must be one of" in result.error_message

    def test_custom_validation_valid(self):
        """Test custom expression validation with valid values"""
        rule = ValidationRule(
            ValidationType.CUSTOM,
            {"expression": "value > 0 and value < 100"}
        )
        
        assert rule.validate(50).is_valid
        assert rule.validate(1).is_valid
        assert rule.validate(99).is_valid

    def test_custom_validation_invalid(self):
        """Test custom expression validation with invalid values"""
        rule = ValidationRule(
            ValidationType.CUSTOM,
            {"expression": "value > 0 and value < 100"}
        )
        
        result = rule.validate(0)
        assert not result.is_valid

        result = rule.validate(100)
        assert not result.is_valid

    def test_allow_blank_true(self):
        """Test that blank values pass when allow_blank is True"""
        rule = ValidationRule(
            ValidationType.NUMBER_RANGE,
            {"min": 1, "max": 100},
            allow_blank=True
        )
        
        assert rule.validate(None).is_valid
        assert rule.validate("").is_valid
        assert rule.validate("   ").is_valid

    def test_allow_blank_false(self):
        """Test that blank values fail when allow_blank is False"""
        rule = ValidationRule(
            ValidationType.NUMBER_RANGE,
            {"min": 1, "max": 100},
            allow_blank=False
        )
        
        result = rule.validate(None)
        assert not result.is_valid
        assert "cannot be blank" in result.error_message

    def test_custom_error_message(self):
        """Test that custom error message is used"""
        custom_msg = "Please enter a number between 1 and 100"
        rule = ValidationRule(
            ValidationType.NUMBER_RANGE,
            {"min": 1, "max": 100},
            error_message=custom_msg
        )
        
        result = rule.validate(0)
        assert not result.is_valid
        assert result.error_message == custom_msg

    def test_serialization(self):
        """Test rule serialization and deserialization"""
        rule = ValidationRule(
            ValidationType.NUMBER_RANGE,
            {"min": 1, "max": 100},
            error_message="Custom message",
            allow_blank=False
        )
        
        data = rule.to_dict()
        restored_rule = ValidationRule.from_dict(data)
        
        assert restored_rule.validation_type == rule.validation_type
        assert restored_rule.params == rule.params
        assert restored_rule.error_message == rule.error_message
        assert restored_rule.allow_blank == rule.allow_blank

    def test_equality(self):
        """Test rule equality comparison"""
        rule1 = ValidationRule(
            ValidationType.NUMBER_RANGE,
            {"min": 1, "max": 100}
        )
        rule2 = ValidationRule(
            ValidationType.NUMBER_RANGE,
            {"min": 1, "max": 100}
        )
        rule3 = ValidationRule(
            ValidationType.NUMBER_RANGE,
            {"min": 0, "max": 100}
        )
        
        assert rule1 == rule2
        assert rule1 != rule3


class TestCellValidations:
    """Unit tests for CellValidations"""

    def setup_method(self, method):
        """Create CellValidations instance"""
        self.validations = CellValidations()

    def test_append(self):
        """Test appending validations"""
        selection = Selection([], [], [], [], [(0, 0)])
        rule = ValidationRule(ValidationType.NUMBER_RANGE, {"min": 0, "max": 10})
        validation = CellValidation(selection, 0, rule)
        
        self.validations.append(validation)
        
        assert len(self.validations) == 1

    def test_append_invalid_type(self):
        """Test that appending non-CellValidation raises TypeError"""
        with pytest.raises(TypeError):
            self.validations.append("not a validation")

    def test_get_rule(self):
        """Test getting validation rule for a cell"""
        selection = Selection([], [], [], [], [(0, 0), (1, 1)])
        rule = ValidationRule(ValidationType.NUMBER_RANGE, {"min": 0, "max": 10})
        validation = CellValidation(selection, 0, rule)
        
        self.validations.append(validation)
        
        # Cell in selection
        assert self.validations.get_rule((0, 0, 0)) == rule
        assert self.validations.get_rule((1, 1, 0)) == rule
        
        # Cell not in selection
        assert self.validations.get_rule((2, 2, 0)) is None
        
        # Wrong table
        assert self.validations.get_rule((0, 0, 1)) is None

    def test_get_rule_with_block_selection(self):
        """Test getting validation rule for a block selection"""
        selection = Selection([(0, 0)], [(2, 2)], [], [], [])
        rule = ValidationRule(ValidationType.NUMBER_RANGE, {"min": 0, "max": 10})
        validation = CellValidation(selection, 0, rule)
        
        self.validations.append(validation)
        
        # Cells in block
        assert self.validations.get_rule((0, 0, 0)) == rule
        assert self.validations.get_rule((1, 1, 0)) == rule
        assert self.validations.get_rule((2, 2, 0)) == rule
        
        # Cell outside block
        assert self.validations.get_rule((3, 3, 0)) is None

    def test_validate_cell(self):
        """Test validating a cell value"""
        selection = Selection([], [], [], [], [(0, 0)])
        rule = ValidationRule(ValidationType.NUMBER_RANGE, {"min": 0, "max": 10})
        validation = CellValidation(selection, 0, rule)
        
        self.validations.append(validation)
        
        # Valid value
        result = self.validations.validate_cell((0, 0, 0), 5)
        assert result.is_valid
        
        # Invalid value
        result = self.validations.validate_cell((0, 0, 0), 15)
        assert not result.is_valid
        
        # Cell without validation
        result = self.validations.validate_cell((1, 1, 0), 15)
        assert result.is_valid  # No rule = always valid

    def test_remove_for_selection(self):
        """Test removing validations for a selection"""
        selection = Selection([], [], [], [], [(0, 0)])
        rule = ValidationRule(ValidationType.NUMBER_RANGE, {"min": 0, "max": 10})
        validation = CellValidation(selection, 0, rule)
        
        self.validations.append(validation)
        assert len(self.validations) == 1
        
        self.validations.remove_for_selection(selection, 0)
        assert len(self.validations) == 0

    def test_for_table(self):
        """Test getting validations for a specific table"""
        selection1 = Selection([], [], [], [], [(0, 0)])
        selection2 = Selection([], [], [], [], [(1, 1)])
        rule = ValidationRule(ValidationType.NUMBER_RANGE, {"min": 0, "max": 10})
        
        self.validations.append(CellValidation(selection1, 0, rule))
        self.validations.append(CellValidation(selection2, 1, rule))
        
        table0_validations = self.validations.for_table(0)
        assert len(table0_validations) == 1
        
        table1_validations = self.validations.for_table(1)
        assert len(table1_validations) == 1
        
        table2_validations = self.validations.for_table(2)
        assert len(table2_validations) == 0

    def test_cache_cleared_on_append(self):
        """Test that cache is cleared when appending"""
        selection = Selection([], [], [], [], [(0, 0)])
        rule = ValidationRule(ValidationType.NUMBER_RANGE, {"min": 0, "max": 10})
        
        # Prime the cache
        self.validations.get_rule((0, 0, 0))
        
        # Append should clear cache
        validation = CellValidation(selection, 0, rule)
        self.validations.append(validation)
        
        # Should get the new rule, not cached None
        assert self.validations.get_rule((0, 0, 0)) == rule

    def test_overlapping_validations(self):
        """Test that later validations take precedence"""
        selection1 = Selection([(0, 0)], [(2, 2)], [], [], [])
        selection2 = Selection([], [], [], [], [(1, 1)])
        
        rule1 = ValidationRule(ValidationType.NUMBER_RANGE, {"min": 0, "max": 10})
        rule2 = ValidationRule(ValidationType.NUMBER_RANGE, {"min": 0, "max": 100})
        
        self.validations.append(CellValidation(selection1, 0, rule1))
        self.validations.append(CellValidation(selection2, 0, rule2))
        
        # (0, 0) only matches first rule
        assert self.validations.get_rule((0, 0, 0)) == rule1
        
        # (1, 1) matches both, last one wins
        assert self.validations.get_rule((1, 1, 0)) == rule2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
