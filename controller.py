# controller.py
# ChatGPT helped me write this code

#region Imports
import numpy as np
from PyQt5.QtCore import QObject
from model import TakeoffModel
#endregion


#region Controller class
class TakeoffController(QObject):
    """
    Controller that links the TakeoffModel and TakeoffView.

    Responsibilities:
      - Retrieve input values from the view
      - Execute takeoff performance calculations using the model
      - Refresh and display updated STO curves on the plot
    """
    def __init__(self, model: TakeoffModel, view):
        """
        Initialize the controller and set up connections between components.

        Parameters
        ----------
        model : TakeoffModel
            Handles all takeoff performance calculations.
        view : TakeoffView
            Provides the user interface and plotting area.
        """
        super().__init__()
        self.model = model
        self.view = view

        # Link the Calculate button to its event handler
        self.view.calc_button.clicked.connect(self.on_calculate)

    def on_calculate(self):
        """
        Handler for the Calculate button click event.

        Retrieves user inputs (weight and thrust), computes STO curves
        for W-10000, W, and W+10000 using the model, and updates the
        plot with these curves along with the selected STO point.
        """
        # Read inputs from view
        try:
            W = float(self.view.weight_edit.text())
            T_center = float(self.view.thrust_edit.text())
        except ValueError:
            # Ignore invalid input for now (consider adding user feedback later)
            return

        if W <= 0.0 or T_center <= 0.0:
            # Basic validation to prevent non-physical input values
            return

        # Create a thrust range centered around the user-specified thrust value
        T_min = 0.5 * T_center
        T_max = 1.5 * T_center
        if T_min <= 0.0:
            T_min = 0.1 * T_center
        T_array = np.linspace(T_min, T_max, 50)

        # Calculate STO curves for three weight cases
        STO_center = self.model.compute_STO_curve(W, T_array)
        STO_low = self.model.compute_STO_curve(W - 10000.0, T_array)
        STO_high = self.model.compute_STO_curve(W + 10000.0, T_array)

        # Reset plot and update axis labels
        ax = self.view.ax
        ax.clear()
        ax.set_xlabel("Thrust (lbf)")
        ax.set_ylabel("Takeoff Distance STO (ft)")
        ax.grid(True)

        # Plot the computed STO curves
        ax.plot(T_array, STO_low, label=f"W = {W - 10000:.0f} lb")
        ax.plot(T_array, STO_center, label=f"W = {W:.0f} lb")
        ax.plot(T_array, STO_high, label=f"W = {W + 10000:.0f} lb")

        # Compute and plot the specified STO point using the nominal weight
        STO_point = self.model.STO_single(W, T_center)
        ax.plot(T_center, STO_point, "ro", label="Specified point")

        ax.legend()
        self.view.canvas.draw()
#endregion