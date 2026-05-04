#region imports
from scipy.integrate import odeint
from scipy.optimize import minimize
import matplotlib.pyplot as plt
import numpy as np
import math
from PyQt5 import QtWidgets as qtw
from PyQt5 import QtCore as qtc
from PyQt5 import QtGui as qtg
# these imports are necessary for drawing a matplotlib graph on my GUI
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
#endregion

#region class definitions

#region specialized graphic items
class MassBlock(qtw.QGraphicsItem):
    """
    Custom QGraphicsItem representing a rigid mass block (e.g., vehicle body or lumped mass).

    This class handles:
    - Geometric representation of the mass
    - Tooltips for debugging/inspection
    - Transformation for placement in the scene
    """
    def __init__(self, CenterX, CenterY, width=30, height=10, parent=None,
                 pen=None, brush=None, name='CarBody', mass=10):
        super().__init__(parent)

        # Physical/scene position (center of the block)
        self.x = CenterX
        self.y = CenterY

        # Styling
        self.pen = pen
        self.brush = brush

        # Geometry
        self.width = width
        self.height = height
        self.top = self.y - self.height / 2
        self.left = self.x - self.width / 2
        self.rect = qtc.QRectF(self.left, self.top, self.width, self.height)

        # Metadata
        self.name = name
        self.mass = mass

        # Transformation used for rendering placement
        self.transformation = qtg.QTransform()

        # Tooltip for debugging / UI inspection
        stTT = self.name + "\nx={:0.3f}, y={:0.3f}\nmass = {:0.3f}".format(
            self.x, self.y, self.mass
        )
        self.setToolTip(stTT)

    def boundingRect(self):
        """
        Required by QGraphicsItem.
        Returns the outer bounds of the item for redraw/collision purposes.
        """
        return self.transformation.mapRect(self.rect)

    def paint(self, painter, option, widget=None):
        """
        Renders the rectangular mass block in the graphics scene.
        """
        self.transformation.reset()

        # Apply styling if provided
        if self.pen is not None:
            painter.setPen(self.pen)
        if self.brush is not None:
            painter.setBrush(self.brush)

        # Local coordinate rectangle centered at origin
        self.top = -self.height / 2
        self.left = -self.width / 2
        self.rect = qtc.QRectF(self.left, self.top, self.width, self.height)

        # Draw mass block
        painter.drawRect(self.rect)

        # Move item to world position
        self.transformation.translate(self.x, self.y)
        self.setTransform(self.transformation)
        self.transformation.reset()


class Wheel(qtw.QGraphicsItem):
    """
    Custom QGraphicsItem representing a wheel with an attached mass block.

    The wheel is drawn as a circle, and a secondary MassBlock is used
    to represent lumped wheel mass.
    """
    def __init__(self, CenterX, CenterY, radius=10, parent=None, pen=None,
                 wheelBrush=None, massBrush=None, name='Wheel', mass=10):
        super().__init__(parent)

        # Position
        self.x = CenterX
        self.y = CenterY

        # Styling
        self.pen = pen
        self.brush = wheelBrush

        # Geometry
        self.radius = radius
        self.rect = qtc.QRectF(self.x - self.radius, self.y - self.radius,
                               self.radius * 2, self.radius * 2)

        # Metadata
        self.name = name
        self.mass = mass

        # Transform for placement
        self.transformation = qtg.QTransform()

        # Tooltip info
        stTT = self.name + "\nx={:0.3f}, y={:0.3f}\nmass = {:0.3f}".format(
            self.x, self.y, self.mass
        )
        self.setToolTip(stTT)

        # Lumped mass representation of the wheel
        self.massBlock = MassBlock(
            CenterX, CenterY,
            width=2 * radius * 0.85,
            height=radius / 3,
            pen=pen,
            brush=massBrush,
            name="Wheel Mass",
            mass=mass
        )

    def boundingRect(self):
        """
        Required by QGraphicsItem.
        Defines bounding box for rendering/collision.
        """
        return self.transformation.mapRect(self.rect)

    def addToScene(self, scene):
        """
        Adds both wheel geometry and its mass representation to the scene.
        """
        scene.addItem(self)
        scene.addItem(self.massBlock)

    def paint(self, painter, option, widget=None):
        """
        Renders the wheel as a circle.
        """
        self.transformation.reset()

        # Apply styling
        if self.pen is not None:
            painter.setPen(self.pen)
        if self.brush is not None:
            painter.setBrush(self.brush)

        # Local circle centered at origin
        self.rect = qtc.QRectF(-self.radius, -self.radius,
                               self.radius * 2, self.radius * 2)

        # Draw wheel
        painter.drawEllipse(self.rect)

        # Translate to global position
        self.transformation.translate(self.x, self.y)
        self.setTransform(self.transformation)
        self.transformation.reset()
#endregion

#region MVC for quarter car model
class CarModel():
    """
    Quarter-car suspension model (Model component in MVC architecture).

    Simulates vehicle response using:
    - sprung mass (m1)
    - unsprung mass (m2)
    - spring/damper elements
    - tire stiffness
    """
    def __init__(self):
        self.results = []
        self.tmax = 3.0
        self.t = np.linspace(0, self.tmax, 200)
        self.tramp = 1.0
        self.angrad = 0.1
        self.ymag = 6.0 / (12 * 3.3)
        self.yangdeg = 45.0
        self.results = None

        # Default physical parameters
        self.m1 = 450.0
        self.m2 = 20.0
        self.c1 = 4500.0
        self.k1 = 15000.0
        self.k2 = 90000.0
        self.v = 120.0

        g = 9.81
        inch_to_m = 0.0254

        # Suspension travel limits (3"–6")
        delta_k1_min = 6.0 * inch_to_m
        delta_k1_max = 3.0 * inch_to_m
        self.mink1 = self.m1 * g / delta_k1_min
        self.maxk1 = self.m1 * g / delta_k1_max

        # Tire deflection limits (1.5"–0.75")
        delta_k2_min = 1.5 * inch_to_m
        delta_k2_max = 0.75 * inch_to_m
        self.mink2 = self.m2 * g / delta_k2_min
        self.maxk2 = self.m2 * g / delta_k2_max

        # Dynamic response variables
        self.accel = None
        self.accelMax = 0.0
        self.accelLim = 2.0
        self.SSE = 0.0

        # Force components
        self.Fk1 = None
        self.Fc1 = None
        self.Fk2 = None

#region class definitions

#region specialized graphic items
class CarView():
    """
    View component in MVC architecture for the quarter-car suspension model.

    Responsibilities:
    - Bind UI widgets to controller/model
    - Create and manage Matplotlib figures
    - Render simulation results (position, acceleration, forces)
    - Build and manage QGraphicsScene visualization
    """
    def __init__(self, args):
        # unpack MVC-provided widget groups
        self.input_widgets, self.display_widgets = args

        (self.le_m1, self.le_v, self.le_k1, self.le_c1,
         self.le_m2, self.le_k2, self.le_ang,
         self.le_tmax, self.chk_IncludeAccel) = self.input_widgets

        (self.gv_Schematic, self.chk_LogX, self.chk_LogY, self.chk_LogAccel,
         self.chk_ShowAccel, self.lbl_MaxMinInfo,
         self.layout_pos, self.layout_force) = self.display_widgets

        # ----------------------------
        # Position/acceleration plot
        # ----------------------------
        self.figure = Figure(tight_layout=True, frameon=True, facecolor='none')
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.layout_pos.addWidget(self.canvas)

        self.ax = self.figure.add_subplot()
        self.ax1 = self.ax.twinx()

        # ----------------------------
        # Force plot
        # ----------------------------
        self.figure_force = Figure(tight_layout=True, frameon=True, facecolor='none')
        self.canvas_force = FigureCanvasQTAgg(self.figure_force)
        self.layout_force.addWidget(self.canvas_force)

        self.ax_force = self.figure_force.add_subplot()

        # Build schematic scene
        self.buildScene()

    def updateView(self, model=None):
        """
        Pushes model state into UI widgets and refreshes plots.
        """
        self.le_m1.setText("{:0.2f}".format(model.m1))
        self.le_k1.setText("{:0.2f}".format(model.k1))
        self.le_c1.setText("{:0.2f}".format(model.c1))
        self.le_m2.setText("{:0.2f}".format(model.m2))
        self.le_k2.setText("{:0.2f}".format(model.k2))
        self.le_ang.setText("{:0.2f}".format(model.yangdeg))
        self.le_tmax.setText("{:0.2f}".format(model.tmax))

        stTmp = (
            "k1_min = {:0.2f}, k1_max = {:0.2f}\n"
            "k2_min = {:0.2f}, k2_max = {:0.2f}\n"
        ).format(model.mink1, model.maxk1, model.mink2, model.maxk2)

        stTmp += "SSE = {:0.2f}".format(model.SSE)
        self.lbl_MaxMinInfo.setText(stTmp)

        self.doPlot(model)
        self.doPlotForces(model)

    def buildScene(self):
        """
        Creates QGraphicsScene and adds schematic components.
        """
        self.scene = qtw.QGraphicsScene()
        self.scene.setObjectName("MyScene")
        self.scene.setSceneRect(-200, -200, 400, 400)

        self.gv_Schematic.setScene(self.scene)

        self.setupPensAndBrushes()

        # Vehicle components
        self.Wheel = Wheel(
            0, 50, 50,
            pen=self.penWheel,
            wheelBrush=self.brushWheel,
            massBrush=self.brushMass,
            name="Wheel"
        )

        self.CarBody = MassBlock(
            0, -70, 100, 30,
            pen=self.penWheel,
            brush=self.brushMass,
            name="Car Body",
            mass=150
        )

        self.Wheel.addToScene(self.scene)
        self.scene.addItem(self.CarBody)

    def setupPensAndBrushes(self):
        """
        Defines drawing styles for schematic elements.
        """
        self.penWheel = qtg.QPen(qtg.QColor("orange"))
        self.penWheel.setWidth(1)

        self.brushWheel = qtg.QBrush(qtg.QColor.fromHsv(35, 255, 255, 64))
        self.brushMass = qtg.QBrush(qtg.QColor(200, 200, 200, 128))

    def doPlot(self, model=None):
        """
        Plots vehicle body and wheel displacement (+ optional acceleration).
        """
        if model.results is None:
            return

        ax = self.ax
        ax1 = self.ax1
        QTPlotting = True

        ax.clear()
        ax1.clear()

        t = model.t
        ycar = model.results[:, 0]
        ywheel = model.results[:, 2]
        accel = model.accel

        # X scaling
        if self.chk_LogX.isChecked():
            ax.set_xlim(0.001, model.tmax)
            ax.set_xscale('log')
        else:
            ax.set_xlim(0.0, model.tmax)
            ax.set_xscale('linear')

        # Y scaling
        if self.chk_LogY.isChecked():
            ax.set_ylim(0.0001, max(ycar.max(), ywheel.max() * 1.05))
            ax.set_yscale('log')
        else:
            ax.set_ylim(0.0, max(ycar.max(), ywheel.max() * 1.05))
            ax.set_yscale('linear')

        # Position plots
        ax.plot(t, ycar, 'b-', label='Body Position')
        ax.plot(t, ywheel, 'r-', label='Wheel Position')

        # Acceleration overlay
        if self.chk_ShowAccel.isChecked():
            ax1.plot(t, accel, 'g-', label='Body Accel')
            ax1.axhline(y=accel.max(), color='orange')
            ax1.set_yscale('log' if self.chk_LogAccel.isChecked() else 'linear')

        ax.set_ylabel("Vertical Position (m)")
        ax.set_xlabel("time (s)")
        ax1.set_ylabel("Y'' (g)")

        ax.legend()
        ax.axvline(x=model.tramp)
        ax.axhline(y=model.ymag)

        ax.tick_params(axis='both', which='both', direction='in', top=True)
        ax1.tick_params(axis='both', which='both', direction='in', right=True)

        self.canvas.draw()

    def doPlotForces(self, model=None):
        """
        Plots suspension/tire force components.
        """
        if model is None or model.Fk1 is None:
            return

        ax = self.ax_force
        ax.clear()

        t = model.t

        ax.plot(t, model.Fk1, 'b-', label='Suspension Spring k1')
        ax.plot(t, model.Fc1, 'g-', label='Damper c1')
        ax.plot(t, model.Fk2, 'r-', label='Tire Spring k2')

        ax.set_xlabel("time (s)")
        ax.set_ylabel("Force (N)")
        ax.legend()

        ax.tick_params(axis='both', which='both',
                       direction='in', top=True, right=True)

        self.canvas_force.draw()


class CarController():
    """
    Controller component in MVC architecture.

    Responsibilities:
    - Read UI inputs
    - Run dynamic simulation (ODE solver)
    - Compute acceleration and forces
    - Perform optimization
    - Update model and trigger view refresh
    """
    def __init__(self, args):
        self.input_widgets, self.display_widgets = args

        (self.le_m1, self.le_v, self.le_k1, self.le_c1,
         self.le_m2, self.le_k2, self.le_ang,
         self.le_tmax, self.chk_IncludeAccel) = self.input_widgets

        (self.gv_Schematic, self.chk_LogX, self.chk_LogY, self.chk_LogAccel,
         self.chk_ShowAccel, self.lbl_MaxMinInfo,
         self.layout_pos, self.layout_force) = self.display_widgets

        self.model = CarModel()
        self.view = CarView(args)

        self.chk_IncludeAccel = self.chk_IncludeAccel

    def ode_system(self, X, t):
        """
        Defines quarter-car dynamic system ODEs.
        """
        if t < self.model.tramp:
            y = self.model.ymag * (t / self.model.tramp)
        else:
            y = self.model.ymag

        x1, x1dot, x2, x2dot = X

        x1ddot = (-self.model.k1 * (x1 - x2)
                  - self.model.c1 * (x1dot - x2dot)) / self.model.m1

        x2ddot = (self.model.k1 * (x1 - x2)
                  + self.model.c1 * (x1dot - x2dot)
                  - self.model.k2 * (x2 - y)) / self.model.m2

        return [x1dot, x1ddot, x2dot, x2ddot]

    def calculate(self, doCalc=True):
        """
        Reads UI inputs and updates model parameters.
        """
        self.model.m1 = float(self.le_m1.text())
        self.model.m2 = float(self.le_m2.text())
        self.model.c1 = float(self.le_c1.text())
        self.model.k1 = float(self.le_k1.text())
        self.model.k2 = float(self.le_k2.text())
        self.model.v = float(self.le_v.text())

        g = 9.81
        inch_to_m = 0.0254

        # stiffness bounds
        delta_k1_min = 6.0 * inch_to_m
        delta_k1_max = 3.0 * inch_to_m
        self.model.mink1 = self.model.m1 * g / delta_k1_min
        self.model.maxk1 = self.model.m1 * g / delta_k1_max

        delta_k2_min = 1.5 * inch_to_m
        delta_k2_max = 0.75 * inch_to_m
        self.model.mink2 = self.model.m2 * g / delta_k2_min
        self.model.maxk2 = self.model.m2 * g / delta_k2_max

        self.model.ymag = 6.0 / (12.0 * 3.3)
        self.model.yangdeg = float(self.le_ang.text())
        self.model.tmax = float(self.le_tmax.text())

        if doCalc:
            self.doCalc()

        self.SSE((self.model.k1, self.model.c1, self.model.k2), optimizing=False)
        self.view.updateView(self.model)

    def doCalc(self, doPlot=True, doAccel=True):
        """
        Runs ODE simulation and computes acceleration + forces.
        """
        v = 1000 * self.model.v / 3600.0
        self.model.angrad = self.model.yangdeg * math.pi / 180.0
        self.model.tramp = self.model.ymag / (math.sin(self.model.angrad) * v)

        self.model.t = np.linspace(0, self.model.tmax, 2000)
        ic = [0, 0, 0, 0]

        self.model.results = odeint(self.ode_system, ic, self.model.t)

        if doAccel:
            self.calcAccel()

        self.calcForces()

        if doPlot:
            self.doPlot()
            self.doPlotForces()

    def calcAccel(self):
        """
        Computes normalized acceleration from velocity derivative.
        """
        N = len(self.model.t)
        self.model.accel = np.zeros(N)

        vel = self.model.results[:, 1]

        for i in range(N):
            if i == N - 1:
                h = self.model.t[i] - self.model.t[i - 1]
                self.model.accel[i] = (vel[i] - vel[i - 1]) / (9.81 * h)
            else:
                h = self.model.t[i + 1] - self.model.t[i]
                self.model.accel[i] = (vel[i + 1] - vel[i]) / (9.81 * h)

        self.model.accelMax = self.model.accel.max()

    def calcForces(self):
        """
        Computes spring and damper force histories.
        """
        N = len(self.model.t)

        self.model.Fk1 = np.zeros(N)
        self.model.Fc1 = np.zeros(N)
        self.model.Fk2 = np.zeros(N)

        x1 = self.model.results[:, 0]
        x1dot = self.model.results[:, 1]
        x2 = self.model.results[:, 2]
        x2dot = self.model.results[:, 3]

        for i, t in enumerate(self.model.t):
            if t < self.model.tramp:
                y = self.model.ymag * (t / self.model.tramp)
            else:
                y = self.model.ymag

            self.model.Fk1[i] = self.model.k1 * (x1[i] - x2[i])
            self.model.Fc1[i] = self.model.c1 * (x1dot[i] - x2dot[i])
            self.model.Fk2[i] = self.model.k2 * (x2[i] - y)

    def OptimizeSuspension(self):
        """
        Optimizes suspension parameters using Nelder-Mead.
        """
        self.calculate(doCalc=False)
        x0 = np.array([self.model.k1, self.model.c1, self.model.k2])

        answer = minimize(self.SSE, x0, method='Nelder-Mead')

        self.model.k1, self.model.c1, self.model.k2 = answer.x
        self.view.updateView(self.model)

    def SSE(self, vals, optimizing=True):
        """
        Objective function: tracks displacement error + constraints.
        """
        k1, c1, k2 = vals

        self.model.k1 = k1
        self.model.c1 = c1
        self.model.k2 = k2

        self.doCalc(doPlot=False)

        SSE = 0.0

        for i in range(len(self.model.results[:, 0])):
            t = self.model.t[i]
            y = self.model.results[:, 0][i]

            if t < self.model.tramp:
                ytarget = self.model.ymag * (t / self.model.tramp)
            else:
                ytarget = self.model.ymag

            SSE += (y - ytarget) ** 2

        if optimizing:
            if k1 < self.model.mink1 or k1 > self.model.maxk1:
                SSE += 100.0
            if c1 < 10.0:
                SSE += 100.0
            if k2 < self.model.mink2 or k2 > self.model.maxk2:
                SSE += 100.0
            if (self.model.accelMax > self.model.accelLim and
                    self.chk_IncludeAccel.isChecked()):
                SSE += (self.model.accelMax - self.model.accelLim) ** 2

        self.model.SSE = SSE
        return SSE

    def doPlot(self):
        self.view.doPlot(self.model)

    def doPlotForces(self):
        self.view.doPlotForces(self.model)
#endregion
#endregion


def main():
    QCM = CarController()
    QCM.doCalc()


if __name__ == '__main__':
    main()