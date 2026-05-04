#region imports
import math
from PyQt5 import QtWidgets as qtw
from PyQt5 import QtCore as qtc
from PyQt5 import QtGui as qtg
from GraphicsView_App import RigidLink, RigidPivotPoint, RigidRoller
#endregion

#region class definitions
class Position():
    """
    Simple 3D vector / point class.

    Supports basic vector arithmetic, parsing, and geometric utilities.
    Intended for use in structural geometry (nodes, links, truss layout).
    """
    def __init__(self, pos=None, x=None, y=None, z=None):
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0

        # Initialize from tuple if provided
        if pos is not None:
            self.x, self.y, self.z = pos

        # Override individual components if provided
        self.x = self.x if x is None else x
        self.y = self.y if y is None else y
        self.z = self.z if z is None else z

    # region operator overloads
    def __eq__(self, other):
        """Equality check between two Position objects."""
        return (self.x == other.x) and (self.y == other.y) and (self.z == other.z)

    def __add__(self, other):
        """Vector addition."""
        return Position((self.x + other.x, self.y + other.y, self.z + other.z))

    def __iadd__(self, other):
        """In-place addition (scalar or vector)."""
        if other in (float, int):
            self.x += other
            self.y += other
            self.z += other
            return self
        if isinstance(other, Position):
            self.x += other.x
            self.y += other.y
            self.z += other.z
            return self

    def __sub__(self, other):
        """Vector subtraction."""
        return Position((self.x - other.x, self.y - other.y, self.z - other.z))

    def __isub__(self, other):
        """In-place subtraction (scalar or vector)."""
        if other in (float, int):
            self.x -= other
            self.y -= other
            self.z -= other
            return self
        if isinstance(other, Position):
            self.x -= other.x
            self.y -= other.y
            self.z -= other.z
            return self

    def __mul__(self, other):
        """Scalar or element-wise multiplication."""
        if other in (float, int):
            return Position((self.x * other, self.y * other, self.z * other))
        if isinstance(other, Position):
            return Position((self.x * other.x, self.y * other.y, self.z * other.z))

    def __rmul__(self, other):
        """Right-hand scalar multiplication."""
        return self * other

    def __imul__(self, other):
        """In-place scalar multiplication."""
        if other in (float, int):
            self.x *= other
            self.y *= other
            self.z *= other
            return self

    def __truediv__(self, other):
        """Scalar division."""
        if other in (float, int):
            return Position((self.x / other, self.y / other, self.z / other))

    def __idiv__(self, other):
        """In-place scalar division."""
        if other in (float, int):
            self.x /= other
            self.y /= other
            self.z /= other
            return self
    # endregion

    def set(self, strXYZ=None, tupXYZ=None):
        """
        Set position from either a string or tuple representation.
        """
        if strXYZ is not None:
            cells = strXYZ.replace('(', '').replace(')', '').strip().split(',')
            x, y, z = float(cells[0]), float(cells[1]), float(cells[2])
            self.x = float(x)
            self.y = float(y)
            self.z = float(z)

        elif tupXYZ is not None:
            x, y, z = tupXYZ
            self.x = float(x)
            self.y = float(y)
            self.z = float(z)

    def getTup(self):
        """Return position as a tuple."""
        return (self.x, self.y, self.z)

    def getStr(self, nPlaces=3):
        """Return formatted string representation of the position."""
        return '{}, {}, {}'.format(round(self.x, nPlaces),
                                   round(self.y, nPlaces),
                                   round(self.z, nPlaces))

    def mag(self):
        """Return vector magnitude."""
        return (self.x**2 + self.y**2 + self.z**2) ** 0.5

    def normalize(self):
        """Normalize vector in-place."""
        l = self.mag()
        if l <= 0.0:
            return
        self.__idiv__(l)

    def getAngleRad(self):
        """Return angle of vector in radians (XY plane projection)."""
        l = self.mag()
        if l <= 0.0:
            return 0
        if self.y >= 0.0:
            return math.acos(self.x / l)
        return 2.0 * math.pi - math.acos(self.x / l)

    def getAngleDeg(self):
        """Return angle of vector in degrees."""
        return 180.0 / math.pi * self.getAngleRad()


class Rectangle():
    """Simple bounding rectangle utility class."""
    def __init__(self, top=None, left=None, bottom=None, right=None):
        self.top = 0 if top is None else top
        self.left = 0 if left is None else left
        self.bottom = 0 if bottom is None else bottom
        self.right = 0 if right is None else right

    def height(self):
        """Return rectangle height."""
        return self.top - self.bottom

    def width(self):
        """Return rectangle width."""
        return self.right - self.left

    def centerY(self):
        """Return Y-coordinate of rectangle center."""
        return self.bottom + self.height() / 2.0

    def centerX(self):
        """Return X-coordinate of rectangle center."""
        return self.left + self.width() / 2.0


class Material():
    """Material property container for structural analysis."""
    def __init__(self, uts=None, ys=None, modulus=None, staticFactor=None):
        self.uts = uts              # Ultimate tensile strength
        self.ys = ys                # Yield strength
        self.E = modulus            # Young's modulus
        self.staticFactor = staticFactor


class Node():
    """Truss node with position and graphical representation."""
    def __init__(self, name=None, position=None):
        self.name = name
        self.position = position if position is not None else Position()

        # Graphics representation of node
        self.graphic = RigidPivotPoint(self.position.x, self.position.y, 10, 30)

        self.reaction_force = 0.0
        self.support_type = 'none'

    def __eq__(self, other):
        """Node equality based on name and position."""
        if self.name != other.name:
            return False
        if self.position != other.position:
            return False
        return True


class Link():
    """Truss link (structural member) connecting two nodes."""
    def __init__(self, name="", node1="1", node2="2",
                 length=None, angleRad=None,
                 material="steel", width=0.05, thickness=0.01):

        self.name = name
        self.node1_Name = node1
        self.node2_Name = node2
        self.length = length
        self.angleRad = angleRad

        # Geometric/material properties
        self.material = material
        self.width = width
        self.thickness = thickness
        self.area = self.width * self.thickness

        # Assign density based on material type
        mat_lower = (self.material or "").lower()
        self.density = 2700.0 if "al" in mat_lower else 7850.0

        self.weight = 0.0

        # Graphical representation
        self.graphic = RigidLink(0, 0, 1, 1)
        self.graphic.name = name

    def __eq__(self, other):
        """Link equality based on connectivity and geometry."""
        if self.node1_Name != other.node1_Name:
            return False
        if self.node2_Name != other.node2_Name:
            return False
        if self.length != other.length:
            return False
        if self.angleRad != other.angleRad:
            return False
        return True

    def set(self, node1=None, node2=None, length=None, angleRad=None):
        """Update link connectivity and geometry."""
        self.node1_Name = node1
        self.node2_Name = node2
        self.length = length
        self.angleRad = angleRad

    def compute_weight(self):
        """Compute self-weight of link (Newtons)."""
        if self.length is None:
            self.weight = 0.0
        else:
            volume = self.area * self.length
            mass = self.density * volume
            self.weight = mass * 9.81


class TrussModel():
    """Container for full truss system (nodes, links, and geometry)."""
    def __init__(self):
        self.title = None
        self.links = []
        self.nodes = []
        self.material = Material()
        self.rct = Rectangle()

    def getNode(self, name):
        """Return node object by name."""
        for n in self.nodes:
            if n.name == name:
                return n

    def getCenterPt(self):
        """
        Compute bounding rectangle that encloses all nodes in the truss.
        """
        rct = Rectangle()
        rct.left = self.nodes[0].position.x
        rct.right = self.nodes[0].position.x
        rct.top = self.nodes[0].position.y
        rct.bottom = self.nodes[0].position.y

        for n in self.nodes:
            if rct.left > n.position.x:
                rct.left = n.position.x
            if rct.right < n.position.x:
                rct.right = n.position.x
            if rct.top < n.position.y:
                rct.top = n.position.y
            if rct.bottom > n.position.y:
                rct.bottom = n.position.y

        self.rct = rct

#region class definitions
class TrussView():
    """
    View component of the Truss MVC system.

    Responsible for:
    - Rendering the truss in a QGraphicsScene
    - Managing UI display widgets (report + link info fields)
    - Drawing nodes, links, labels, and grid background
    - Visualizing computed structural results
    """
    def __init__(self):
        self.scene = qtw.QGraphicsScene()

        # UI text fields for highlighting longest link information
        self.le_LongLinkName = qtw.QLineEdit()
        self.le_LongLinkNode1 = qtw.QLineEdit()
        self.le_LongLinkNode2 = qtw.QLineEdit()
        self.le_LongLinkLength = qtw.QLineEdit()

        # Text report output area
        self.te_Report = qtw.QTextEdit()

        # Graphics view container
        self.gv = qtw.QGraphicsView()

        # Pen used for drawing truss links
        self.penLink = qtg.QPen(qtg.QColor("orange"))
        self.penLink.setWidth(1)

        # Pen used for drawing nodes
        self.penNode = qtg.QPen(qtc.Qt.darkBlue)
        self.penNode.setStyle(qtc.Qt.SolidLine)
        self.penNode.setWidth(1)

        # Pen used for labels (text annotations)
        self.penLabel = qtg.QPen(qtc.Qt.darkMagenta)
        self.penLabel.setStyle(qtc.Qt.SolidLine)
        self.penLabel.setWidth(1)

        # Pen used for background grid lines (light transparent style)
        self.penGridLines = qtg.QPen()
        self.penGridLines.setWidth(1)
        self.penGridLines.setColor(qtg.QColor.fromHsv(197, 144, 228, alpha=50))

        # Brushes for graphical elements
        self.brushLink = qtg.QBrush(qtg.QColor.fromHsv(35, 255, 255, 64))
        self.brushPivot = qtg.QBrush(qtg.QColor.fromRgb(215, 215, 215, alpha=128))
        self.brushFill = qtc.Qt.darkRed
        self.brushNode = qtg.QBrush(qtg.QColor.fromCmyk(0, 0, 255, 0, alpha=100))
        self.brushGrid = qtg.QBrush(qtg.QColor.fromHsv(87, 98, 245, alpha=128))

    def setDisplayWidgets(self, args):
        """
        Connect external UI widgets to the view layer and attach scene.
        """
        self.te_Report = args[0]
        self.le_LongLinkName = args[1]
        self.le_LongLinkNode1 = args[2]
        self.le_LongLinkNode2 = args[3]
        self.le_LongLinkLength = args[4]
        self.gv = args[5]
        self.gv.setScene(self.scene)

    def displayReport(self, truss=None):
        """
        Generate and display a textual structural report including:
        - Material properties
        - Link summary table
        - Longest link identification
        """
        st = '\tTruss Design Report\n'
        st += 'Title:  {}\n'.format(truss.title)
        st += 'Static Factor of Safety:  {:0.2f}\n'.format(truss.material.staticFactor)
        st += 'Ultimate Strength:  {:0.2f}\n'.format(truss.material.uts)
        st += 'Yield Strength:  {:0.2f}\n'.format(truss.material.ys)
        st += 'Modulus of Elasticity:  {:0.2f}\n'.format(truss.material.E)

        st += '_____________Link Summary________________\n'
        st += 'Link\t(1)\t(2)\tLength\tAngle\n'

        longest = None

        for l in truss.links:
            # Track longest link in system
            if longest is None or (l.length is not None and l.length > longest.length):
                longest = l

            st += '{}\t{}\t{}\t{:0.2f}\t{:0.2f}\n'.format(
                l.name, l.node1_Name, l.node2_Name,
                l.length if l.length is not None else 0.0,
                l.angleRad if l.angleRad is not None else 0.0
            )

        self.te_Report.setText(st)

        # Display longest link details in UI fields
        if longest is not None:
            self.le_LongLinkName.setText(longest.name)
            self.le_LongLinkLength.setText("{:0.2f}".format(longest.length))
            self.le_LongLinkNode1.setText(longest.node1_Name)
            self.le_LongLinkNode2.setText(longest.node2_Name)

    def buildScene(self, truss=None):
        """
        Build full graphical scene including grid, nodes, and links.
        """
        truss.getCenterPt()
        rct = truss.rct

        # Add padding around geometry
        rct.left -= 50
        rct.right += 50
        rct.top += 50
        rct.bottom -= 50

        self.scene.clear()

        # Draw background grid and structural elements
        self.drawAGrid(
            DeltaX=10, DeltaY=10,
            Height=abs(rct.height()), Width=abs(rct.width()),
            CenterX=0, CenterY=0
        )

        self.drawNodes(truss=truss)

    def drawAGrid(self, DeltaX=10, DeltaY=10, Height=320, Width=180,
                  CenterX=120, CenterY=60):
        """
        Draws a reference grid for spatial visualization of the truss.
        """
        Pen = self.penGridLines
        Brush = self.brushGrid

        height = self.scene.sceneRect().length() if Height is None else Height
        width = self.scene.sceneRect().width() if Width is None else Width

        left = self.scene.sceneRect().left() if CenterX is None else (CenterX - width / 2.0)
        right = self.scene.sceneRect().right() if CenterX is None else (CenterX + width / 2.0)
        top = -1.0 * self.scene.sceneRect().top() if CenterY is None else (CenterY - height / 2.0)
        bottom = -1.0 * self.scene.sceneRect().bottom() if CenterY is None else (CenterY + height / 2.0)

        Dx = DeltaX
        Dy = DeltaY

        pen = qtg.QPen() if Pen is None else Pen

        # Optional grid background fill
        if Brush is not None:
            rect = qtw.QGraphicsRectItem(left, top, width, height)
            rect.setBrush(Brush)
            rect.setPen(pen)
            self.scene.addItem(rect)

        # Vertical grid lines
        x = left
        while x <= right:
            lVert = qtw.QGraphicsLineItem(x, top, x, bottom)
            lVert.setPen(pen)
            self.scene.addItem(lVert)
            x += Dx

        # Horizontal grid lines
        y = bottom
        while y >= top:
            lHor = qtw.QGraphicsLineItem(left, y, right, y)
            lHor.setPen(pen)
            self.scene.addItem(lHor)
            y -= Dy

    def drawLinks(self, truss=None):
        """
        Render all truss links and attach tooltips including computed weight.
        """
        try:
            scene = self.scene
            truss.getCenterPt()
            rct = truss.rct
            offset = Position(x=rct.centerX(), y=rct.centerY())

            for l in truss.links:
                n1 = truss.getNode(l.node1_Name)
                n2 = truss.getNode(l.node2_Name)

                if n1 is None or n2 is None:
                    print(f"Warning: Skipping link {l.name} - nodes not found")
                    continue

                # Create graphical link object with coordinate transformation
                l.graphic = RigidLink(
                    n1.position.x - offset.x, -(n1.position.y - offset.y),
                    n2.position.x - offset.x, -(n2.position.y - offset.y),
                    radius=3, pen=self.penLink, brush=self.brushLink,
                    name="link name = " + l.name
                )

                # Tooltip includes structural and physical properties
                st = f'link name = {l.name}\n'
                st += f'nodes: {l.node1_Name} - {l.node2_Name}\n'
                st += f'material: {l.material}\n'
                st += f'width = {l.width:.3f} m, thickness = {l.thickness:.3f} m\n'
                st += f'length = {l.length:.3f} m\n'
                st += f'weight ≈ {l.weight:.1f} N'
                l.graphic.setToolTip(st)

                scene.addItem(l.graphic)

        except Exception as e:
            print(f"\n\nERROR in drawLinks: {e}")
            import traceback
            traceback.print_exc()

    def drawNodes(self, truss=None, scene=None):
        """
        Render all nodes in the truss with appropriate support symbols and labels.
        """
        try:
            truss.getCenterPt()
            rct = truss.rct
            offset = Position(x=rct.centerX(), y=rct.centerY())

            for n in truss.nodes:
                x = n.position.x - offset.x
                y = (n.position.y - offset.y)

                toolTip = f"Node: {n.name}"

                # Add support reaction info if applicable
                if hasattr(n, 'support_type') and n.support_type in ['pin', 'roller']:
                    toolTip += f"\nSupport: {n.support_type}"
                    toolTip += f"\nVertical Load: {n.reaction_force:.2f} N"

                name_lower = n.name.lower()

                # Choose correct graphical representation based on support type
                if name_lower == 'left':
                    n.graphic = RigidPivotPoint(x, -y, 10, 18,
                                                brush=self.brushPivot,
                                                name=n.name)
                elif name_lower == 'right':
                    n.graphic = RigidRoller(x, -y, 10, 18,
                                            brush=self.brushPivot,
                                            name=n.name)
                else:
                    continue

                n.graphic.setToolTip(toolTip)
                self.scene.addItem(n.graphic)

                # Label node in scene
                self.drawALabel(x=x - 5, y=y + 15, str=n.name, pen=self.penLabel)

        except Exception as e:
            print(f"\n\nERROR in drawNodes: {e}")
            import traceback
            traceback.print_exc()

    def drawALabel(self, x, y, str='', pen=None, brush=None, tip=None):
        """
        Draw text label at a given coordinate in the scene.
        """
        scene = self.scene
        lbl = qtw.QGraphicsTextItem(str)

        w = lbl.boundingRect().width()
        h = lbl.boundingRect().height()

        lbl.setX(x - w / 2.0)
        lbl.setY(-y - h / 2.0)

        if tip is not None:
            lbl.setToolTip(tip)
        if pen is not None:
            lbl.setDefaultTextColor(pen.color())

        if brush is not None:
            bkg = qtw.QGraphicsRectItem(lbl.x(), lbl.y(), w, h)
            bkg.setBrush(brush)
            outlinePen = qtg.QPen(brush.color())
            bkg.setPen(outlinePen)
            scene.addItem(bkg)

        scene.addItem(lbl)

    def drawACircle(self, centerX, centerY, Radius, angle=0,
                    brush=None, pen=None, name=None, tooltip=None):
        """
        Draw a circular graphical element in the scene.
        """
        scene = self.scene
        ellipse = qtw.QGraphicsEllipseItem(
            centerX - Radius, -1.0 * (centerY + Radius),
            2 * Radius, 2 * Radius
        )

        if pen is not None:
            ellipse.setPen(pen)
        if brush is not None:
            ellipse.setBrush(brush)
        if name is not None:
            ellipse.setData(0, name)
        if tooltip is not None:
            ellipse.setToolTip(tooltip)

        scene.addItem(ellipse)


class TrussController():
    """
    Controller component of the Truss MVC system.

    Handles:
    - File parsing and model construction
    - Link geometry and weight calculations
    - Reaction force estimation
    - Communication between model and view
    """
    def __init__(self):
        self.truss = TrussModel()
        self.view = TrussView()

    def getScene(self):
        """Return QGraphicsScene from view."""
        return self.view.scene

    def ImportFromFile(self, data):
        """
        Parse input file and construct full truss model.
        """
        try:
            self.truss = TrussModel()

            for L in data:
                L = L.strip()

                if L == "" or L.lstrip().startswith('#'):
                    continue

                Cells = L.split(',')

                if len(Cells) <= 1:
                    continue

                key = Cells[0].strip().lower()

                if 'title' in key:
                    self.truss.title = Cells[1].strip().strip("'\"")

                elif 'material' in key:
                    sut = float(Cells[1].strip())
                    sy = float(Cells[2].strip())
                    E = float(Cells[3].strip())
                    self.truss.material = Material(uts=sut, ys=sy, modulus=E)

                elif 'static' in key:
                    sf = float(Cells[1].strip())
                    self.truss.material.staticFactor = sf

                elif 'node' in key:
                    name = Cells[1].strip()
                    x = float(Cells[2].strip())
                    y = float(Cells[3].strip())
                    self.truss.nodes.append(Node(name=name,
                                                 position=Position(x=x, y=y)))

                elif 'link' in key:
                    name = Cells[1].strip()
                    n1 = Cells[2].strip()
                    n2 = Cells[3].strip()

                    if len(Cells) >= 7:
                        material = Cells[4].strip()
                        width = float(Cells[5].strip())
                        thickness = float(Cells[6].strip())
                    else:
                        material = "steel"
                        width = 0.05
                        thickness = 0.01

                    self.truss.links.append(
                        Link(name=name, node1=n1, node2=n2,
                             material=material, width=width, thickness=thickness)
                    )

            print("Calling calcLinkVals...")
            self.calcLinkVals()
            print("Calling displayReport...")
            self.displayReport()
            print("Calling drawTruss...")
            self.drawTruss()
            print("Done!")

        except Exception as e:
            print(f"\n\nERROR in ImportFromFile: {e}")
            import traceback
            traceback.print_exc()

    def hasNode(self, name):
        """Check if node exists in truss."""
        for n in self.truss.nodes:
            if n.name == name:
                return True
        return False

    def addNode(self, node):
        self.truss.nodes.append(node)

    def getNode(self, name):
        for n in self.truss.nodes:
            if n.name == name:
                return n

    def addLink(self, link):
        self.truss.links.append(link)

    def calcLinkVals(self):
        """
        Compute link geometry (length, angle) and weight.
        """
        for l in self.truss.links:
            n1 = None
            n2 = None

            if self.hasNode(l.node1_Name):
                n1 = self.getNode(l.node1_Name)
            if self.hasNode(l.node2_Name):
                n2 = self.getNode(l.node2_Name)

            if n1 is not None and n2 is not None:
                r = n2.position - n1.position
                l.length = r.mag()
                l.angleRad = r.getAngleRad()
                l.compute_weight()

        self.calculate_node_loads()

    def calculate_node_loads(self):
        """
        Compute approximate reaction forces at supports using static equilibrium.
        """
        total_weight = sum(link.weight for link in self.truss.links)

        left_node = None
        right_node = None

        for n in self.truss.nodes:
            if n.name.lower() == 'left':
                left_node = n
            elif n.name.lower() == 'right':
                right_node = n

        if left_node is None or right_node is None:
            return

        total_moment_x = 0

        for link in self.truss.links:
            n1 = self.getNode(link.node1_Name)
            n2 = self.getNode(link.node2_Name)

            if n1 and n2:
                link_com_x = (n1.position.x + n2.position.x) / 2
                total_moment_x += link.weight * link_com_x

        span = right_node.position.x - left_node.position.x

        if abs(span) > 0.001:
            moment_arm_sum = total_moment_x - left_node.position.x * total_weight
            R_right = moment_arm_sum / span
            R_left = total_weight - R_right
        else:
            R_left = total_weight / 2
            R_right = total_weight / 2

        left_node.reaction_force = R_left
        right_node.reaction_force = R_right
        left_node.support_type = 'pin'
        right_node.support_type = 'roller'

    def setDisplayWidgets(self, args):
        """Attach UI widgets to the view layer."""
        self.view.setDisplayWidgets(args)

    def displayReport(self):
        """Send formatted report to the view."""
        self.view.displayReport(truss=self.truss)

    def drawTruss(self):
        """Trigger full truss rendering (grid + links + nodes)."""
        self.view.buildScene(truss=self.truss)
        self.view.drawLinks(truss=self.truss)
#endregion