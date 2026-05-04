#region imports
from Air import *
from matplotlib import pyplot as plt
from PyQt5 import QtWidgets as qtw
import sys
#endregion
# Diesel cycle thermodynamic simulation
# Developed with assistance from AI tools

# region Class Definitions for Diesel Cycle Simulation

class dieselCycleModel:
    """
    Represents an idealized air-standard Diesel engine cycle.
    Models the four primary thermodynamic states and transitions.
    """

    def __init__(
            self,
            p_initial=1e5,
            v_cylinder=3e-3,
            t_initial=300,
            cutoff=2,
            ratio=18.0,
            name='Air Standard Diesel Cycle'
    ):
        # Initialize unit system and working fluid properties
        self.units = units()
        self.units.SI = False
        self.air = air()
        self.air.set(P=p_initial, T=t_initial)

        # Store initial conditions
        self.p_initial = p_initial
        self.T_initial = t_initial
        self.Ratio = ratio  # Compression ratio: V_BDC / V_TDC
        self.Cutoff = cutoff  # Cutoff ratio: V3 / V2 (fuel injection duration)
        self.V_Cylinder = v_cylinder

        # Determine air quantity in cylinder
        self.air.n = self.V_Cylinder / self.air.State.v
        self.air.m = self.air.n * self.air.MW

        # Define the four cycle states
        # State 1: Bottom dead center, start of compression
        self.State1 = self.air.set(P=self.p_initial, T=self.T_initial)
        # State 2: Top dead center, end of isentropic compression
        self.State2 = self.air.set(v=self.State1.v / self.Ratio, s=self.State1.s)
        # State 3: End of constant-pressure combustion
        self.State3 = self.air.set(P=self.State2.P, v=self.State2.v * self.Cutoff)
        # State 4: End of isentropic expansion (power stroke)
        self.State4 = self.air.set(v=self.State1.v, s=self.State3.s)

        # Calculate energy transfers per mole
        self.W_Compression = self.air.n * (self.State2.u - self.State1.u)
        self.W_Power = self.air.n * (
                self.State3.u - self.State3.u + self.State2.P * (self.State2.v * (self.Cutoff - 1))
        )
        self.Q_In = self.air.n * (self.State3.h - self.State2.h)
        self.Q_Out = self.air.n * (self.State4.u - self.State1.u)
        self.W_Cycle = self.W_Power - self.W_Compression
        self.Eff = self.W_Cycle / self.Q_In

        # Data structures for graphing
        self.upperCurve = StateDataForPlotting()
        self.lowerCurve = StateDataForPlotting()
        self.calculated = False
        self.cycleType = 'diesel'

    def getSI(self):
        """Returns whether SI units are currently active."""
        return self.units.SI


class dieselCycleController:
    """
    Controller class linking the Diesel cycle model to its GUI view.
    Handles user input, performs calculations, and triggers display updates.
    """

    def __init__(self, model=None, ax=None):
        self.model = dieselCycleModel() if model is None else model
        self.view = dieselCycleView()
        self.view.ax = ax

    # region Model Operations
    def calc(self):
        """Retrieve GUI inputs and recalculate the cycle."""
        T0 = float(self.view.le_TLow.text())
        P0 = float(self.view.le_P0.text())
        V0 = float(self.view.le_V0.text())
        cutoff = float(self.view.le_THigh.text())  # Cutoff ratio input
        CR = float(self.view.le_CR.text())
        metric = self.view.rdo_Metric.isChecked()

        self.set(T_0=T0, P_0=P0, V_0=V0, cutoff=cutoff, ratio=CR, SI=metric)

    def set(self, T_0=25.0, P_0=100.0, V_0=1.0, cutoff=2, ratio=18.0, SI=True):
        """
        Configure cycle parameters and compute all thermodynamic states.
        Converts GUI units to internal model units as needed.
        """
        self.model.units.set(SI=SI)

        # Apply unit conversions if not using SI
        self.model.T_initial = T_0 if SI else T_0 / self.model.units.CF_T
        self.model.p_initial = P_0 if SI else P_0 / self.model.units.CF_P
        self.model.Cutoff = cutoff
        self.model.V_Cylinder = V_0 if SI else V_0 / self.model.units.CF_V
        self.model.Ratio = ratio

        # Compute thermodynamic states using molar basis
        self.model.State1 = self.model.air.set(
            P=self.model.p_initial,
            T=self.model.T_initial,
            name='State 1 - BDC'
        )
        self.model.State2 = self.model.air.set(
            v=self.model.State1.v / self.model.Ratio,
            s=self.model.State1.s,
            name='State 2 - TDC'
        )
        # Isobaric heat addition process
        self.model.State3 = self.model.air.set(
            P=self.model.State2.P,
            v=self.model.State2.v * self.model.Cutoff,
            name='State 3 - State 3'
        )
        self.model.State4 = self.model.air.set(
            v=self.model.State1.v,
            s=self.model.State3.s,
            name='State 4 - BDC'
        )

        # Recalculate air mass and moles
        self.model.air.n = self.model.V_Cylinder / self.model.air.State.v
        self.model.air.m = self.model.air.n * self.model.air.MW

        # Energy balance calculations
        self.model.W_Compression = self.model.State2.u - self.model.State1.u
        self.model.W_Power = (
                self.model.State3.u
                - self.model.State4.u
                + self.model.State2.P * (self.model.State2.v * (self.model.Cutoff - 1))
        )
        self.model.Q_In = self.model.State3.h - self.model.State2.h
        self.model.Q_Out = self.model.State4.u - self.model.State1.u
        self.model.W_Cycle = self.model.W_Power - self.model.W_Compression
        self.model.Eff = 100.0 * self.model.W_Cycle / self.model.Q_In
        self.model.calculated = True

        self.buildDataForPlotting()
        self.updateView()

    def buildDataForPlotting(self):
        """
        Generate intermediate state points for smooth curve plotting.
        Traces paths: 1->2, 2->3, 3->4, 4->1
        """
        self.model.upperCurve.clear()
        self.model.lowerCurve.clear()
        a = air()

        # Upper curve segment: constant pressure 2->3
        DeltaT = np.linspace(self.model.State2.T, self.model.State3.T, 30)
        for T in DeltaT:
            state = a.set(T=T, P=self.model.State2.P)
            self.model.upperCurve.add((state.T, state.P, state.u, state.h, state.s, state.v))

        # Upper curve segment: isentropic expansion 3->4
        DeltaV = np.linspace(self.model.State3.v, self.model.State4.v, 30)
        for v in DeltaV:
            state = a.set(v=v, s=self.model.State3.s)
            self.model.upperCurve.add((state.T, state.P, state.u, state.h, state.s, state.v))

        # Upper curve segment: constant volume heat rejection 4->1
        DeltaT = np.linspace(self.model.State4.T, self.model.State1.T, 30)
        for T in DeltaT:
            state = a.set(T=T, v=self.model.State4.v)
            self.model.upperCurve.add((state.T, state.P, state.u, state.h, state.s, state.v))

        # Lower curve: isentropic compression 1->2
        DeltaV = np.linspace(self.model.State1.v, self.model.State2.v, 30)
        for v in DeltaV:
            state = a.set(v=v, s=self.model.State1.s)
            self.model.lowerCurve.add((state.T, state.P, state.u, state.h, state.s, state.v))

    # endregion

    # region View Operations
    def plot_cycle_XY(self, X='s', Y='T', logx=False, logy=False, mass=False, total=False):
        """Pass plotting request to the view."""
        self.view.plot_cycle_XY(
            self.model,
            X=X,
            Y=Y,
            logx=logx,
            logy=logy,
            mass=mass,
            total=total
        )

    def print_summary(self):
        """Output cycle summary to console."""
        self.view.print_summary(self.model)

    def get_summary(self):
        """Return formatted summary string."""
        return self.view.get_summary(self.model)

    def setWidgets(self, w=None):
        """Connect GUI widgets to the view object."""
        [
            self.view.lbl_THigh, self.view.lbl_TLow, self.view.lbl_P0, self.view.lbl_V0, self.view.lbl_CR,
            self.view.le_THigh, self.view.le_TLow, self.view.le_P0, self.view.le_V0, self.view.le_CR,
            self.view.le_T1, self.view.le_T2, self.view.le_T3, self.view.le_T4,
            self.view.lbl_T1Units, self.view.lbl_T2Units, self.view.lbl_T3Units, self.view.lbl_T4Units,
            self.view.le_PowerStroke, self.view.le_CompressionStroke, self.view.le_HeatAdded, self.view.le_Efficiency,
            self.view.lbl_PowerStrokeUnits, self.view.lbl_CompressionStrokeUnits, self.view.lbl_HeatInUnits,
            self.view.rdo_Metric, self.view.cmb_Abcissa, self.view.cmb_Ordinate,
            self.view.chk_LogAbcissa, self.view.chk_LogOrdinate, self.view.ax, self.view.canvas
        ] = w

    def updateView(self):
        """Refresh the view with current model data."""
        self.view.updateView(cycle=self.model)
    # endregion


class dieselCycleView:
    """
    View class responsible for rendering cycle data and managing GUI widgets.
    """

    def __init__(self):
        # region Widget Initialization
        self.lbl_THigh = qtw.QLabel()
        self.lbl_TLow = qtw.QLabel()
        self.lbl_P0 = qtw.QLabel()
        self.lbl_V0 = qtw.QLabel()
        self.lbl_CR = qtw.QLabel()

        self.le_THigh = qtw.QLineEdit()
        self.le_TLow = qtw.QLineEdit()
        self.le_P0 = qtw.QLineEdit()
        self.le_V0 = qtw.QLineEdit()
        self.le_CR = qtw.QLineEdit()

        self.le_T1 = qtw.QLineEdit()
        self.le_T2 = qtw.QLineEdit()
        self.le_T3 = qtw.QLineEdit()
        self.le_T4 = qtw.QLineEdit()

        self.lbl_T1Units = qtw.QLabel()
        self.lbl_T2Units = qtw.QLabel()
        self.lbl_T3Units = qtw.QLabel()
        self.lbl_T4Units = qtw.QLabel()

        self.le_Efficiency = qtw.QLineEdit()
        self.le_PowerStroke = qtw.QLineEdit()
        self.le_CompressionStroke = qtw.QLineEdit()
        self.le_HeatAdded = qtw.QLineEdit()

        self.lbl_PowerStrokeUnits = qtw.QLabel()
        self.lbl_CompressionStrokeUnits = qtw.QLabel()
        self.lbl_HeatInUnits = qtw.QLabel()

        self.rdo_Metric = qtw.QRadioButton()
        self.cmb_Abcissa = qtw.QComboBox()
        self.cmb_Ordinate = qtw.QComboBox()
        self.chk_LogAbcissa = qtw.QCheckBox()
        self.chk_LogOrdinate = qtw.QCheckBox()

        self.canvas = None
        self.ax = None
        # endregion

    def updateView(self, cycle):
        """Refresh display based on current model state and GUI settings."""
        cycle.units.set(SI=self.rdo_Metric.isChecked())
        logx = self.chk_LogAbcissa.isChecked()
        logy = self.chk_LogOrdinate.isChecked()
        xvar = self.cmb_Abcissa.currentText()
        yvar = self.cmb_Ordinate.currentText()

        if cycle.calculated:
            self.plot_cycle_XY(
                cycle,
                X=xvar,
                Y=yvar,
                logx=logx,
                logy=logy,
                mass=False,
                total=True
            )
            self.updateDisplayWidgets(Model=cycle)

    def print_summary(self, cycle):
        """Print a text summary of cycle performance to stdout."""
        print('Cycle Summary for: ', cycle.cycleType)
        print('\tEfficiency: {:0.3f}%'.format(cycle.Eff))
        print('\tPower Stroke: {:0.3f} kJ/kg'.format(cycle.W_Power))
        print('\tCompression Stroke: {:0.3f} kJ/kg'.format(cycle.W_Compression))
        print('\tHeat Added: {:0.3f} kJ/kg'.format(cycle.Q_In))
        cycle.State1.print()
        cycle.State2.print()
        cycle.State3.print()
        cycle.State4.print()

    def get_summary(self, cycle):
        """Build a formatted summary string (placeholder for Rankine-style output)."""
        s = r'Summary:'
        s += '\n$\eta$: {:0.1f}% '.format(cycle.efficiency)
        s += '\n$\eta_{turbine}$: ' + '{:0.2f}'.format(cycle.eff_turbine) if cycle.eff_turbine < 1.0 else ''
        s += '\n$W_{turbine}$: ' + '{:0.1f} kJ/k'.format(cycle.turbine_work)
        s += '\n$W_{pump}$: ' + '{:0.1f} kJ/kg'.format(cycle.pump_work)
        s += '\n$Q_{boiler}$: ' + '{:0.1f} kJ/kg'.format(cycle.heat_added)
        return s

    def convertDataCol(self, cycle, data=None, colName='T', mass=False, total=False):
        """Apply unit conversion factors to a column of thermodynamic data."""
        UC = cycle.units
        n = cycle.air.n
        MW = cycle.air.MW

        # Base conversion factors
        TCF = 1.0 if UC.SI else UC.CF_T
        PCF = 1.0 if UC.SI else UC.CF_P
        hCF = 1.0 if UC.SI else UC.CF_e
        uCF = 1.0 if UC.SI else UC.CF_e
        sCF = 1.0 if UC.SI else UC.CF_s
        vCF = 1.0 if UC.SI else UC.CF_v
        nCF = 1.0 if UC.SI else UC.CF_n
        mCF = 1.0 if UC.SI else UC.CF_Mass

        # Adjust for mass-specific or total quantities
        if mass:
            hCF /= MW
            uCF /= MW
            sCF /= MW
            vCF /= MW
        elif total:
            hCF *= n * nCF
            uCF *= n * nCF
            sCF *= n * nCF
            vCF *= n * nCF

        # Apply appropriate factor based on property type
        w = colName.lower()
        if w == 't':
            return [T * TCF for T in data]
        if w == 'h':
            return [h * hCF for h in data]
        if w == 'u':
            return [u * uCF for u in data]
        if w == 's':
            return [s * sCF for s in data]
        if w == 'v':
            return [v * vCF for v in data]
        if w == 'p':
            return [P * PCF for P in data]

    def plot_cycle_XY(self, cycle, X='s', Y='T', logx=False, logy=False, mass=False, total=False):
        """
        Create a plot of the cycle using specified thermodynamic properties.
        Supports any valid combination of T, P, v, u, h, s axes.
        """
        if X == Y:
            return  # Avoid plotting same property on both axes

        QTPlotting = True
        if self.ax is None:
            self.ax = plt.subplot()
            QTPlotting = False

        ax = self.ax
        ax.clear()

        # Configure axis scaling
        ax.set_xscale('log' if logx else 'linear')
        ax.set_yscale('log' if logy else 'linear')

        # Convert and retrieve data for lower curve (compression)
        XdataLC = self.convertDataCol(
            cycle,
            colName=X,
            data=cycle.lowerCurve.getDataCol(X),
            mass=mass,
            total=total
        )
        YdataLC = self.convertDataCol(
            cycle,
            colName=Y,
            data=cycle.lowerCurve.getDataCol(Y),
            mass=mass,
            total=total
        )

        # Convert and retrieve data for upper curve (heat addition + expansion)
        XdataUC = self.convertDataCol(
            cycle,
            colName=X,
            data=cycle.upperCurve.getDataCol(X),
            mass=mass,
            total=total
        )
        YdataUC = self.convertDataCol(
            cycle,
            colName=Y,
            data=cycle.upperCurve.getDataCol(Y),
            mass=mass,
            total=total
        )

        # Draw the cycle curves
        ax.plot(XdataLC, YdataLC, color='k')
        ax.plot(XdataUC, YdataUC, color='g')

        # Label axes with proper units
        cycle.units.setPlotUnits(SI=cycle.units.SI, mass=mass, total=total)
        ax.set_ylabel(cycle.lowerCurve.getAxisLabel(Y, Units=cycle.units), fontsize='large')
        ax.set_xlabel(cycle.lowerCurve.getAxisLabel(X, Units=cycle.units), fontsize='large')

        # Configure plot title and appearance
        cycle.name = 'Diesel Cycle'
        ax.set_title(cycle.name, fontsize='large')
        ax.tick_params(axis='both', which='both', direction='in', top=True, right=True, labelsize='large')

        # Mark the four principal states on the diagram
        state1 = dc(cycle.State1)
        state1.ConvertStateData(SI=cycle.getSI(), Units=cycle.units, n=cycle.air.n, MW=cycle.air.MW, mass=mass,
                                total=total)
        state2 = dc(cycle.State2)
        state2.ConvertStateData(SI=cycle.getSI(), Units=cycle.units, n=cycle.air.n, MW=cycle.air.MW, mass=mass,
                                total=total)
        state3 = dc(cycle.State3)
        state3.ConvertStateData(SI=cycle.getSI(), Units=cycle.units, n=cycle.air.n, MW=cycle.air.MW, mass=mass,
                                total=total)
        state4 = dc(cycle.State4)
        state4.ConvertStateData(SI=cycle.getSI(), Units=cycle.units, n=cycle.air.n, MW=cycle.air.MW, mass=mass,
                                total=total)

        # Plot state markers
        ax.plot(state1.getVal(X), state1.getVal(Y), marker='o', markerfacecolor='w', markeredgecolor='k')
        ax.plot(state2.getVal(X), state2.getVal(Y), marker='o', markerfacecolor='w', markeredgecolor='k')
        ax.plot(state3.getVal(X), state3.getVal(Y), marker='o', markerfacecolor='w', markeredgecolor='k')
        ax.plot(state4.getVal(X), state4.getVal(Y), marker='o', markerfacecolor='w', markeredgecolor='k')

        # Render to appropriate output
        if QTPlotting:
            self.canvas.draw()
        else:
            plt.show()

    def updateDisplayWidgets(self, Model=None):
        """Populate GUI text fields with computed results."""
        U = Model.units
        SI = U.SI

        # Update input field labels
        self.lbl_THigh.setText('Cutoff: ')
        self.lbl_TLow.setText('T Low ({})'.format(Model.units.TUnits))
        self.lbl_P0.setText('P0 ({})'.format(Model.units.PUnits))
        self.lbl_V0.setText('V0 ({})'.format(Model.units.VUnits))
        self.lbl_T1Units.setText(Model.units.TUnits)
        self.lbl_T2Units.setText(Model.units.TUnits)
        self.lbl_T3Units.setText(Model.units.TUnits)
        self.lbl_T4Units.setText(Model.units.TUnits)

        if Model.units.changed or Model.calculated:
            if Model.calculated:
                # Conversion factors for calculated results
                CFE = 1.0 if SI else U.CF_E
                CFP = 1.0 if SI else U.CF_P
                CFV = 1.0 if SI else U.CF_V

                # Populate input fields
                self.le_THigh.setText('{:0}'.format(Model.Cutoff))
                self.le_TLow.setText('{:0.2f}'.format(Model.T_initial if SI else U.T_KtoR(Model.T_initial)))
                self.le_P0.setText('{:0.2f}'.format(Model.p_initial * CFP))
                self.le_V0.setText('{:0.4f}'.format(Model.V_Cylinder * CFV))

                # Display calculated state temperatures
                self.le_T1.setText('{:0.2f}'.format(Model.State1.T if SI else U.T_KtoR(Model.State1.T)))
                self.le_T2.setText('{:0.2f}'.format(Model.State2.T if SI else U.T_KtoR(Model.State2.T)))
                self.le_T3.setText('{:0.2f}'.format(Model.State3.T if SI else U.T_KtoR(Model.State3.T)))
                self.le_T4.setText('{:0.2f}'.format(Model.State4.T if SI else U.T_KtoR(Model.State4.T)))

                # Display energy quantities and efficiency
                self.le_Efficiency.setText('{:0.3f}'.format(Model.Eff))
                self.le_PowerStroke.setText('{:0.3f}'.format(Model.air.n * Model.W_Power * CFE))
                self.le_CompressionStroke.setText('{:0.3f}'.format(Model.air.n * Model.W_Compression * CFE))
                self.le_HeatAdded.setText('{:0.3f}'.format(Model.air.n * Model.Q_In * CFE))
                self.lbl_PowerStrokeUnits.setText(Model.units.EUnits)
                self.lbl_CompressionStrokeUnits.setText(Model.units.EUnits)
                self.lbl_HeatInUnits.setText(Model.units.EUnits)
            else:
                # Handle unit system change without recalculation
                CFE = 1 / U.CF_E if SI else U.CF_E
                CFP = 1 / U.CF_P if SI else U.CF_P
                CFV = 1 / U.CF_V if SI else U.CF_V

                t_initial = float(self.le_TLow.text())
                p_initial = float(self.le_P0.text())
                v_initial = float(self.le_V0.text())

                self.le_THigh.setText('2.0')
                self.le_TLow.setText('{:0.2f}'.format(U.T_RtoK(t_initial) if SI else U.T_KtoR(t_initial)))
                self.le_P0.setText('{:0.2f}'.format(p_initial * CFP))
                self.le_V0.setText('{:0.4f}'.format(v_initial * CFV))

            Model.units.changed = False


# endregion


def main():
    """Entry point: create controller, set parameters, and generate plot."""
    dc = dieselCycleController()
    dc.set(T_0=540.0, P_0=1.0, cutoff=2.0, ratio=18.0, V_0=0.861e-3, SI=False)
    dc.plot_cycle_XY(X='v', Y='P', total=True)


if __name__ == "__main__":
    app = qtw.QApplication(sys.argv)
    main()
