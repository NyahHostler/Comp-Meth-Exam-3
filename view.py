# view.py
# ChatGPT helped me write this code

#region Imports
from PyQt5.QtWidgets import (
    QWidget, QLineEdit, QLabel, QPushButton,
    QHBoxLayout, QGridLayout, QGroupBox
)
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
#endregion


#region View class
class TakeoffView(QWidget):
    """
    Graphical user interface for exploring takeoff distance (STO).

    This class defines the main application window, including:
      - Input fields for aircraft weight and engine thrust
      - A calculate button to trigger computations
      - An embedded matplotlib plot for STO vs thrust visualization
    """

    def __init__(self, parent=None):
        """
        Construct the view and initialize all UI components.

        Parameters
        ----------
        parent : QWidget or None
            Optional parent widget.
        """
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        """
        Assemble and configure all GUI elements and layout structure.
        """
        self.setWindowTitle("Takeoff Distance (STO) Explorer")

        # User input widgets
        self.weight_edit = QLineEdit()
        self.thrust_edit = QLineEdit()
        self.calc_button = QPushButton("Calculate")

        # Input labels
        weight_label = QLabel("Weight (lb):")
        thrust_label = QLabel("Thrust (lbf):")

        # Input layout configuration
        input_layout = QGridLayout()
        input_layout.addWidget(weight_label, 0, 0)
        input_layout.addWidget(self.weight_edit, 0, 1)
        input_layout.addWidget(thrust_label, 1, 0)
        input_layout.addWidget(self.thrust_edit, 1, 1)
        input_layout.addWidget(self.calc_button, 2, 0, 1, 2)

        input_group = QGroupBox("Inputs")
        input_group.setLayout(input_layout)

        # Plot area setup (matplotlib embedded canvas)
        self.figure = Figure(figsize=(5, 4))
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_xlabel("Thrust (lbf)")
        self.ax.set_ylabel("Takeoff Distance STO (ft)")
        self.ax.grid(True)

        # Main layout (inputs on left, plot on right)
        main_layout = QHBoxLayout()
        main_layout.addWidget(input_group)
        main_layout.addWidget(self.canvas)

        self.setLayout(main_layout)
#endregion