#region imports
from Truss_GUI import Ui_TrussStructuralDesign
from PyQt5 import QtWidgets as qtw
from PyQt5 import QtCore as qtc
from PyQt5 import QtGui as qtg
from Truss_Classes import TrussController
import sys
#endregion


#region class definitions
class MainWindow(Ui_TrussStructuralDesign, qtw.QWidget):
    """
    Main application window for the truss structural design program.

    Responsibilities:
    - Initialize UI components from Qt Designer
    - Connect UI signals to controller logic
    - Handle zoom and scene interaction events
    - Manage file loading for truss data
    """
    def __init__(self):
        super().__init__()
        self.setupUi(self)

        # Connect UI controls to functions
        self.btn_Open.clicked.connect(self.OpenFile)

        # Zoom control via double spin box
        self.spnd_Zoom.valueChanged.connect(self.setZoom)

        # MVC controller initialization
        self.controller = TrussController()
        self.controller.setDisplayWidgets(
            (self.te_DesignReport,
             self.le_LinkName,
             self.le_Node1Name,
             self.le_Node2Name,
             self.le_LinkLength,
             self.gv_Main)
        )

        # Install event filter on the scene (handled through controller)
        self.controller.getScene().installEventFilter(self)

        # Enable mouse tracking for interactive feedback
        self.gv_Main.setMouseTracking(True)

        self.show()

    def setZoom(self):
        """
        Updates the graphics view zoom level based on spinner input.
        """
        self.gv_Main.resetTransform()
        self.gv_Main.scale(self.spnd_Zoom.value(), self.spnd_Zoom.value())

    def eventFilter(self, obj, event):
        """
        Handles interactive events from the QGraphicsScene.

        Supported interactions:
        - Mouse movement (displays cursor position and hovered items)
        - Mouse wheel (controls zoom level)
        - Tooltips (handled internally by scene items)
        """
        scene = self.controller.getScene()

        if obj == scene:
            et = event.type()

            if et == qtc.QEvent.GraphicsSceneMouseMove:
                scenePos = event.scenePos()

                # Display current mouse position in scene coordinates
                strScene = "Mouse Position:  x = {}, y = {}".format(
                    round(scenePos.x(), 2),
                    round(-scenePos.y(), 2)
                )

                # Detect item directly under mouse cursor
                s = scene.itemAt(scenePos, self.gv_Main.transform())
                if s is not None and s.data(0) is not None:
                    strScene += ' (' + s.data(0) + ')'

                # List all items at cursor location (if available)
                items = scene.items(event.scenePos())
                item_names = [getattr(item, 'name', None) for item in items]

                for name in item_names:
                    strScene += ', ' + (name if name is not None else 'none')

                self.lbl_MousePos.setText(strScene)

            if et == qtc.QEvent.GraphicsSceneWheel:
                # Zoom in/out using mouse wheel
                if event.delta() > 0:
                    self.spnd_Zoom.stepUp()
                else:
                    self.spnd_Zoom.stepDown()

            if et == qtc.QEvent.ToolTip:
                # Tooltips are handled by individual scene items
                pass

        # Forward event to base class
        return super(MainWindow, self).eventFilter(obj, event)

    def OpenFile(self):
        """
        Opens a file dialog, reads a truss data file,
        and passes it to the controller for parsing.
        """
        filename = qtw.QFileDialog.getOpenFileName()[0]
        print(f"Selected file: {filename}")

        if len(filename) == 0:
            print("No file selected")
            return

        self.te_Path.setText(filename)

        print("Reading file...")
        with open(filename, 'r') as file:
            data = file.readlines()

        print(f"Read {len(data)} lines")

        # Delegate parsing to controller
        self.controller.ImportFromFile(data)

        print("File imported successfully")
#endregion


#region function definitions
def Main():
    """
    Entry point for the application.
    Initializes Qt application and launches the main window.
    """
    app = qtw.QApplication(sys.argv)
    mw = MainWindow()
    sys.exit(app.exec())
#endregion


#region function calls
if __name__ == "__main__":
    Main()
#endregion