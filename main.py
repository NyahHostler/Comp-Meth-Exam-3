# main.py
# ChatGPT helped me write this code

#region Imports
import sys
from PyQt5.QtWidgets import QApplication
from model import TakeoffModel
from view import TakeoffView
from controller import TakeoffController
#endregion


# Main execution entry point
def main():
    """
    Application entry point.

    Initializes the Qt application, creates the model, view, and controller,
    and launches the GUI event loop.
    """
    print("Starting GUI...")
    app = QApplication(sys.argv)

    model = TakeoffModel()
    view = TakeoffView()
    controller = TakeoffController(model, view)

    view.show()
    sys.exit(app.exec_())
#endregion


#region Script entry point
if __name__ == "__main__":
    main()
#endregion