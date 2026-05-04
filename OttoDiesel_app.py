#region imports
from OttoDiesel_GUI import Ui_Form
from PyQt5 import uic
import sys
from PyQt5 import QtWidgets as qtw
from Otto import ottoCycleController
from Diesel import dieselCycleController
from Dual import dualCycleController
from Air import *
# these imports are necessary for drawing a matplotlib graph on my GUI
# Qt Designer does not provide a ready-made widget for this,
# so the matplotlib canvas must be created and embedded manually in code.
# ChatGPT was also used to create this code
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
#endregion


class MainWindow(qtw.QWidget, Ui_Form):
    def __init__(self):
        """Constructor for the main application window."""
        super().__init__()
        self.setupUi(self)

        # Track whether a valid cycle computation has been performed
        self.calculated = False

        # Create embedded matplotlib figure for thermodynamic cycle plots
        self.figure = Figure(figsize=(8, 8), tight_layout=True, frameon=True,
                             facecolor='none')
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.ax = self.figure.add_subplot()
        self.main_VerticalLayout.addWidget(self.canvas)

        # Connect UI elements to their corresponding callbacks
        self.rdo_Metric.toggled.connect(self.setUnits)
        self.btn_Calculate.clicked.connect(self.calcCycle)
        self.cmb_Abcissa.currentIndexChanged.connect(self.doPlot)
        self.cmb_Ordinate.currentIndexChanged.connect(self.doPlot)
        self.chk_LogAbcissa.stateChanged.connect(self.doPlot)
        self.chk_LogOrdinate.stateChanged.connect(self.doPlot)
        self.cmb_OttoDiesel.currentIndexChanged.connect(self.selectCycle)

        # Instantiate cycle controllers (Otto, Diesel, Dual)
        self.otto = ottoCycleController()
        self.diesel = dieselCycleController()
        self.dual = dualCycleController()
        self.controller = self.otto  # default selection

        # Group widgets that will be shared with controllers
        self.someWidgets = []
        self.someWidgets += [self.lbl_THigh, self.lbl_TLow, self.lbl_P0, self.lbl_V0,
                             self.lbl_CR]
        self.someWidgets += [self.le_THigh, self.le_TLow, self.le_P0, self.le_V0,
                             self.le_CR]
        self.someWidgets += [self.le_T1, self.le_T2, self.le_T3, self.le_T4]
        self.someWidgets += [self.lbl_T1Units, self.lbl_T2Units, self.lbl_T3Units,
                             self.lbl_T4Units]
        self.someWidgets += [self.le_PowerStroke, self.le_CompressionStroke,
                             self.le_HeatAdded, self.le_Efficiency]
        self.someWidgets += [self.lbl_PowerStrokeUnits,
                             self.lbl_CompressionStrokeUnits, self.lbl_HeatInUnits]
        self.someWidgets += [self.rdo_Metric, self.cmb_Abcissa, self.cmb_Ordinate]
        self.someWidgets += [self.chk_LogAbcissa, self.chk_LogOrdinate, self.ax,
                             self.canvas]

        # Provide controller access to UI elements for both input/output handling
        self.otto.setWidgets(w=self.someWidgets)
        self.diesel.setWidgets(w=self.someWidgets)
        self.dual.setWidgets(w=self.someWidgets)

        # Display the main window
        self.show()

    def clamp(self, val, low, high):
        # Ensure numeric values stay within physically reasonable bounds
        if self.isfloat(val):
            val = float(val)
            if val > high:
                return float(high)
            if val < low:
                return float(low)
            return val
        return float(low)

    def isfloat(self, value):
        """
        Utility function to validate whether a string can be safely
        interpreted as a floating-point number.
        """
        if value == 'NaN':
            return False
        try:
            float(value)
            return True
        except ValueError:
            return False

    def doPlot(self):
        # Refresh plot based on current controller state
        self.controller.updateView()

    def selectCycle(self):
        """
        Triggered when the cycle selection dropdown is changed.

        0 → Otto cycle
        1 → Diesel cycle
        2 → Dual cycle
        """
        index = self.cmb_OttoDiesel.currentIndex()
        if index == 0:
            cycle_name = 'Otto'
            self.controller = self.otto
        elif index == 1:
            cycle_name = 'Diesel'
            self.controller = self.diesel
        else:
            cycle_name = 'Dual'
            self.controller = self.dual

        self.gb_Input.setTitle(f'Inputs for Air-Standard {cycle_name} Cycle:')
        self.controller.updateView()

    def setUnits(self):
        # Update display when unit system is toggled
        self.controller.updateView()

    def calcCycle(self):
        """
        Executes the thermodynamic cycle calculation when the user presses
        the Calculate button.
        """
        # Run cycle solver and update state
        self.controller.calc()
        self.calculated = True
        self.controller.updateView()


# Entry point when running this script directly
if __name__ == '__main__':
    app = qtw.QApplication(sys.argv)
    mw = MainWindow()
    mw.setWindowTitle('Air-Standard Cycle Analysis Tool')
    sys.exit(app.exec())