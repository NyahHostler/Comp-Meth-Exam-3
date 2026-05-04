#region imports
import math
import numpy as np
from scipy.integrate import quad
from scipy.optimize import fsolve
from copy import deepcopy as dc
#endregion


#region class definitions
class StateDataForPlotting:
    """
    Lightweight container for storing thermodynamic property arrays used in plotting.
    """

    def __init__(self):
        self.T = []
        self.P = []
        self.h = []
        self.u = []
        self.s = []
        self.v = []

    def clear(self):
        # reset all stored property arrays
        self.T.clear()
        self.P.clear()
        self.h.clear()
        self.u.clear()
        self.s.clear()
        self.v.clear()

    def add(self, vals):
        # unpack and store a full state tuple
        T, P, u, h, s, v = vals
        self.T.append(T)
        self.P.append(P)
        self.h.append(h)
        self.u.append(u)
        self.s.append(s)
        self.v.append(v)

    def getAxisLabel(self, W='T', Units=None):
        # return formatted axis label based on selected property
        Units = Units if Units is not None else units()
        w = W.lower()
        if w == 't':
            return Units.TPlotUnits
        if w == 'h':
            return Units.hPlotUnits
        if w == 'u':
            return Units.uPlotUnits
        if w == 's':
            return Units.sPlotUnits
        if w == 'v':
            return Units.vPlotUnits
        if w == 'p':
            return Units.PPlotUnits

    def getDataCol(self, W='T'):
        # retrieve stored data column for plotting
        w = W.lower()
        if w == 't':
            return self.T
        if w == 'h':
            return self.h
        if w == 'u':
            return self.u
        if w == 's':
            return self.s
        if w == 'v':
            return self.v
        if w == 'p':
            return self.P


class stateProps:
    """
    Container for thermodynamic state properties:
    temperature, pressure, internal energy, enthalpy, entropy, and specific volume.
    """

    def __init__(self):
        self.name = None
        self.T = None
        self.P = None
        self.h = None
        self.u = None
        self.s = None
        self.v = None

    # scalar multiplication overload for property scaling
    def __mul__(self, other):
        if type(other) in (float, int):
            b = stateProps()
            b.T = self.T
            b.P = self.P
            b.h = self.h * other if self.h is not None else None
            b.u = self.u * other if self.u is not None else None
            b.s = self.s * other if self.s is not None else None
            b.v = self.v * other if self.v is not None else None
            b.name = self.name
            return b
        return NotImplemented

    # allow reverse multiplication (scalar * state)
    def __rmul__(self, other):
        return self * other

    # scalar division overload for property scaling
    def __truediv__(self, other):
        if type(other) in (float, int):
            b = stateProps()
            b.T = self.T
            b.P = self.P
            b.h = self.h / other if self.h is not None else None
            b.u = self.u / other if self.u is not None else None
            b.s = self.s / other if self.s is not None else None
            b.v = self.v / other if self.v is not None else None
            b.name = self.name
            return b
        return NotImplemented

    def ConvertStateData(self, SI=True, mass=False, total=False, n=1.0, MW=1.0, Units=None):
        # convert stored state values between SI and English units
        UC = Units if Units is not None else units()
        UC.set(SI=SI, mass=mass, total=total)

        mCF = 1.0 if SI else UC.CF_Mass
        TCF = 1.0 if SI else UC.CF_T
        PCF = 1.0 if SI else UC.CF_P
        vCF = 1.0 if SI else UC.CF_v
        uCF = 1.0 if SI else UC.CF_e
        hCF = 1.0 if SI else UC.CF_e
        sCF = 1.0 if SI else UC.CF_s
        nCF = 1.0 if SI else UC.CF_n

        if mass:
            # convert to per-mass basis
            mCF /= MW
            vCF /= MW
            uCF /= MW
            hCF /= MW
            sCF /= MW
        elif total:
            # convert to total system values
            vCF *= n * nCF
            uCF *= n * nCF
            hCF *= n * nCF
            sCF *= n * nCF

        # apply scaling to properties
        if self.P is not None:
            self.P *= PCF
        if self.T is not None:
            self.T *= TCF
        if self.h is not None:
            self.h *= hCF
        if self.u is not None:
            self.u *= uCF
        if self.v is not None:
            self.v *= vCF
        if self.s is not None:
            self.s *= sCF

    def getVal(self, name='T'):
        # return requested property value
        n = name.lower()
        if n == 't':
            return self.T
        if n == 'h':
            return self.h
        if n == 'u':
            return self.u
        if n == 's':
            return self.s
        if n == 'v':
            return self.v
        if n == 'p':
            return self.P

    def print(self, units=None):
        # formatted state output for debugging/display
        U = units if units is not None else units()
        if self.name is not None:
            print(self.name)
        print('v={:0.4f} {}'.format(self.v, U.vUnits))
        print('u={:0.4f} {}'.format(self.u, U.uUnits))
        print('h={:0.4f} {}'.format(self.h, U.hUnits))
        print('s={:0.4f} {}'.format(self.s, U.sUnits))


class units:
    """
    Unit system handler for SI/English conversions and plot labeling.
    """

    def __init__(self):
        self.SI = True

        # base unit strings
        self.sUnits = 'J/mol*k'
        self.uUnits = 'J/mol'
        self.vUnits = 'm^3/mol'
        self.VUnits = 'm^3'
        self.hUnits = self.uUnits
        self.mUnits = 'kg'
        self.TUnits = 'K'
        self.PUnits = 'Pa'
        self.EUnits = 'J'

        # conversion constants
        self.CF_E = 1.0 / 1055.06
        self.CF_Length = 3.28084
        self.CF_V = self.CF_Length ** 3.0
        self.CF_P = 1.0 / 101325
        self.CF_Mass = 2.20462
        self.CF_T = 9.0 / 5.0
        self.CF_n = 1 / 453.59
        self.CF_v = self.CF_V / self.CF_n
        self.CF_e = self.CF_E / self.CF_n
        self.CF_s = self.CF_e / (self.CF_n * self.CF_T)

        self.setPlotUnits()

    def set(self, SI=True, mass=False, total=False):
        # update unit system mode and labels
        self.changed = not self.SI == SI
        self.SI = SI

        if SI:
            self.sUnits = 'J/{}k'.format('' if total else ('kg*' if mass else 'mol*'))
            self.uUnits = 'J{}'.format('' if total else ('/kg' if mass else '/mol'))
            self.vUnits = 'm^3{}'.format('' if total else ('/kg' if mass else '/mol'))
            self.VUnits = 'm^3'
            self.hUnits = self.uUnits
            self.mUnits = 'kg'
            self.TUnits = 'K'
            self.PUnits = 'Pa'
            self.EUnits = 'J'
        else:
            self.sUnits = 'BTU/{}R'.format('' if total else ('lb*' if mass else 'lbmol*'))
            self.uUnits = 'BTU{}'.format('' if total else ('/lb' if mass else '/lbmol'))
            self.vUnits = 'ft^3{}'.format('' if total else ('/lb' if mass else '/lbmol'))
            self.VUnits = 'ft^3'
            self.hUnits = self.uUnits
            self.mUnits = 'lb'
            self.TUnits = 'R'
            self.PUnits = 'Atm'
            self.EUnits = 'Btu'

        self.setPlotUnits(SI=SI, mass=mass, total=total)

    def setPlotUnits(self, SI=True, mass=True, total=False):
        # configure axis labels for plots
        if SI:
            self.PPlotUnits = r'P $\left(Pa\right)$'
            self.TPlotUnits = r'T $\left(K\right)$'
            if total:
                self.sPlotUnits = r'S $\left(\frac{J}{K}\right)$'
                self.uPlotUnits = r'U $\left(J\right)$'
                self.hPlotUnits = r'H $\left(J\right)$'
                self.vPlotUnits = r'V $\left(m^3\right)$'
            elif mass:
                self.sPlotUnits = r's $\left(\frac{J}{kg*K}\right)$'
                self.uPlotUnits = r'u $\left(\frac{J}{kg}\right)$'
                self.hPlotUnits = r'h $\left(\frac{J}{kg}\right)$'
                self.vPlotUnits = r'v $\left(\frac{m^3}{kg}\right)$'
            else:
                self.sPlotUnits = r'$\bar{s} \left(\frac{J}{mol*K}\right)$'
                self.uPlotUnits = r'$\bar{u} \left(\frac{J}{mol}\right)$'
                self.hPlotUnits = r'$\bar{h} \left(\frac{J}{mol}\right)$'
                self.vPlotUnits = r'$\bar{v} \left(\frac{m^3}{mol}\right)$'
        else:
            self.PPlotUnits = r'P $\left(atm\right)$'
            self.TPlotUnits = r'T $\left(^{o}R\right)$'
            if total:
                self.sPlotUnits = r'S $\left(\frac{Btu}{^{o}R}\right)$'
                self.uPlotUnits = r'U $\left(Btu\right)$'
                self.hPlotUnits = r'H $\left(Btu\right)$'
                self.vPlotUnits = r'V $\left(ft^3\right)$'
            elif mass:
                self.sPlotUnits = r's $\left(\frac{Btu}{lb\cdot^{o}R}\right)$'
                self.uPlotUnits = r'u $\left(\frac{Btu}{lb}\right)$'
                self.hPlotUnits = r'h $\left(\frac{Btu}{lb}\right)$'
                self.vPlotUnits = r'v $\left(\frac{ft^3}{lb}\right)$'
            else:
                self.sPlotUnits = r'$\bar{s} \left(\frac{Btu}{lb_{mol}\cdot^{o}R}\right)$'
                self.uPlotUnits = r'$\bar{u} \left(\frac{Btu}{lb_{mol}}\right)$'
                self.hPlotUnits = r'$\bar{h} \left(\frac{Btu}{lb_{mol}}\right)$'
                self.vPlotUnits = r'$\bar{v} \left(\frac{ft^3}{lb_{mol}}\right)$'

    # temperature conversions
    def T_RtoK(self, T):
        return T * 5.0 / 9.0

    def T_FtoC(self, T):
        return (T - 32.0) * 5.0 / 9.0

    def T_RtoF(self, T):
        return T - 459.67

    def T_FtoK(self, T):
        return self.T_RtoK(self.T_FtoR(T))

    def T_CtoK(self, T):
        return T + 273.15

    def T_CtoF(self, T):
        return T * 9.0 / 5.0 + 32

    def T_KtoC(self, T):
        return T - 273.15

    def T_KtoR(self, T):
        return T * 9.0 / 5.0

    def T_FtoR(self, T):
        return T + 459.67


class air:
    def __init__(self):
        """
        Ideal-gas air model with reference state normalization.
        """
        self.RBar = 8.3145
        self.MW = 28.97
        self.R = self.RBar / self.MW

        # reference (standard) state definition
        self.StandardState = stateProps()
        self.StandardState.P = 101325.0
        self.StandardState.T = 273.15
        self.StandardState.v = self.RBar * self.StandardState.T / self.StandardState.P
        self.StandardState.u = 0.0
        self.StandardState.h = 0.0
        self.StandardState.s = 0.0

        self.State = stateProps()
        self.n = 1.0
        self.m = self.n * self.MW / 1000.0

    def cv(self, T):
        return self.cp(T) - self.RBar

    def cp(self, T):
        """
        Temperature-dependent ideal gas specific heat model for air.

        Returns molar cp in J/mol·K.
        """
        TLowRange = 1630.0
        a = 3.653 if T < TLowRange else 2.753
        b = -1.337E-3 if T < TLowRange else 0.002
        c = 3.294E-6 if T < TLowRange else -1.0E-6
        d = -1.913E-9 if T < TLowRange else 3.0E-10
        e = 0.2763E-12 if T < TLowRange else -3.0E-14
        return self.RBar * (a + b * T + c * T ** 2 + d * T ** 3 + e * T ** 4)

    def deltau(self, T1=None, T2=None):
        """
        Computes change in internal energy for ideal gas air.

        Δu = ∫ cv(T) dT between T1 and T2 (molar basis).
        """
        if T1 is None:
            T1 = self.StandardState.T
        if T2 is None:
            T2 = self.StandardState.T
        return quad(self.cv, T1, T2)[0]

    def deltah(self, T1=None, T2=None):
        """
        Computes the change in molar enthalpy for air treated as an ideal gas.

        Defined as:
            Δh = ∫(cp(T) dT) from T1 to T2

        Returns:
            float: Enthalpy change in J/mol
        """
        if T1 is None:
            T1 = self.StandardState.T
        if T2 is None:
            T2 = self.StandardState.T
        return quad(self.cp, T1, T2)[0]

    def deltas_tv(self, T1=None, T2=None, V1=None, V2=None):
        """
        Computes change in molar entropy for an ideal gas using (T, V) formulation.

        Relation used:
            Δs = ∫(cv(T)/T dT from T1 to T2) + R ln(V2/V1)
        """
        if T1 is None:
            T1 = self.StandardState.T
        if T2 is None:
            T2 = self.StandardState.T
        if V1 is None:
            V1 = self.StandardState.v
        if V2 is None:
            V2 = self.StandardState.v

        fn = lambda T: 0 if T == 0 else self.cv(T) / T
        deltaS = quad(fn, T1, T2)[0]
        deltaS += self.RBar * math.log(V2 / V1)
        return deltaS

    def deltas_tp(self, T1=None, T2=None, P1=None, P2=None):
        """
        Computes change in molar entropy for an ideal gas using (T, P) formulation.

        Relation used:
            Δs = ∫(cp(T)/T dT from T1 to T2) − R ln(P2/P1)
        """
        if T1 is None:
            T1 = self.StandardState.T
        if T2 is None:
            T2 = self.StandardState.T
        if P1 is None:
            P1 = self.StandardState.P
        if P2 is None:
            P2 = self.StandardState.P

        fn = lambda T: 0 if T == 0.0 else self.cp(T) / T
        deltaS = quad(fn, T1, T2)[0]
        deltaS += self.RBar * math.log(P1 / P2)
        return deltaS

    def set(self, P=None, T=None, v=None, h=None, u=None, s=None, name=None):
        """
        Defines the thermodynamic state by specifying any two independent properties
        and then computing all remaining properties.

        Inputs (SI units):
            P : Pressure [Pa]
            T : Temperature [K]
            v : Specific volume [m^3/mol]
            u : Internal energy [J/mol]
            h : Enthalpy [J/mol]
            s : Entropy [J/mol·K]
        """
        self.State.P = P
        self.State.T = T
        self.State.v = v
        self.State.h = h
        self.State.u = u
        self.State.s = s
        self.State.name = name

        if (T is None and P is None and u is None and v is None
                and h is None and s is None):
            return
        else:
            self.calc()
            return dc(self.State)

    def calc(self):
        """
        Solves for the complete thermodynamic state of ideal-gas air.

        Uses:
        - Ideal gas equation of state
        - Temperature-dependent cp(T), cv(T)
        - Reference-state integration for u, h, and s

        The method determines which two properties are specified and applies
        the appropriate solution pathway.
        """
        # Identify known property pair and solve remaining state variables.

        # region case 1. P, T specified
        if self.State.P is not None and self.State.T is not None:
            self.State.v = self.RBar * self.State.T / self.State.P
            self.State.u = self.deltau(T2=self.State.T)
            self.State.h = self.deltah(T2=self.State.T)
            self.State.s = self.deltas_tp(T2=self.State.T, P2=self.State.P)

        # region case 2. P, u specified
        elif self.State.P is not None and self.State.u is not None:
            fn = lambda T: self.deltau(T2=T[0]) - self.State.u
            r = fsolve(fn, np.array([50]))
            self.State.T = r[0]
            self.State.v = self.RBar * self.State.T / self.State.P
            self.State.h = self.deltah(T2=self.State.T)
            self.State.s = self.deltas_tp(T2=self.State.T, P2=self.State.P)

        # region case 3. P, v specified
        elif self.State.P is not None and self.State.v is not None:
            self.State.T = self.State.v * self.State.P / self.RBar
            self.State.v = self.RBar * self.State.T / self.State.P
            self.State.u = self.deltau(T2=self.State.T)
            self.State.h = self.deltah(T2=self.State.T)
            self.State.s = self.deltas_tp(T2=self.State.T, P2=self.State.P)

        # region case 4. P, h specified
        elif self.State.P is not None and self.State.h is not None:
            fn = lambda T: self.deltah(T2=T[0]) - self.State.h
            r = fsolve(fn, np.array([50]))
            self.State.T = r[0]
            self.State.v = self.RBar * self.State.T / self.State.P
            self.State.u = self.deltau(T2=self.State.T)
            self.State.s = self.deltas_tp(T2=self.State.T, P2=self.State.P)

        # region case 5. P, s specified
        elif self.State.P is not None and self.State.s is not None:
            fn = lambda T: self.deltas_tp(T2=T[0], P2=self.State.P) - self.State.s
            r = fsolve(fn, np.array([50]))
            self.State.T = r[0]
            self.State.v = self.RBar * self.State.T / self.State.P
            self.State.u = self.deltau(T2=self.State.T)
            self.State.h = self.deltah(T2=self.State.T)

        # region case 7. T, v specified
        elif self.State.T is not None and self.State.v is not None:
            self.State.P = self.State.T * self.RBar / self.State.v
            self.State.u = self.deltau(T2=self.State.T)
            self.State.h = self.deltah(T2=self.State.T)
            self.State.s = self.deltas_tp(T2=self.State.T, P2=self.State.P)

        # region case 9. T, s specified
        elif self.State.T is not None and self.State.s is not None:
            fn = lambda P: self.deltas_tp(T2=self.State.T, P2=P[0]) - self.State.s
            r = fsolve(fn, np.array([50]))
            self.State.P = r[0]
            self.State.v = self.RBar * self.State.T / self.State.P
            self.State.u = self.deltau(T2=self.State.T)
            self.State.h = self.deltah(T2=self.State.T)

        # region case 10. u, v specified
        elif self.State.u is not None and self.State.v is not None:
            fn = lambda T: self.deltau(T2=T[0]) - self.State.u
            r = fsolve(fn, np.array([50]))
            self.State.T = r[0]
            self.State.P = self.State.T * self.RBar / self.State.v
            self.State.h = self.deltah(T2=self.State.T)
            self.State.s = self.deltas_tp(T2=self.State.T, P2=self.State.P)

        # region case 12. u, s specified
        elif self.State.u is not None and self.State.s is not None:
            fn = lambda T: self.deltau(T2=T[0]) - self.State.u
            r = fsolve(fn, np.array([50]))
            self.State.T = r[0]
            fnP = lambda P: self.deltas_tp(T2=self.State.T, P2=P[0]) - self.State.s
            r = fsolve(fnP, np.array([50]))
            self.State.P = r[0]
            self.State.v = self.RBar * self.State.T / self.State.P
            self.State.h = self.deltah(T2=self.State.T)

        # region case 13. v, h specified
        elif self.State.v is not None and self.State.h is not None:
            fn = lambda T: self.deltah(T2=T[0]) - self.State.h
            r = fsolve(fn, np.array([50]))
            self.State.T = r[0]
            self.State.P = self.State.T * self.RBar / self.State.v
            self.State.u = self.deltau(T2=self.State.T)
            self.State.s = self.deltas_tp(T2=self.State.T, P2=self.State.P)

        # region case 14. v, s specified
        elif self.State.v is not None and self.State.s is not None:
            fn = lambda T: self.deltas_tv(T2=T[0], V2=self.State.v) - self.State.s
            r = fsolve(fn, np.array([50]))
            self.State.T = r[0]
            self.State.P = self.RBar * self.State.T / self.State.v
            self.State.h = self.deltah(T2=self.State.T)
            self.State.u = self.deltau(T2=self.State.T)

        # region case 15. h, s specified
        elif self.State.h is not None and self.State.s is not None:
            fn = lambda T: self.deltah(T2=T[0]) - self.State.h
            r = fsolve(fn, np.array([50]))
            self.State.T = r[0]
            fnP = lambda P: self.deltas_tp(T2=self.State.T, P2=P[0]) - self.State.s
            r = fsolve(fnP, np.array([50]))
            self.State.P = r[0]
            self.State.v = self.RBar * self.State.T / self.State.P
            self.State.u = self.deltau(T2=self.State.T)

    def getSummary_MassBasis(self, units=None):
        UC = units if units is not None else units()
        mCF = 1.0 if UC.SI else UC.CF_Mass
        TCF = 1.0 if UC.SI else UC.CF_T
        PCF = 1.0 if UC.SI else UC.CF_P
        vCF = 1.0 if UC.SI else UC.CF_V
        uCF = 1.0 if UC.SI else UC.CF_E
        hCF = 1.0 if UC.SI else UC.CF_E
        sCF = 1.0 if UC.SI else UC.CF_s

        stTmp = ''
        stTmp += 'T={:0.2f} {}\n'.format(self.State.T * TCF, UC.TUnits)
        stTmp += 'P={:0.3f} {}\n'.format(self.State.P * PCF / 1000.0, UC.PUnits)
        stTmp += 'v={:0.4f} {}\n'.format(self.State.v * vCF * 1000.0 / self.MW, UC.vUnits)
        stTmp += 'u={:0.4f} {}\n'.format(self.State.u * uCF / self.MW, UC.uUnits)
        stTmp += 'h={:0.4f} {}\n'.format(self.State.h * hCF / self.MW, UC.hUnits)
        stTmp += 's={:0.4f} {}'.format(self.State.s * sCF / self.MW, UC.sUnits)
        return stTmp

    def print_MassBasis(self):
        print(self.getSummary_MassBasis())

    def getSummary_Extensive(self, units=None):
        UC = units if units is not None else units()
        mCF = 1.0 if UC.SI else UC.CF_Mass
        TCF = 1.0 if UC.SI else UC.CF_T
        PCF = 1.0 if UC.SI else UC.CF_P
        vCF = 1.0 if UC.SI else UC.CF_V
        uCF = 1.0 if UC.SI else UC.CF_E
        hCF = 1.0 if UC.SI else UC.CF_E
        sCF = 1.0 if UC.SI else UC.CF_s

        stTmp = ''
        stTmp += 'T={:0.2f} {}\n'.format(self.n * self.State.T * TCF, UC.TUnits)
        stTmp += 'P={:0.3f} {}\n'.format(self.n * self.State.P * PCF / 1000.0, UC.PUnits)
        stTmp += 'v={:0.4f} {}\n'.format(self.n * self.State.v * vCF * 1000.0, UC.vUnits)
        stTmp += 'u={:0.4f} {}\n'.format(self.n * self.State.u * uCF, UC.uUnits)
        stTmp += 'h={:0.4f} {}\n'.format(self.n * self.State.h * hCF, UC.hUnits)
        stTmp += 's={:0.4f} {}'.format(self.n * self.State.s * sCF, UC.sUnits)
        return stTmp

    def print_Extensive(self):
        ext = self.State * self.n
        print('T={:0.2f} {}'.format(ext.T, 'K'))
        print('P={:0.3f} {}'.format(ext.P / 1000.0, 'kPa'))
        print('v={:0.4f} {}.'.format(ext.v, 'm^3'))
        print('u={:0.4f} {}'.format(ext.u, 'kJ'))
        print('h={:0.4f} {}'.format(ext.h, 'kJ'))
        print('s={:0.4f} {}'.format(ext.s, 'kJ/K'))

    # endregion

    def main():
        a = air()
        a.set(P=a.StandardState.P, T=200)
        a.print_Extensive()

    if __name__ == "__main__":
        main()