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
Data validation dialog for pyspread.

Provides a dialog for creating and managing cell validation rules.

**Provides**

 * :class:`ValidationDialog`: Main dialog for managing validation rules
 * :class:`ValidationRuleEditor`: Widget for editing a single validation rule

"""

from typing import Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QGroupBox,
    QLabel, QLineEdit, QComboBox, QCheckBox, QSpinBox, QDoubleSpinBox,
    QPlainTextEdit, QDialogButtonBox, QWidget, QStackedWidget,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QAbstractItemView
)

try:
    from pyspread.validation import (
        ValidationRule, ValidationRuleType, CellValidation
    )
    from pyspread.lib.selection import Selection
except ImportError:
    from validation import (
        ValidationRule, ValidationRuleType, CellValidation
    )
    from lib.selection import Selection


class ValidationRuleEditor(QWidget):
    """Widget for editing validation rule parameters"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Rule type selector
        type_layout = QFormLayout()
        self.rule_type_combo = QComboBox()
        self.rule_type_combo.addItem("No validation", ValidationRuleType.NONE.value)
        self.rule_type_combo.addItem("Number range", ValidationRuleType.NUMBER_RANGE.value)
        self.rule_type_combo.addItem("Integer only", ValidationRuleType.INTEGER_ONLY.value)
        self.rule_type_combo.addItem("Decimal places", ValidationRuleType.DECIMAL_PLACES.value)
        self.rule_type_combo.addItem("Text length", ValidationRuleType.TEXT_LENGTH.value)
        self.rule_type_combo.addItem("Pattern (regex)", ValidationRuleType.REGEX_PATTERN.value)
        self.rule_type_combo.addItem("List of values", ValidationRuleType.LIST_VALUES.value)
        self.rule_type_combo.addItem("Custom formula", ValidationRuleType.CUSTOM_FORMULA.value)
        self.rule_type_combo.addItem("Date range", ValidationRuleType.DATE_RANGE.value)
        self.rule_type_combo.addItem("Not empty", ValidationRuleType.NOT_EMPTY.value)
        self.rule_type_combo.currentIndexChanged.connect(self._on_rule_type_changed)
        type_layout.addRow("Rule type:", self.rule_type_combo)
        layout.addLayout(type_layout)
        
        # Stacked widget for rule-specific parameters
        self.params_stack = QStackedWidget()
        layout.addWidget(self.params_stack)
        
        # Create parameter pages for each rule type
        self._create_none_page()
        self._create_number_range_page()
        self._create_integer_page()
        self._create_decimal_places_page()
        self._create_text_length_page()
        self._create_regex_page()
        self._create_list_values_page()
        self._create_custom_formula_page()
        self._create_date_range_page()
        self._create_not_empty_page()
        
        # Common options
        common_group = QGroupBox("Common Options")
        common_layout = QFormLayout()
        
        self.allow_empty_check = QCheckBox()
        self.allow_empty_check.setChecked(True)
        common_layout.addRow("Allow empty cells:", self.allow_empty_check)
        
        self.error_message_edit = QLineEdit()
        self.error_message_edit.setPlaceholderText("Leave empty for default message")
        common_layout.addRow("Custom error message:", self.error_message_edit)
        
        common_group.setLayout(common_layout)
        layout.addWidget(common_group)
        
        layout.addStretch()
    
    def _create_none_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("No validation will be applied to selected cells."))
        layout.addStretch()
        self.params_stack.addWidget(page)
    
    def _create_number_range_page(self):
        page = QWidget()
        layout = QFormLayout(page)
        
        self.number_min = QDoubleSpinBox()
        self.number_min.setRange(-1e15, 1e15)
        self.number_min.setSpecialValueText("No minimum")
        self.number_min.setValue(self.number_min.minimum())
        self.number_min.setDecimals(4)
        layout.addRow("Minimum value:", self.number_min)
        
        self.number_max = QDoubleSpinBox()
        self.number_max.setRange(-1e15, 1e15)
        self.number_max.setSpecialValueText("No maximum")
        self.number_max.setValue(self.number_max.maximum())
        self.number_max.setDecimals(4)
        layout.addRow("Maximum value:", self.number_max)
        
        self.params_stack.addWidget(page)
    
    def _create_integer_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("Value must be a whole number (integer)."))
        layout.addStretch()
        self.params_stack.addWidget(page)
    
    def _create_decimal_places_page(self):
        page = QWidget()
        layout = QFormLayout(page)
        
        self.max_decimals = QSpinBox()
        self.max_decimals.setRange(0, 15)
        self.max_decimals.setValue(2)
        layout.addRow("Maximum decimal places:", self.max_decimals)
        
        self.params_stack.addWidget(page)
    
    def _create_text_length_page(self):
        page = QWidget()
        layout = QFormLayout(page)
        
        self.text_min_length = QSpinBox()
        self.text_min_length.setRange(0, 100000)
        self.text_min_length.setValue(0)
        layout.addRow("Minimum length:", self.text_min_length)
        
        self.text_max_length = QSpinBox()
        self.text_max_length.setRange(0, 100000)
        self.text_max_length.setSpecialValueText("No maximum")
        self.text_max_length.setValue(0)
        layout.addRow("Maximum length:", self.text_max_length)
        
        self.params_stack.addWidget(page)
    
    def _create_regex_page(self):
        page = QWidget()
        layout = QFormLayout(page)
        
        self.regex_pattern = QLineEdit()
        self.regex_pattern.setPlaceholderText("e.g., ^[A-Z]{2}\\d{4}$")
        layout.addRow("Pattern:", self.regex_pattern)
        
        hint = QLabel("Use Python regular expression syntax.")
        hint.setStyleSheet("color: gray; font-size: 10px;")
        layout.addRow("", hint)
        
        self.params_stack.addWidget(page)
    
    def _create_list_values_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        
        layout.addWidget(QLabel("Allowed values (one per line):"))
        
        self.list_values_edit = QPlainTextEdit()
        self.list_values_edit.setMaximumHeight(100)
        layout.addWidget(self.list_values_edit)
        
        self.list_case_sensitive = QCheckBox("Case sensitive")
        self.list_case_sensitive.setChecked(True)
        layout.addWidget(self.list_case_sensitive)
        
        layout.addStretch()
        self.params_stack.addWidget(page)
    
    def _create_custom_formula_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        
        layout.addWidget(QLabel("Python expression (must evaluate to True/False):"))
        
        self.custom_formula_edit = QPlainTextEdit()
        self.custom_formula_edit.setMaximumHeight(80)
        self.custom_formula_edit.setPlaceholderText(
            "e.g., V > 0 and V < 100\n"
            "Available: V (value), row, col, table, S (grid)"
        )
        layout.addWidget(self.custom_formula_edit)
        
        hint = QLabel("V or value = cell value, S = grid access")
        hint.setStyleSheet("color: gray; font-size: 10px;")
        layout.addWidget(hint)
        
        layout.addStretch()
        self.params_stack.addWidget(page)
    
    def _create_date_range_page(self):
        page = QWidget()
        layout = QFormLayout(page)
        
        self.date_format = QLineEdit()
        self.date_format.setText("%Y-%m-%d")
        layout.addRow("Date format:", self.date_format)
        
        self.date_min = QLineEdit()
        self.date_min.setPlaceholderText("YYYY-MM-DD (leave empty for no minimum)")
        layout.addRow("Minimum date:", self.date_min)
        
        self.date_max = QLineEdit()
        self.date_max.setPlaceholderText("YYYY-MM-DD (leave empty for no maximum)")
        layout.addRow("Maximum date:", self.date_max)
        
        self.params_stack.addWidget(page)
    
    def _create_not_empty_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("Cell must contain a value (cannot be empty)."))
        layout.addStretch()
        self.params_stack.addWidget(page)
    
    def _on_rule_type_changed(self, index: int):
        self.params_stack.setCurrentIndex(index)
        
        # Disable allow_empty for NOT_EMPTY rule type
        rule_type = self.rule_type_combo.currentData()
        if rule_type == ValidationRuleType.NOT_EMPTY.value:
            self.allow_empty_check.setChecked(False)
            self.allow_empty_check.setEnabled(False)
        else:
            self.allow_empty_check.setEnabled(True)
    
    def get_rule(self) -> ValidationRule:
        """Get the validation rule from current settings"""
        rule_type_str = self.rule_type_combo.currentData()
        rule_type = ValidationRuleType(rule_type_str)
        parameters = {}
        
        if rule_type == ValidationRuleType.NUMBER_RANGE:
            if self.number_min.value() != self.number_min.minimum():
                parameters["min"] = self.number_min.value()
            if self.number_max.value() != self.number_max.maximum():
                parameters["max"] = self.number_max.value()
        
        elif rule_type == ValidationRuleType.DECIMAL_PLACES:
            parameters["max_decimals"] = self.max_decimals.value()
        
        elif rule_type == ValidationRuleType.TEXT_LENGTH:
            parameters["min_length"] = self.text_min_length.value()
            if self.text_max_length.value() > 0:
                parameters["max_length"] = self.text_max_length.value()
        
        elif rule_type == ValidationRuleType.REGEX_PATTERN:
            parameters["pattern"] = self.regex_pattern.text()
        
        elif rule_type == ValidationRuleType.LIST_VALUES:
            values = [v.strip() for v in self.list_values_edit.toPlainText().split('\n') 
                      if v.strip()]
            parameters["values"] = values
            parameters["case_sensitive"] = self.list_case_sensitive.isChecked()
        
        elif rule_type == ValidationRuleType.CUSTOM_FORMULA:
            parameters["formula"] = self.custom_formula_edit.toPlainText()
        
        elif rule_type == ValidationRuleType.DATE_RANGE:
            parameters["format"] = self.date_format.text() or "%Y-%m-%d"
            if self.date_min.text().strip():
                parameters["min_date"] = self.date_min.text().strip()
            if self.date_max.text().strip():
                parameters["max_date"] = self.date_max.text().strip()
        
        error_msg = self.error_message_edit.text().strip() or None
        allow_empty = self.allow_empty_check.isChecked()
        
        return ValidationRule(
            rule_type=rule_type,
            parameters=parameters,
            error_message=error_msg,
            allow_empty=allow_empty
        )
    
    def set_rule(self, rule: ValidationRule):
        """Set the editor to display a validation rule"""
        # Find and select the rule type
        for i in range(self.rule_type_combo.count()):
            if self.rule_type_combo.itemData(i) == rule.rule_type.value:
                self.rule_type_combo.setCurrentIndex(i)
                break
        
        params = rule.parameters
        
        if rule.rule_type == ValidationRuleType.NUMBER_RANGE:
            if "min" in params:
                self.number_min.setValue(params["min"])
            else:
                self.number_min.setValue(self.number_min.minimum())
            if "max" in params:
                self.number_max.setValue(params["max"])
            else:
                self.number_max.setValue(self.number_max.maximum())
        
        elif rule.rule_type == ValidationRuleType.DECIMAL_PLACES:
            self.max_decimals.setValue(params.get("max_decimals", 2))
        
        elif rule.rule_type == ValidationRuleType.TEXT_LENGTH:
            self.text_min_length.setValue(params.get("min_length", 0))
            self.text_max_length.setValue(params.get("max_length", 0))
        
        elif rule.rule_type == ValidationRuleType.REGEX_PATTERN:
            self.regex_pattern.setText(params.get("pattern", ""))
        
        elif rule.rule_type == ValidationRuleType.LIST_VALUES:
            values = params.get("values", [])
            self.list_values_edit.setPlainText('\n'.join(values))
            self.list_case_sensitive.setChecked(params.get("case_sensitive", True))
        
        elif rule.rule_type == ValidationRuleType.CUSTOM_FORMULA:
            self.custom_formula_edit.setPlainText(params.get("formula", ""))
        
        elif rule.rule_type == ValidationRuleType.DATE_RANGE:
            self.date_format.setText(params.get("format", "%Y-%m-%d"))
            self.date_min.setText(params.get("min_date", ""))
            self.date_max.setText(params.get("max_date", ""))
        
        self.allow_empty_check.setChecked(rule.allow_empty)
        self.error_message_edit.setText(rule.custom_error_message or "")
    
    def clear(self):
        """Reset editor to default state"""
        self.rule_type_combo.setCurrentIndex(0)
        self.number_min.setValue(self.number_min.minimum())
        self.number_max.setValue(self.number_max.maximum())
        self.max_decimals.setValue(2)
        self.text_min_length.setValue(0)
        self.text_max_length.setValue(0)
        self.regex_pattern.clear()
        self.list_values_edit.clear()
        self.list_case_sensitive.setChecked(True)
        self.custom_formula_edit.clear()
        self.date_format.setText("%Y-%m-%d")
        self.date_min.clear()
        self.date_max.clear()
        self.allow_empty_check.setChecked(True)
        self.error_message_edit.clear()


class ValidationDialog(QDialog):
    """Dialog for managing cell validation rules"""
    
    def __init__(self, parent, grid, selection: Selection, table: int):
        """
        :param parent: Parent widget (main window)
        :param grid: The main grid
        :param selection: Current cell selection
        :param table: Current table index
        """
        super().__init__(parent)
        
        self.grid = grid
        self.selection = selection
        self.table = table
        self.cell_validation = grid.model.code_array.dict_grid.cell_validation
        
        self.setWindowTitle("Data Validation")
        self.setMinimumSize(500, 400)
        
        self._setup_ui()
        self._load_existing_rule()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Selection info
        selection_label = QLabel(self._get_selection_description())
        selection_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(selection_label)
        
        # Rule editor
        self.rule_editor = ValidationRuleEditor()
        layout.addWidget(self.rule_editor)
        
        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel |
            QDialogButtonBox.StandardButton.Apply
        )
        
        clear_btn = QPushButton("Clear Validation")
        button_box.addButton(clear_btn, QDialogButtonBox.ButtonRole.ResetRole)
        clear_btn.clicked.connect(self._on_clear)
        
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        button_box.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(
            self._on_apply)
        
        layout.addWidget(button_box)
    
    def _get_selection_description(self) -> str:
        """Get description of current selection"""
        if self.selection.cells and len(self.selection.cells) == 1:
            row, col = self.selection.cells[0]
            return f"Validation for cell ({row}, {col}) on table {self.table}"
        
        # Get bounding box
        shape = self.grid.model.shape
        (top, left), (bottom, right) = self.selection.get_grid_bbox(shape)
        
        if top == bottom and left == right:
            return f"Validation for cell ({top}, {left}) on table {self.table}"
        
        return f"Validation for cells ({top},{left}) to ({bottom},{right}) on table {self.table}"
    
    def _load_existing_rule(self):
        """Load existing validation rule for the selection if any"""
        # Check if there's an existing rule for the first cell in selection
        if self.selection.cells:
            row, col = self.selection.cells[0]
        else:
            shape = self.grid.model.shape
            (top, left), _ = self.selection.get_grid_bbox(shape)
            row, col = top, left
        
        key = (row, col, self.table)
        rule = self.cell_validation.get_rule(key)
        
        if rule:
            self.rule_editor.set_rule(rule)
    
    def _on_apply(self):
        """Apply validation rule without closing dialog"""
        self._apply_rule()
    
    def _on_clear(self):
        """Clear validation for selected cells"""
        # Add a "none" rule to effectively clear validation
        none_rule = ValidationRule(rule_type=ValidationRuleType.NONE)
        self.cell_validation.add_rule(self.selection, self.table, none_rule)
        self.rule_editor.clear()
        self.grid.viewport().update()
    
    def _apply_rule(self):
        """Apply the current rule to selected cells"""
        rule = self.rule_editor.get_rule()
        self.cell_validation.add_rule(self.selection, self.table, rule)
        self.grid.viewport().update()
    
    def accept(self):
        """Apply rule and close dialog"""
        self._apply_rule()
        super().accept()


class ValidationManagerDialog(QDialog):
    """Dialog for viewing and managing all validation rules"""
    
    def __init__(self, parent, grid):
        """
        :param parent: Parent widget (main window)
        :param grid: The main grid
        """
        super().__init__(parent)
        
        self.grid = grid
        self.cell_validation = grid.model.code_array.dict_grid.cell_validation
        
        self.setWindowTitle("Manage Validation Rules")
        self.setMinimumSize(700, 400)
        
        self._setup_ui()
        self._load_rules()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Rules table
        self.rules_table = QTableWidget()
        self.rules_table.setColumnCount(4)
        self.rules_table.setHorizontalHeaderLabels([
            "Table", "Selection", "Rule Type", "Description"
        ])
        self.rules_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self.rules_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        self.rules_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)
        layout.addWidget(self.rules_table)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        delete_btn = QPushButton("Delete Selected")
        delete_btn.clicked.connect(self._on_delete)
        button_layout.addWidget(delete_btn)
        
        clear_all_btn = QPushButton("Clear All")
        clear_all_btn.clicked.connect(self._on_clear_all)
        button_layout.addWidget(clear_all_btn)
        
        button_layout.addStretch()
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
    
    def _load_rules(self):
        """Load all validation rules into the table"""
        self.rules_table.setRowCount(0)
        
        for i, entry in enumerate(self.cell_validation.get_entries()):
            if entry.rule.rule_type == ValidationRuleType.NONE:
                continue
            
            row = self.rules_table.rowCount()
            self.rules_table.insertRow(row)
            
            # Table
            self.rules_table.setItem(row, 0, 
                QTableWidgetItem(str(entry.table)))
            
            # Selection description
            sel_desc = self._describe_selection(entry.selection)
            self.rules_table.setItem(row, 1, QTableWidgetItem(sel_desc))
            
            # Rule type
            self.rules_table.setItem(row, 2, 
                QTableWidgetItem(entry.rule.rule_type.value))
            
            # Description
            self.rules_table.setItem(row, 3, 
                QTableWidgetItem(entry.rule.get_description()))
            
            # Store index for deletion
            self.rules_table.item(row, 0).setData(Qt.ItemDataRole.UserRole, i)
    
    def _describe_selection(self, selection: Selection) -> str:
        """Get human-readable selection description"""
        if selection.cells and len(selection.cells) == 1:
            row, col = selection.cells[0]
            return f"Cell ({row}, {col})"
        
        if selection.cells:
            return f"{len(selection.cells)} cells"
        
        if selection.block_tl and selection.block_br:
            top, left = selection.block_tl[0]
            bottom, right = selection.block_br[0]
            return f"({top},{left}) to ({bottom},{right})"
        
        if selection.rows:
            return f"Rows {selection.rows}"
        
        if selection.columns:
            return f"Columns {selection.columns}"
        
        return "Unknown selection"
    
    def _on_delete(self):
        """Delete selected validation rule"""
        selected = self.rules_table.selectedItems()
        if not selected:
            return
        
        row = selected[0].row()
        index = self.rules_table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        
        reply = QMessageBox.question(
            self, "Confirm Delete",
            "Are you sure you want to delete this validation rule?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.cell_validation.remove_rule(index)
            self._load_rules()
            self.grid.viewport().update()
    
    def _on_clear_all(self):
        """Clear all validation rules"""
        reply = QMessageBox.question(
            self, "Confirm Clear All",
            "Are you sure you want to remove all validation rules?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.cell_validation.clear()
            self._load_rules()
            self.grid.viewport().update()
