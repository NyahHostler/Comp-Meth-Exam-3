# model.py
# ChatGPT helped me write this code

#region Imports
import numpy as np
from math import sqrt
#endregion


#region Model class
class TakeoffModel:
    """
    Aerodynamic model for computing airplane takeoff distance (STO).

    This class implements the five-equation STO formulation provided in the
    exam problem. It assumes constant aerodynamic properties and evaluates
    STO as a function of aircraft weight and engine thrust.
    """

    def __init__(self):
        """
        Initialize fixed aerodynamic and environmental parameters
        using English engineering units.
        """
        # Constant parameters (sea-level, exam-defined values)
        self.S = 1000.0          # Wing area, ft^2
        self.CL_max = 2.4        # Maximum lift coefficient
        self.CD = 0.0279         # Drag coefficient
        self.rho = 0.002377      # Air density, slug/ft^3 (sea level)
        self.gc = 32.174         # gravitational conversion factor

    def stall_speed(self, weight):
        """
        Compute stall speed V_stall based on lift equilibrium.

        Parameters
        ----------
        weight : float
            Aircraft weight (lbf)

        Returns
        -------
        float
            Stall speed in ft/s
        """
        denom = 0.5 * self.rho * self.S * self.CL_max
        return sqrt(weight / denom)

    def takeoff_speed(self, weight):
        """
        Compute takeoff speed as 1.2 times stall speed.

        Parameters
        ----------
        weight : float
            Aircraft weight (lbf)

        Returns
        -------
        float
            Takeoff speed in ft/s
        """
        return 1.2 * self.stall_speed(weight)

    def _A(self, thrust, weight):
        """
        Compute thrust-to-weight scaling parameter A.

        Parameters
        ----------
        thrust : float
            Engine thrust (lbf)
        weight : float
            Aircraft weight (lbf)

        Returns
        -------
        float
            Parameter A
        """
        return self.gc * (thrust / weight)

    def _B(self, weight):
        """
        Compute aerodynamic drag parameter B.

        Parameters
        ----------
        weight : float
            Aircraft weight (lbf)

        Returns
        -------
        float
            Parameter B
        """
        return (self.gc / weight) * (0.5 * self.rho * self.S * self.CD)

    def STO_single(self, weight, thrust):
        """
        Compute takeoff distance (STO) for a single weight/thrust pair.

        The model evaluates:
            STO = ∫( V / (A - B V^2) ) dV from 0 to V_TO

        Parameters
        ----------
        weight : float
            Aircraft weight (lbf)
        thrust : float
            Engine thrust (lbf)

        Returns
        -------
        float
            Takeoff distance (ft)
        """
        V_TO = self.takeoff_speed(weight)
        A = self._A(thrust, weight)
        B = self._B(weight)

        # Numerical integration using trapezoidal rule
        V_vals = np.linspace(0.0, V_TO, 500)
        integrand = V_vals / (A - B * V_vals**2)
        STO = np.trapz(integrand, V_vals)
        return STO

    def compute_STO_curve(self, weight, thrust_array):
        """
        Evaluate STO over a range of thrust values.

        Parameters
        ----------
        weight : float
            Aircraft weight (lbf)
        thrust_array : np.ndarray
            Array of thrust values (lbf)

        Returns
        -------
        np.ndarray
            STO values corresponding to each thrust input
        """
        STO_vals = np.zeros_like(thrust_array, dtype=float)
        for i, T in enumerate(thrust_array):
            STO_vals[i] = self.STO_single(weight, T)
        return STO_vals
#endregion