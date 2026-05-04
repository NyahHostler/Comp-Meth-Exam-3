#region imports
from Air import *
from matplotlib import pyplot as plt
from PyQt5 import QtWidgets as qtw
import sys
#endregion
# ChatGPT was also used to create this code

#region class definitions
class dualCycleModel:
    def __init__(
        self,
        p_initial=1e5,
        v_cylinder=3e-3,
        t_initial=300,
        p3_over_p2=1.5,
        cutoff=1.2,
        ratio=18.0,
        name='Air Standard Dual Cycle'
    ):
        """
        Air-standard dual cycle.

        Processes:
          1. 1->2: isentropic compression (V1 -> V2 = V1/r)
          2. 2->3: constant-volume heat addition (P3/P2 given)
          3. 3->4: constant-pressure heat addition (P4 = P3, V4 = rc * V3)
          4. 4->5: isentropic expansion (V5 = V1)
          5. 5->1: constant-volume heat rejection
        """
        self.units = units()
        self.units.SI = False
        self.air = air()
        self.air.set(P=p_initial, T=t_initial)

        self.p_initial = p_initial
        self.T_initial = t_initial
        self.Ratio = ratio          # compression ratio r = V1/V2
        self.P3_over_P2 = p3_over_p2
        self.Cutoff = cutoff        # rc = V4/V3
        self.V_Cylinder = v_cylinder

        # moles and mass of air
        self.air.n = self.V_Cylinder / self.air.State.v
        self.air.m = self.air.n * self.air.MW

        # States 1–5
        self.State1 = self.air.set(P=self.p_initial, T=self.T_initial)
        # 1->2 isentropic: v2 = v1 / r, s2 = s1
        self.State2 = self.air.set(v=self.State1.v / self.Ratio, s=self.State1.s)
        # 2->3 constant volume: v3 = v2, P3/P2 given -> solve T3 from P3 = P2 * (T3/T2) * v2/v3 = P2 * (T3/T2)
        P3 = self.P3_over_P2 * self.State2.P
        self.State3 = self.air.set(P=P3, v=self.State2.v)
        # 3->4 constant pressure: P4 = P3, v4 = rc * v3
        self.State4 = self.air.set(P=P3, v=self.State3.v * self.Cutoff)
        # 4->5 isentropic expansion: v5 = v1, s5 = s4
        self.State5 = self.air.set(v=self.State1.v, s=self.State4.s)

        # Work/heat (per mole, matching instructor style)
        self.W_Compression = self.air.n * (self.State2.u - self.State1.u)
        # 2->3 at const V: W23 = 0; 3->4 at const P: W34 = P3 (v4 - v3)
        self.W_Power = self.air.n * ((self.State4.u - self.State5.u) + P3 * (self.State4.v - self.State3.v))
        self.Q_In = self.air.n * ((self.State3.u - self.State2.u) + (self.State4.h - self.State3.h))
        self.Q_Out = self.air.n * (self.State5.u - self.State1.u)
        self.W_Cycle = self.W_Power - self.W_Compression
        self.Eff = 100.0 * self.W_Cycle / self.Q_In

        self.upperCurve = StateDataForPlotting()
        self.lowerCurve = StateDataForPlotting()
        self.calculated = False
        self.cycleType = 'dual'

    def getSI(self):
        return self.units.SI


class dualCycleController:
    def __init__(self, model=None, ax=None):
        self.model = dualCycleModel() if model is None else model
        self.view = dualCycleView()
        self.view.ax = ax

    # region model ops
    def calc(self):
        # read values from GUI
        # For dual cycle, top field is P3/P2, next is T_low, then P0, V0, compression ratio
        P3overP2 = float(self.view.le_THigh.text())
        T0 = float(self.view.le_TLow.text())
        P0 = float(self.view.le_P0.text())
        V0 = float(self.view.le_V0.text())
        CR = float(self.view.le_CR.text())
        metric = self.view.rdo_Metric.isChecked()

        # Example dual cycle in exam: r, P3/P2, rc, T1, P1 [file:1]
        # To keep GUI simple, we fix rc = 1.2 unless user changes code.
        cutoff = 1.2

        self.set(
            T_0=T0,
            P_0=P0,
            V_0=V0,
            p3_over_p2=P3overP2,
            cutoff=cutoff,
            ratio=CR,
            SI=metric
        )

    def set(
        self,
        T_0=300.0,
        P_0=0.1,
        V_0=1.0,
        p3_over_p2=1.5,
        cutoff=1.2,
        ratio=18.0,
        SI=True
    ):
        """
        Set initial state and parameters, converting from GUI units.
        """
        self.model.units.set(SI=SI)

        self.model.T_initial = T_0 if SI else T_0 / self.model.units.CF_T
        self.model.p_initial = P_0 if SI else P_0 / self.model.units.CF_P
        self.model.V_Cylinder = V_0 if SI else V_0 / self.model.units.CF_V
        self.model.Ratio = ratio
        self.model.P3_over_P2 = p3_over_p2
        self.model.Cutoff = cutoff

        # state calculations (all molar)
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

        P3 = self.model.P3_over_P2 * self.model.State2.P
        self.model.State3 = self.model.air.set(
            P=P3,
            v=self.model.State2.v,
            name='State 3 - Top CV'
        )
        self.model.State4 = self.model.air.set(
            P=P3,
            v=self.model.State3.v * self.model.Cutoff,
            name='State 4 - End CP'
        )
        self.model.State5 = self.model.air.set(
            v=self.model.State1.v,
            s=self.model.State4.s,
            name='State 5 - BDC'
        )

        self.model.air.n = self.model.V_Cylinder / self.model.air.State.v
        self.model.air.m = self.model.air.n * self.model.air.MW

        P3 = self.model.State3.P
        self.model.W_Compression = self.model.State2.u - self.model.State1.u
        self.model.W_Power = (self.model.State4.u - self.model.State5.u) + P3 * (
            self.model.State4.v - self.model.State3.v
        )
        self.model.Q_In = ((self.model.State3.u - self.model.State2.u) +
                           (self.model.State4.h - self.model.State3.h))
        self.model.Q_Out = self.model.State5.u - self.model.State1.u
        self.model.W_Cycle = self.model.W_Power - self.model.W_Compression
        self.model.Eff = 100.0 * self.model.W_Cycle / self.model.Q_In
        self.model.calculated = True

        self.buildDataForPlotting()
        self.updateView()

    def buildDataForPlotting(self):
        """
        Build data along 5 processes: 1–2, 2–3, 3–4, 4–5, 5–1.
        """
        self.model.upperCurve.clear()
        self.model.lowerCurve.clear()
        a = air()

        # upper curve: 2–3 (CV), 3–4 (CP), 4–5 (isentropic)
        DeltaT23 = np.linspace(self.model.State2.T, self.model.State3.T, 20)
        for T in DeltaT23:
            state = a.set(T=T, v=self.model.State2.v)
            self.model.upperCurve.add((state.T, state.P, state.u, state.h, state.s, state.v))

        DeltaV34 = np.linspace(self.model.State3.v, self.model.State4.v, 20)
        for v in DeltaV34:
            state = a.set(v=v, P=self.model.State3.P)
            self.model.upperCurve.add((state.T, state.P, state.u, state.h, state.s, state.v))

        DeltaV45 = np.linspace(self.model.State4.v, self.model.State5.v, 20)
        for v in DeltaV45:
            state = a.set(v=v, s=self.model.State4.s)
            self.model.upperCurve.add((state.T, state.P, state.u, state.h, state.s, state.v))

        # lower curve: 1–2 (isentropic), 5–1 (CV)
        DeltaV12 = np.linspace(self.model.State1.v, self.model.State2.v, 20)
        for v in DeltaV12:
            state = a.set(v=v, s=self.model.State1.s)
            self.model.lowerCurve.add((state.T, state.P, state.u, state.h, state.s, state.v))

        DeltaT51 = np.linspace(self.model.State5.T, self.model.State1.T, 20)
        for T in DeltaT51:
            state = a.set(T=T, v=self.model.State1.v)
            self.model.lowerCurve.add((state.T, state.P, state.u, state.h, state.s, state.v))

    # endregion

    # region view ops
    def plot_cycle_XY(self, X='s', Y='T', logx=False, logy=False, mass=False, total=False):
        self.view.plot_cycle_XY(
            self.model, X=X, Y=Y, logx=logx, logy=logy, mass=mass, total=total
        )

    def print_summary(self):
        self.view.print_summary(self.model)

    def get_summary(self):
        return self.view.get_summary(self.model)

    def setWidgets(self, w=None):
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
        self.view.updateView(cycle=self.model)
    # endregion


class dualCycleView:
    def __init__(self):
        # widgets mirror Otto/Diesel view so setWidgets works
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

    def updateView(self, cycle):
        cycle.units.set(SI=self.rdo_Metric.isChecked())
        logx = self.chk_LogAbcissa.isChecked()
        logy = self.chk_LogOrdinate.isChecked()
        xvar = self.cmb_Abcissa.currentText()
        yvar = self.cmb_Ordinate.currentText()

        if cycle.calculated:
            self.plot_cycle_XY(
                cycle, X=xvar, Y=yvar, logx=logx, logy=logy, mass=False, total=True
            )
            self.updateDisplayWidgets(Model=cycle)

    def print_summary(self, cycle):
        print('Cycle Summary for: ', cycle.cycleType)
        print('\tEfficiency: {:0.3f}%'.format(cycle.Eff))

    def get_summary(self, cycle):
        return ''

    def convertDataCol(self, cycle, data=None, colName='T', mass=False, total=False):
        UC = cycle.units
        n = cycle.air.n
        MW = cycle.air.MW
        TCF = 1.0 if UC.SI else UC.CF_T
        PCF = 1.0 if UC.SI else UC.CF_P
        hCF = 1.0 if UC.SI else UC.CF_e
        uCF = 1.0 if UC.SI else UC.CF_e
        sCF = 1.0 if UC.SI else UC.CF_s
        vCF = 1.0 if UC.SI else UC.CF_v
        nCF = 1.0 if UC.SI else UC.CF_n
        mCF = 1.0 if UC.SI else UC.CF_Mass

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
        if X == Y:
            return

        QTPlotting = True
        if self.ax is None:
            self.ax = plt.subplot()
            QTPlotting = False

        ax = self.ax
        ax.clear()
        ax.set_xscale('log' if logx else 'linear')
        ax.set_yscale('log' if logy else 'linear')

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

        ax.plot(XdataLC, YdataLC, color='k')
        ax.plot(XdataUC, YdataUC, color='g')

        cycle.units.setPlotUnits(SI=cycle.units.SI, mass=mass, total=total)
        ax.set_ylabel(cycle.lowerCurve.getAxisLabel(Y, Units=cycle.units), fontsize='large')
        ax.set_xlabel(cycle.lowerCurve.getAxisLabel(X, Units=cycle.units), fontsize='large')

        cycle.name = 'Dual Cycle'
        ax.set_title(cycle.name, fontsize='large')
        ax.tick_params(axis='both', which='both', direction='in', top=True, right=True, labelsize='large')

        from copy import deepcopy as dc
        state1 = dc(cycle.State1)
        state1.ConvertStateData(SI=cycle.getSI(), Units=cycle.units, n=cycle.air.n, MW=cycle.air.MW, mass=mass, total=total)
        state2 = dc(cycle.State2)
        state2.ConvertStateData(SI=cycle.getSI(), Units=cycle.units, n=cycle.air.n, MW=cycle.air.MW, mass=mass, total=total)
        state3 = dc(cycle.State3)
        state3.ConvertStateData(SI=cycle.getSI(), Units=cycle.units, n=cycle.air.n, MW=cycle.air.MW, mass=mass, total=total)
        state4 = dc(cycle.State4)
        state4.ConvertStateData(SI=cycle.getSI(), Units=cycle.units, n=cycle.air.n, MW=cycle.air.MW, mass=mass, total=total)
        state5 = dc(cycle.State5)
        state5.ConvertStateData(SI=cycle.getSI(), Units=cycle.units, n=cycle.air.n, MW=cycle.air.MW, mass=mass, total=total)

        ax.plot(state1.getVal(X), state1.getVal(Y), 'ko', markerfacecolor='w')
        ax.plot(state2.getVal(X), state2.getVal(Y), 'ko', markerfacecolor='w')
        ax.plot(state3.getVal(X), state3.getVal(Y), 'ko', markerfacecolor='w')
        ax.plot(state4.getVal(X), state4.getVal(Y), 'ko', markerfacecolor='w')
        ax.plot(state5.getVal(X), state5.getVal(Y), 'ko', markerfacecolor='w')

        if QTPlotting:
            self.canvas.draw()
        else:
            plt.show()

    def updateDisplayWidgets(self, Model=None):
        U = Model.units
        SI = U.SI

        self.lbl_THigh.setText('P3/P2:')
        self.lbl_TLow.setText('T Low ({})'.format(Model.units.TUnits))
        self.lbl_P0.setText('P0 ({})'.format(Model.units.PUnits))
        self.lbl_V0.setText('V0 ({})'.format(Model.units.VUnits))
        self.lbl_T1Units.setText(Model.units.TUnits)
        self.lbl_T2Units.setText(Model.units.TUnits)
        self.lbl_T3Units.setText(Model.units.TUnits)
        self.lbl_T4Units.setText(Model.units.TUnits)

        if Model.units.changed or Model.calculated:
            if Model.calculated:
                CFE = 1.0 if SI else U.CF_E
                CFP = 1.0 if SI else U.CF_P
                CFV = 1.0 if SI else U.CF_V

                self.le_THigh.setText('{:0.2f}'.format(Model.P3_over_P2))
                self.le_TLow.setText('{:0.2f}'.format(Model.T_initial if SI else U.T_KtoR(Model.T_initial)))
                self.le_P0.setText('{:0.2f}'.format(Model.p_initial * CFP))
                self.le_V0.setText('{:0.4f}'.format(Model.V_Cylinder * CFV))

                self.le_T1.setText('{:0.2f}'.format(Model.State1.T if SI else U.T_KtoR(Model.State1.T)))
                self.le_T2.setText('{:0.2f}'.format(Model.State2.T if SI else U.T_KtoR(Model.State2.T)))
                self.le_T3.setText('{:0.2f}'.format(Model.State3.T if SI else U.T_KtoR(Model.State3.T)))
                self.le_T4.setText('{:0.2f}'.format(Model.State4.T if SI else U.T_KtoR(Model.State4.T)))

                self.le_Efficiency.setText('{:0.3f}'.format(Model.Eff))
                self.le_PowerStroke.setText('{:0.3f}'.format(Model.air.n * Model.W_Power * CFE))
                self.le_CompressionStroke.setText('{:0.3f}'.format(Model.air.n * Model.W_Compression * CFE))
                self.le_HeatAdded.setText('{:0.3f}'.format(Model.air.n * Model.Q_In * CFE))
                self.lbl_PowerStrokeUnits.setText(Model.units.EUnits)
                self.lbl_CompressionStrokeUnits.setText(Model.units.EUnits)
                self.lbl_HeatInUnits.setText(Model.units.EUnits)
            else:
                CFE = 1 / U.CF_E if SI else U.CF_E
                CFP = 1 / U.CF_P if SI else U.CF_P
                CFV = 1 / U.CF_V if SI else U.CF_V

                t_initial = float(self.le_TLow.text())
                p_initial = float(self.le_P0.text())
                v_initial = float(self.le_V0.text())

                self.le_THigh.setText('1.5')  # default P3/P2
                self.le_TLow.setText('{:0.2f}'.format(U.T_RtoK(t_initial) if SI else U.T_KtoR(t_initial)))
                self.le_P0.setText('{:0.2f}'.format(p_initial * CFP))
                self.le_V0.setText('{:0.4f}'.format(v_initial * CFV))

            Model.units.changed = False
#endregion


def main():
    dc = dualCycleController()
    dc.set(T_0=540.0, P_0=1.0, p3_over_p2=1.5, cutoff=1.2, ratio=18.0, V_0=0.02, SI=False)
    dc.plot_cycle_XY(X='v', Y='P', total=True)


if __name__ == "__main__":
    app = qtw.QApplication(sys.argv)
    main()