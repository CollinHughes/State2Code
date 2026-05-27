import math
from itertools import product
from PyQt6.QtGui import QBrush, QPen
from PyQt6.QtCore import Qt, QLineF
from PyQt6.QtWidgets import QGraphicsItem
from PyQt6.QtGui import QPolygonF, QPainter
from PyQt6.QtCore import QPointF, QRectF
from state2equation import generate_equations

import sys

from PyQt6.QtWidgets import (
    QApplication,
    QGraphicsEllipseItem,
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QLineEdit,
    QTextEdit,
    QListWidget,
    QTableWidget,
    QListWidgetItem,
    QTableWidgetItem,
    QHeaderView,
    QComboBox,
    QGraphicsLineItem
)

from PyQt6.QtCore import Qt

from PyQt6.QtGui import QBrush


# ---------------------------------
# Backend State Object
# ---------------------------------

class State:
    def __init__(self, ID, name, description=""):
        self.name = name
        self.id = ID
        self.description = description
        self.transitions = []

class Transition:

    def __init__(
        self,
        trigger=None,
        equals=1,
        target=None
    ):

        self.trigger = trigger
        self.equals = equals
        self.target = target


class StateMachine:
    def __init__(self):
        self.states = []
        self.inputs = []

class InputSignal:
    def __init__(self, ID, name):
        self.id = ID
        self.name = name

class TransitionLine(QGraphicsItem):

    def __init__(
        self,
        start_node,
        end_node,
        transition
    ):

        super().__init__()

        self.start_node = start_node
        self.end_node = end_node
        self.transition = transition

        self.arrow_size = 12

        self.line = QLineF()

        self.label = QGraphicsTextItem(self)

        self.update_position()

    # ---------------------------------
    # Required Bounding Rectangle
    # ---------------------------------

    def boundingRect(self):

        extra = self.arrow_size + 20

        return QRectF(
            self.line.p1(),
            self.line.p2()
        ).normalized().adjusted(
            -extra,
            -extra,
            extra,
            extra
        )

    # ---------------------------------
    # Geometry Update
    # ---------------------------------

    def update_position(self):

        self.prepareGeometryChange()

        start_rect = self.start_node.sceneBoundingRect()
        end_rect = self.end_node.sceneBoundingRect()

        start_center = start_rect.center()
        end_center = end_rect.center()

        dx = end_center.x() - start_center.x()
        dy = end_center.y() - start_center.y()

        length = math.hypot(dx, dy)

        if length == 0:
            return

        ux = dx / length
        uy = dy / length

        radius = start_rect.width() / 2

        gap = 10

        x1 = start_center.x() + ux * (radius + gap)
        y1 = start_center.y() + uy * (radius + gap)

        x2 = end_center.x() - ux * (radius + gap)
        y2 = end_center.y() - uy * (radius + gap)

        self.line = QLineF(x1, y1, x2, y2)

        # -------------------------
        # Label
        # -------------------------

        trigger_name = ""

        if self.transition.trigger is not None:

            trigger_name = self.transition.trigger.name

        label_text = (
            f"{trigger_name} = "
            f"{self.transition.equals}"
        )

        self.label.setPlainText(label_text)

        mx = (x1 + x2) / 2
        my = (y1 + y2) / 2

        self.label.setPos(mx, my)

        self.update()

    # ---------------------------------
    # Paint Arrow
    # ---------------------------------

    def paint(self, painter, option, widget):

        pen = QPen(Qt.GlobalColor.black)

        pen.setWidth(2)

        painter.setPen(pen)

        # Draw line
        painter.drawLine(self.line)

        # -------------------------
        # Arrowhead
        # -------------------------

        angle = math.atan2(
            -self.line.dy(),
            self.line.dx()
        )

        arrow_p1 = self.line.p2() - QPointF(
            math.cos(angle + math.pi / 6)
            * self.arrow_size,

            -math.sin(angle + math.pi / 6)
            * self.arrow_size
        )

        arrow_p2 = self.line.p2() - QPointF(
            math.cos(angle - math.pi / 6)
            * self.arrow_size,

            -math.sin(angle - math.pi / 6)
            * self.arrow_size
        )

        arrow_head = QPolygonF()

        arrow_head.append(self.line.p2())
        arrow_head.append(arrow_p1)
        arrow_head.append(arrow_p2)

        painter.setBrush(Qt.GlobalColor.black)

        painter.drawPolygon(arrow_head)

# ---------------------------------
# GUI State Node
# ---------------------------------

class StateNode(QGraphicsEllipseItem):
    def __init__(self, x, y, size, state):
        super().__init__(0, 0, size, size)
        self.state = state
        self.setPos(x, y)
        self.setBrush(QBrush(Qt.GlobalColor.white))

        # Make draggable/selectable
        self.setFlag(QGraphicsEllipseItem.GraphicsItemFlag.ItemIsMovable)
        self.setFlag(QGraphicsEllipseItem.GraphicsItemFlag.ItemIsSelectable)

        # Add text label
        self.text = QGraphicsTextItem(state.name, self)
        rect = self.text.boundingRect()

        self.text.setPos(
            (size - rect.width()) / 2,
            (size - rect.height()) / 2
        )
        self.setFlag(
            QGraphicsEllipseItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
    def itemChange(self, change, value):

        if change == QGraphicsEllipseItem.GraphicsItemChange.ItemPositionChange:

            scene = self.scene()

            if scene is not None:

                for item in scene.items():

                    if isinstance(item, TransitionLine):

                        item.update_position()

        return super().itemChange(change, value)


# ---------------------------------
# Main Window
# ---------------------------------

class MainWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "FSM to PLC"
        )

        self.resize(1200, 800)

        self.nodes = []

        self.state_count = 0

        main_widget = QWidget()
        self.transition_lines = []

        self.setCentralWidget(main_widget)

        self.current_node = None

        layout = QHBoxLayout()

        main_widget.setLayout(layout)

        self.scene = QGraphicsScene()

        self.scene.selectionChanged.connect(
            self.update_selection_info
        )

        self.view = QGraphicsView(self.scene)

        layout.addWidget(self.view, 3)

        side_panel = QWidget()

        side_layout = QVBoxLayout()

        side_panel.setLayout(side_layout)

        layout.addWidget(side_panel, 1)

        self.machine = StateMachine()
        self.state_to_node = {}

        # ---------------------------------
        # TOP HALF (Selection Details)
        # ---------------------------------

        side_layout.addWidget(
            QLabel("State Name")
        )

        self.name_edit = QLineEdit()

        side_layout.addWidget(
            self.name_edit
        )


        side_layout.addWidget(
            QLabel("Description")
        )

        self.description_edit = QTextEdit()

        side_layout.addWidget(
            self.description_edit
        )
        self.name_edit.setEnabled(False)

        self.description_edit.setEnabled(False)

        # ---------------------------------
        # TRANSITIONS SECTION
        # ---------------------------------

        side_layout.addWidget(
            QLabel("Transitions")
        )

        self.transition_table = QTableWidget()

        self.transition_table.setColumnCount(3)

        self.transition_table.setHorizontalHeaderLabels(
            ["Input", "Equals", "Target"]
        )

        self.transition_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        side_layout.addWidget(
            self.transition_table
        )

        self.add_transition_button = QPushButton(
            "Add Transition"
        )

        side_layout.addWidget(
            self.add_transition_button
        )

        self.remove_transition_button = QPushButton(
            "Remove Transition"
        )

        side_layout.addWidget(
            self.remove_transition_button
        )

        self.add_transition_button.clicked.connect(
            self.add_transition
        )

        self.remove_transition_button.clicked.connect(
            self.remove_selected_transition
        )

        # ---------------------------------
        # INPUTS SECTION
        # ---------------------------------

        side_layout.addWidget(
            QLabel("Inputs")
        )

        self.input_list = QListWidget()

        side_layout.addWidget(
            self.input_list
        )

        self.input_name_edit = QLineEdit()

        side_layout.addWidget(
            self.input_name_edit
        )

        self.add_input_button = QPushButton(
            "Add Input"
        )

        side_layout.addWidget(
            self.add_input_button
        )

        self.remove_input_button = QPushButton(
            "Remove Input"
        )

        side_layout.addWidget(
            self.remove_input_button
        )

        self.add_input_button.clicked.connect(
            self.add_input
        )

        self.remove_input_button.clicked.connect(
            self.remove_selected_input
        )

        self.input_list.itemSelectionChanged.connect(
            self.update_input_selection
        )

        self.input_name_edit.textChanged.connect(
            self.rename_selected_input
        )
        self.current_input = None

        # Spacer pushes controls downward
        side_layout.addStretch()

        self.name_edit.textChanged.connect(
            self.update_state_name
        )

        self.description_edit.textChanged.connect(
            self.update_state_description
        )
        # ---------------------------------
        # BOTTOM HALF (Controls)
        # ---------------------------------

        self.add_state_button = QPushButton(
            "Add State"
        )

        side_layout.addWidget(
            self.add_state_button
        )

        self.add_state_button.clicked.connect(
            self.add_state
        )

        self.remove_state_button = QPushButton(
            "Remove State"
        )

        side_layout.addWidget(
            self.remove_state_button
        )

        self.remove_state_button.clicked.connect(
            self.remove_selected_state
        )

        self.generate_equations_button = QPushButton(
            "Generate Equations"
        )

        side_layout.addWidget(
            self.generate_equations_button
        )

        self.generate_equations_button.clicked.connect(
            self.generate_equations_output
        )
    def add_state(self):

        # -------------------------
        # Create Backend State
        # -------------------------

        state_name = f"S{self.state_count}"

        new_state = State(
            self.state_count,
            state_name
        )

        self.machine.states.append(new_state)

        self.state_count += 1

        # -------------------------
        # Create GUI Node
        # -------------------------

        x = 100 + (self.state_count * 30)

        y = 100 + (self.state_count * 30)
        self.node_size = 80
        node = StateNode(
            x,
            y,
            self.node_size,
            new_state
        )

        # -------------------------
        # Add Node To Scene
        # -------------------------

        self.scene.addItem(node)
        self.nodes.append(node)
        self.state_to_node[new_state] = node
        if self.current_node is not None:

            self.refresh_transition_table()


    def update_selection_info(self):

        selected_items = self.scene.selectedItems()

        if len(selected_items) == 0:

            self.current_node = None

            self.name_edit.setEnabled(False)
            self.description_edit.setEnabled(False)

            self.name_edit.setText("")
            self.description_edit.setText("")

            return

        node = selected_items[0]

        self.current_node = node

        state = node.state

        self.name_edit.setEnabled(True)
        self.description_edit.setEnabled(True)

        self.name_edit.blockSignals(True)
        self.description_edit.blockSignals(True)

        self.name_edit.setText(state.name)
        self.description_edit.setText(state.description)

        self.name_edit.blockSignals(False)
        self.description_edit.blockSignals(False)

        self.refresh_transition_table()

    def update_state_name(self):

        if self.current_node is None:

            return

        new_name = self.name_edit.text().strip()

        # Prevent empty names
        if new_name == "":

            return

        # Check duplicates
        if self.state_name_exists(
            new_name,
            exclude_node=self.current_node
        ):

            # Restore original name
            self.name_edit.blockSignals(True)

            self.name_edit.setText(
                self.current_node.state.name
            )

            self.name_edit.blockSignals(False)

            return

        # Update backend
        self.current_node.state.name = new_name

        # Update visible node text
        self.current_node.text.setPlainText(
            new_name
        )
        self.current_node.text.setPlainText(
            new_name
        )

        rect = self.current_node.text.boundingRect()

        self.current_node.text.setPos(
            (80 - rect.width()) / 2,
            (80 - rect.height()) / 2
        )

    def update_state_description(self):

        if self.current_node is None:

            return

        new_description = (
            self.description_edit.toPlainText()
        )

        self.current_node.state.description = (
            new_description
        )



    def state_name_exists(self, name, exclude_node=None):

        for state in self.machine.states:

            # Skip current node if editing itself
            if (
                exclude_node is not None and
                state == exclude_node.state
            ):

                continue

            if state.name == name:

                return True

        return False

    def remove_selected_state(self):

        # -------------------------
        # No Selection
        # -------------------------

        if self.current_node is None:

            return

        node = self.current_node

        state = node.state

        # -------------------------
        # Remove Backend State
        # -------------------------

        if state in self.machine.states:

            self.machine.states.remove(state)

        # -------------------------
        # Remove GUI Node
        # -------------------------

        if node in self.nodes:

            self.nodes.remove(node)

        self.scene.removeItem(node)

        # -------------------------
        # Clear Selection
        # -------------------------

        self.current_node = None

        self.name_edit.setText("")

        self.description_edit.setText("")

        self.name_edit.setEnabled(False)

        self.description_edit.setEnabled(False)
        del self.state_to_node[state]
        self.refresh_transition_lines()

    def add_input(self):

        input_number = len(self.machine.inputs)

        input_name = f"I{input_number}"

        # Prevent duplicates
        while self.input_name_exists(input_name):

            input_number += 1

            input_name = f"I{input_number}"

        new_input = InputSignal(
            input_number,
            input_name
        )

        self.machine.inputs.append(new_input)

        self.refresh_input_list()

        if self.current_node is not None:

            self.refresh_transition_table()

    def remove_selected_input(self):

        if self.current_input is None:

            return

        if self.current_input in self.machine.inputs:

            self.machine.inputs.remove(
                self.current_input
            )

        self.current_input = None

        self.refresh_input_list()

        self.input_name_edit.setText("")
        if self.current_node is not None:

            self.refresh_transition_table()

    def refresh_input_list(self):

        self.input_list.blockSignals(True)

        self.input_list.clear()

        for input_signal in self.machine.inputs:

            item = QListWidgetItem(
                input_signal.name
            )

            self.input_list.addItem(item)

        self.input_list.blockSignals(False)

    def update_input_selection(self):

        selected_items = self.input_list.selectedItems()

        if len(selected_items) == 0:

            self.current_input = None

            self.input_name_edit.setText("")

            self.transition_table.setRowCount(0)

            return

        selected_name = selected_items[0].text()

        for input_signal in self.machine.inputs:

            if input_signal.name == selected_name:

                self.current_input = input_signal

                self.input_name_edit.blockSignals(True)

                self.input_name_edit.setText(
                    input_signal.name
                )

                self.input_name_edit.blockSignals(False)

                return

    def rename_selected_input(self):

        if self.current_input is None:

            return

        new_name = self.input_name_edit.text().strip()

        if new_name == "":

            return

        if self.input_name_exists(
            new_name,
            exclude_input=self.current_input
        ):

            self.input_name_edit.blockSignals(True)

            self.input_name_edit.setText(
                self.current_input.name
            )

            self.input_name_edit.blockSignals(False)

            return

        self.current_input.name = new_name

        self.refresh_input_list()

        if self.current_node is not None:

            self.refresh_transition_table()

    def input_name_exists(
        self,
        name,
        exclude_input=None
    ):

        for input_signal in self.machine.inputs:

            if (
                exclude_input is not None and
                input_signal == exclude_input
            ):

                continue

            if input_signal.name == name:

                return True

        return False

    def add_transition(self):

        if self.current_node is None:

            return

        state = self.current_node.state

        # Need at least one input
        if len(self.machine.inputs) == 0:

            return

        # -------------------------
        # Choose default target
        # -------------------------

        target_state = state

        for machine_state in self.machine.states:

            if machine_state != state:

                target_state = machine_state
                break

        # -------------------------
        # Create transition
        # -------------------------

        transition = Transition(
            trigger=self.machine.inputs[0],
            equals=1,
            target=target_state
        )

        state.transitions.append(transition)

        # -------------------------
        # Refresh GUI
        # -------------------------

        self.refresh_transition_table()
        self.refresh_transition_lines()

    def remove_selected_transition(self):

        if self.current_node is None:

            return

        selected_row = self.transition_table.currentRow()

        if selected_row < 0:

            return

        state = self.current_node.state

        if selected_row >= len(state.transitions):

            return

        del state.transitions[selected_row]

        self.refresh_transition_table()

        self.refresh_transition_lines()

    def refresh_transition_table(self):

        self.transition_table.blockSignals(True)

        self.transition_table.setRowCount(0)

        if self.current_node is None:

            self.transition_table.blockSignals(False)

            return

        state = self.current_node.state

        for row, transition in enumerate(state.transitions):

            self.transition_table.insertRow(row)

            # -------------------------
            # Input
            # -------------------------

            input_combo = QComboBox()

            for input_signal in self.machine.inputs:

                input_combo.addItem(input_signal.name)

            # Set currently selected input
            if transition.trigger is not None:

                input_combo.setCurrentText(
                    transition.trigger.name
                )

            self.transition_table.setCellWidget(
                row,
                0,
                input_combo
            )
            input_combo.currentIndexChanged.connect(
                lambda _, t=transition, c=input_combo:
                self.update_transition_input(t, c)
            )

            input_combo.currentIndexChanged.connect(
                lambda _, t=transition, c=input_combo:
                self.update_transition_input(t, c)
            )

            # -------------------------
            # Equals
            # -------------------------

            equals_combo = QComboBox()

            equals_combo.addItems(["0", "1"])

            equals_combo.setCurrentText(
                str(transition.equals)
            )

            self.transition_table.setCellWidget(
                row,
                1,
                equals_combo
            )

            equals_combo.currentIndexChanged.connect(
                lambda _, t=transition, c=equals_combo:
                self.update_transition_equals(t, c)
            )

            # -------------------------
            # Target
            # -------------------------

            target_combo = QComboBox()

            for machine_state in self.machine.states:

                target_combo.addItem(
                    machine_state.name
                )

            # Set current target
            if transition.target is not None:

                target_combo.setCurrentText(
                    transition.target.name
                )

            self.transition_table.setCellWidget(
                row,
                2,
                target_combo
            )
            target_combo.currentIndexChanged.connect(
                lambda _, t=transition, c=target_combo:
                self.update_transition_target(t, c)
            )
            target_combo.currentIndexChanged.connect(
                lambda _, t=transition, c=target_combo:
                self.update_transition_target(t, c)
            )

        self.transition_table.blockSignals(False)

    def refresh_transition_lines(self):

        # Remove old lines
        for line in self.transition_lines:

            self.scene.removeItem(line)

        self.transition_lines.clear()

        # Rebuild all lines
        for state in self.machine.states:

            for transition in state.transitions:

                if transition.target is None:

                    continue

                start_node = self.state_to_node[state]

                end_node = self.state_to_node[
                    transition.target
                ]

                line = TransitionLine(
                    start_node,
                    end_node,
                    transition
                )

                self.scene.addItem(line)
                line.setZValue(-1)
                self.transition_lines.append(line)



    def update_transition_input(self, transition, combo):

        selected_name = combo.currentText()

        for input_signal in self.machine.inputs:

            if input_signal.name == selected_name:

                transition.trigger = input_signal
                break

    def update_transition_equals(self, transition, combo):

        transition.equals = int(
            combo.currentText()
        )

        self.refresh_transition_lines()

    def update_transition_target(self, transition, combo):

        selected_name = combo.currentText()

        for state in self.machine.states:

            if state.name == selected_name:

                transition.target = state
                break

        self.refresh_transition_lines()

    def generate_equations_output(self):

        if len(self.machine.states) == 0:

            print("No states.")

            return

        if len(self.machine.inputs) == 0:

            print("No inputs.")

            return

        equations = generate_equations(
            self.machine.states,
            self.machine.inputs
        )

        print("\nGenerated Equations:\n")

        for name, expression in equations.items():

            print(
                f"{name} = {expression}"
            )


# ---------------------------------
# Run App
# ---------------------------------

app = QApplication(sys.argv)

window = MainWindow()

window.show()

app.exec()





#inputs = ["I0", "I1"]

#s0 = State("S0", "off & button not pressed")
#s1 = State("S1", "on & button pressed")
#s2 = State("S2", "on & button not pressed")
#s3 = State("S3", "off & button pressed")
#s4 = State("S4", "Not Used")


#s0.transitions.append(Transition(inputs[0], 1, s1))
#s0.transitions.append(Transition(inputs[1], 1, s3))
#s1.transitions.append(Transition(inputs[0], 0, s2))
#s2.transitions.append(Transition(inputs[0], 1, s3))
#s3.transitions.append(Transition(inputs[0], 0, s0))

#states = [s0, s1, s2, s3]