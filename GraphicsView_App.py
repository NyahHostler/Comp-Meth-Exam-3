# region imports
from GraphicsView_GUI import Ui_Form
import PyQt5.QtGui as qtg
import PyQt5.QtCore as qtc
import PyQt5.QtWidgets as qtw
import math
import sys
import numpy as np
import scipy as sp
from scipy import optimize


# endregion

#region class definitions

class RigidLink(qtw.QGraphicsItem):
    """
    Custom QGraphicsItem representing a rigid link between two points.

    This class is responsible for drawing a structural link in a graphics scene
    using a combination of path geometry, transformations, and bounding box
    management.

    Rendering approach:
    - The link is first constructed in a local coordinate system aligned with the x-axis
      (start at (0,0), end at (length,0)).
    - A QPainterPath is used to draw semicircular ends and the connecting body.
    - The item is then rotated and translated into world coordinates using a QTransform.

    This design ensures:
    - Correct geometric rendering regardless of orientation
    - Proper bounding box transformation for scene interaction (mouse hover, selection)
    """

    def __init__(self, stX, stY, enX, enY, radius=10, parent=None, pen=None, brush=None, name='RigidLink'):
        """
        Initializes a rigid link between two points.

        Parameters:
        stX, stY : float
            Start coordinates of the link
        enX, enY : float
            End coordinates of the link
        radius : float
            Radius of rounded link ends
        pen : QPen
            Outline styling
        brush : QBrush
            Fill styling
        name : str
            Identifier for debugging/UI
        """

        super().__init__(parent)

        # Store drawing parameters
        self.pen = pen
        self.brush = brush
        self.name = name

        # Endpoint coordinates
        self.startX = stX
        self.startY = stY
        self.endX = enX
        self.endY = enY

        # Geometry parameter
        self.radius = radius

        # Compute orientation and geometry
        self.angle = self.linkAngle()

        # Bounding rectangle in local coordinates
        self.rect = qtc.QRectF(-self.radius, -self.radius,
                               self.length + self.radius, self.radius)

        # Transformation used for rotation + translation into scene space
        self.transform = qtg.QTransform()
        self.transform.reset()

    def boundingRect(self):
        """
        Returns transformed bounding rectangle used by Qt for rendering and interaction.
        """
        return self.transform.mapRect(self.rect)

    def deltaY(self):
        """Returns vertical displacement between endpoints."""
        self.DY = self.endY - self.startY
        return self.DY

    def deltaX(self):
        """Returns horizontal displacement between endpoints."""
        self.DX = self.endX - self.startX
        return self.DX

    def linkLength(self):
        """Computes Euclidean length of the link."""
        self.length = math.sqrt(self.deltaX()**2 + self.deltaY()**2)
        return self.length

    def linkAngle(self):
        """
        Computes orientation angle of the link relative to the x-axis.
        """
        self.linkLength()
        if self.length == 0.0:
            self.angle = 0
        else:
            self.angle = math.acos(self.DX / self.length)
            self.angle *= -1 if (self.DY > 0) else 1
        return self.angle

    def paint(self, painter, option, widget=None):
        """
        Renders the rigid link using a QPainterPath.

        The link is drawn in local coordinates, then transformed into
        global scene coordinates using rotation and translation.
        """

        path = qtg.QPainterPath()

        # Geometry
        length = self.linkLength()
        angLink = self.linkAngle() * 180 / math.pi

        # End caps (rounded joints)
        rectSt = qtc.QRectF(-self.radius, -self.radius, 2*self.radius, 2*self.radius)
        rectEn = qtc.QRectF(self.length - self.radius, -self.radius,
                            2*self.radius, 2*self.radius)

        # Centerline (visual aid)
        centerLinePen = qtg.QPen()
        centerLinePen.setStyle(qtc.Qt.DashDotLine)

        r, g, b, a = self.pen.color().getRgb()
        centerLinePen.setColor(qtg.QColor(r, g, b, 128))
        centerLinePen.setWidth(1)

        painter.setPen(centerLinePen)
        painter.drawLine(qtc.QPointF(0, 0), qtc.QPointF(length, 0))

        # Build link shape
        path.arcMoveTo(rectSt, 90)
        path.arcTo(rectSt, 90, 180)
        path.lineTo(self.length, self.radius)
        path.arcMoveTo(rectEn, 270)
        path.arcTo(rectEn, 270, 180)
        path.lineTo(0, -self.radius)

        if self.pen is not None:
            painter.setPen(self.pen)
        if self.brush is not None:
            painter.setBrush(self.brush)

        painter.drawPath(path)

        # Pivot markers
        pivotStart = qtc.QRectF(-self.radius/6, -self.radius/6,
                                self.radius/3, self.radius/3)
        pivotEnd = qtc.QRectF(self.length - self.radius/6, -self.radius/6,
                              self.radius/3, self.radius/3)

        painter.drawEllipse(pivotStart)
        painter.drawEllipse(pivotEnd)

        # Update bounding box
        self.rect = qtc.QRectF(-self.radius, -self.radius,
                               self.length + 2*self.radius, 2*self.radius)

        # Apply transformation (rotate then translate)
        self.transform.reset()
        self.transform.translate(self.startX, self.startY)
        self.transform.rotate(-angLink)
        self.setTransform(self.transform)
        self.transform.reset()