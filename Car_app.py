#region imports
from Car_GUI import Ui_Form
import sys
from PyQt5 import QtCore as qtc
from PyQt5 import QtWidgets as qtw
from PyQt5 import QtGui as qtg
from QuarterCarModel import CarController

# Required imports to embed a Matplotlib figure inside a PyQt5 GUI.
# Qt Designer does not provide a native Matplotlib canvas widget,
# so it must be created and inserted programmatically.
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
#endregion


class MainWindow(qtw.QWidget, Ui_Form):
    def __init__(self):
        """
        Initializes the main application window and builds the UI.
        """
        super().__init__()

        # Initialize UI components from the generated Ui_Form class
        self.setupUi(self)

        # Collect all user input widgets used by the controller
        input_widgets = (
            self.le_m1,
            self.le_v,
            self.le_k1,
            self.le_c1,
            self.le_m2,
            self.le_k2,
            self.le_ang,
            self.le_tmax,
            self.chk_IncludeAccel
        )

        # Collect all display/output widgets managed by the controller
        display_widgets = (
            self.gv_Schematic,
            self.chk_LogX,
            self.chk_LogY,
            self.chk_LogAccel,
            self.chk_ShowAccel,
            self.lbl_MaxMinInfo,
            self.layout_pos,
            self.layout_force
        )

        # Instantiate MVC controller for the quarter-car model
        self.controller = CarController((input_widgets, display_widgets))

        # Connect UI actions (signals) to controller functions (slots)
        self.btn_calculate.clicked.connect(self.controller.calculate)
        self.pb_Optimize.clicked.connect(self.doOptimize)

        # Replot when any display option changes
        self.chk_LogX.stateChanged.connect(self.controller.doPlot)
        self.chk_LogY.stateChanged.connect(self.controller.doPlot)
        self.chk_LogAccel.stateChanged.connect(self.controller.doPlot)
        self.chk_ShowAccel.stateChanged.connect(self.controller.doPlot)

        self.setWindowTitle('Quarter Car Model')
        self.show()

    def doOptimize(self):
        """
        Runs suspension optimization routine while showing a wait cursor.
        """
        app.setOverrideCursor(qtc.Qt.WaitCursor)
        self.controller.OptimizeSuspension()
        app.restoreOverrideCursor()


if __name__ == '__main__':
    # Create Qt application instance
    app = qtw.QApplication(sys.argv)

    # Launch main window
    mw = MainWindow()

    # Start Qt event loop
    sys.exit(app.exec())