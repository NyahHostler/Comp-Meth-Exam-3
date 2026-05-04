#region imports
import math
import random as rnd
from datetime import datetime
from copy import deepcopy as dc
#endregion


#region class definitions
class Position():
    """
    Position in 3D space.

    This class holds x, y, z coordinates and supports basic vector
    arithmetic (add, subtract, scalar multiply/divide) using operator
    overloading.
    """

    def __init__(self, pos=None, x=None, y=None, z=None):
        """
        Initialize a Position object.

        Parameters
        ----------
        pos : tuple or None
            Tuple (x, y, z) with coordinates.
        x : float or None
            x-coordinate.
        y : float or None
            y-coordinate.
        z : float or None
            z-coordinate.
        """
        # set default values
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0

        # unpack position from a tuple if given
        if pos is not None:
            self.x, self.y, self.z = pos

        # override the x,y,z defaults if they are given as arguments
        self.x = x if x is not None else self.x
        self.y = y if y is not None else self.y
        self.z = z if z is not None else self.z

    # region operator overloads $NEW$ 4/7/21
    def __add__(self, other):
        """
        Add two Position objects component-wise.

        Returns
        -------
        Position
        """
        return Position((self.x + other.x, self.y + other.y, self.z + other.z))

    def __iadd__(self, other):
        """
        In-place addition (+=) for Position or scalar.
        """
        if type(other) in (float, int):
            self.x += other
            self.y += other
            self.z += other
            return self
        if type(other) == Position:
            self.x += other.x
            self.y += other.y
            self.z += other.z
            return self
        return self

    def __sub__(self, other):
        """
        Subtract two Position objects component-wise.

        Returns
        -------
        Position
        """
        return Position((self.x - other.x, self.y - other.y, self.z - other.z))

    def __isub__(self, other):
        """
        In-place subtraction (-=) for Position or scalar.
        """
        if type(other) in (float, int):
            self.x -= other
            self.y -= other
            self.z -= other
            return self
        if type(other) == Position:
            self.x -= other.x
            self.y -= other.y
            self.z -= other.z
            return self
        return self

    def __mul__(self, other):
        """
        Multiply by scalar or element-wise multiply by another Position.

        Returns
        -------
        Position
        """
        if type(other) in (float, int):
            return Position((self.x * other, self.y * other, self.z * other))
        if type(other) is Position:
            return Position((self.x * other.x, self.y * other.y, self.z * other.z))
        return NotImplemented

    def __rmul__(self, other):
        """
        Right-multiply by scalar (supports s * Position).
        """
        return self * other

    def __imul__(self, other):
        """
        In-place scalar multiplication (*=).
        """
        if type(other) in (float, int):
            self.x *= other
            self.y *= other
            self.z *= other
            return self
        return self

    def __truediv__(self, other):
        """
        Divide components by scalar.

        Returns
        -------
        Position
        """
        if type(other) in (float, int):
            return Position((self.x / other, self.y / other, self.z / other))
        return NotImplemented

    def __idiv__(self, other):
        """
        In-place division by scalar (used by normalize).
        """
        if type(other) in (float, int):
            self.x /= other
            self.y /= other
            self.z /= other
            return self
        return self

    def __round__(self, n=None):
        """
        Return a rounded copy of the Position.
        """
        if n is not None:
            return Position(
                x=round(self.x, n),
                y=round(self.y, n),
                z=round(self.z, n)
            )
        return self
    # endregion

    def set(self, strXYZ=None, tupXYZ=None, SI=True):
        """
        Set position by string or tuple.

        Parameters
        ----------
        strXYZ : str or None
            String of the form '(x,y,z)'.
        tupXYZ : tuple or None
            Tuple (x, y, z).
        SI : bool
            If False, multiply by 3.3 as a length conversion factor.
        """
        lenCF = 1 if SI else 3.3
        if strXYZ is not None:
            cells = strXYZ.replace('(', '').replace(')', '').strip().split(',')
            x, y, z = float(cells[0]), float(cells[1]), float(cells[2])
            self.x = lenCF * float(x)
            self.y = lenCF * float(y)
            self.z = lenCF * float(z)
        elif tupXYZ is not None:
            x, y, z = tupXYZ
            self.x = lenCF * float(x)
            self.y = lenCF * float(y)
            self.z = lenCF * float(z)

    def getTup(self):
        """
        Return the position as a tuple (x, y, z).
        """
        return (self.x, self.y, self.z)

    def getStr(self, nPlaces=3, SI=True, scientific=False):
        """
        Get a string representation of the position.

        Parameters
        ----------
        nPlaces : int
            Number of decimal places in formatted string.
        SI : bool
            If False, multiply by 3.3 for length conversion.
        scientific : bool
            If True, use scientific notation.

        Returns
        -------
        str
            Comma-delimited string for the position.
        """
        lenCF = 1 if SI else 3.3
        fmtStr = '{:.' + str(nPlaces) + ('e}' if scientific else 'f}')
        return (
            '' + fmtStr.format(self.x * lenCF) + ', ' +
            fmtStr.format(self.y * lenCF) + ', ' +
            fmtStr.format(self.z * lenCF) + ''
        )

    def mag(self):
        """
        Compute the magnitude (length) of the position vector.

        Returns
        -------
        float
            Magnitude of the vector.
        """
        return (self.x ** 2 + self.y ** 2 + self.z ** 2) ** 0.5

    def normalize(self):
        """
        Normalize the vector to unit length (in-place).
        """
        l = self.mag()
        if l <= 0.0:
            return
        self.__idiv__(l)

    def normalize2D(self):
        """
        Zero out z and normalize in the x-y plane.
        """
        self.z = 0.0
        self.normalize()

    def getAngleRad_XYPlane(self):
        """
        Get angle of position relative to origin (0,0) in x-y plane.

        Returns
        -------
        float
            Angle in radians in the x-y plane.
        """
        l = self.mag()
        if l <= 0.0:
            return 0.0
        if self.y >= 0.0:
            return math.acos(self.x / l)
        return 2.0 * math.pi - math.acos(self.x / l)

    def getAngleDeg_XYPlane(self):
        """
        Get angle of position relative to origin (0,0) in x-y plane.

        Returns
        -------
        float
            Angle in degrees in the x-y plane.
        """
        return 180.0 / math.pi * self.getAngleRad_XYPlane()

    def midPt(self, p2=None):
        """
        Find midpoint between self and p2.

        Parameters
        ----------
        p2 : Position

        Returns
        -------
        Position
            Position halfway between self and p2.
        """
        return Position(
            x=self.x + 0.5 * (p2.x - self.x),
            y=self.y + 0.5 * (p2.y - self.y),
            z=self.z + 0.5 * (p2.z - self.z)
        )

    def distTo(self, p2=None):
        """
        Calculate the distance to another position p2.

        Parameters
        ----------
        p2 : Position or None

        Returns
        -------
        float
            Distance between self and p2. If p2 is None, returns magnitude.
        """
        if p2 is None:
            return self.mag()
        return (self - p2).mag()

    def getRndDir(self):
        """
        Calculate a unit vector in a random direction.

        Returns
        -------
        Position
            A unit vector in a random direction.
        """
        rnd.seed(datetime.now().second)
        d = Position(x=rnd.random(), y=rnd.random(), z=rnd.random())
        d -= 0.5
        d.normalize()
        return d

    def getRndPosOnSphere(self, radius=1.0):
        """
        Calculate a random position on the sphere surrounding self at a
        given radius.

        Parameters
        ----------
        radius : float
            Radius of sphere.

        Returns
        -------
        Position
            Random position at distance = radius from self.
        """
        rndVec = radius * self.getRndDir()
        return self + rndVec


class molecule():
    """
    Class representing a small molecule or mer with a molecular weight
    and a position in space.
    """

    def __init__(self, molecularWeight=12, position=Position()):
        """
        Initialize a molecule.

        Parameters
        ----------
        molecularWeight : float
            Molecular weight in Daltons (g/mol).
        position : Position
            Location of the particle in 3D space.
        """
        self.MW = molecularWeight
        self.position = position


class macroMolecule():
    """
    Class for modeling polymer macromolecules as freely jointed chains.
    """

    def __init__(
        self,
        degreeOfPolymerization=1000,
        segmentLength=0.154E-9,
        merWt=14,
        useRandomN=False
    ):
        """
        Initialize a macromolecule.

        Parameters
        ----------
        degreeOfPolymerization : int or float
            Target degree of polymerization N (number of links).
            If useRandomN is True, the actual N will be drawn from a
            normal distribution with mean = degreeOfPolymerization
            and standard deviation = 0.1 * degreeOfPolymerization.
        segmentLength : float
            Average bond length of segments, in meters
            (for CH2-CH2 ~ 0.154 nm = 0.154e-9 m).
        merWt : float
            Molecular weight of one mer in Daltons (g/mol).
        useRandomN : bool
            If True, select N from N(mean, 0.1*mean) as required
            for PDI calculations in the exam. [file:1]
        """
        # Choose N directly or from normal distribution
        if useRandomN:
            mean_N = float(degreeOfPolymerization)
            std_N = 0.1 * mean_N
            N_draw = max(1, int(round(rnd.gauss(mean_N, std_N))))
            self.N = N_draw
        else:
            self.N = int(degreeOfPolymerization)

        self.merWt = merWt
        self.MW = self.N * merWt
        self.segmentLength = segmentLength

        self.centerOfMass = Position()
        self.radiusOfGyration = 0.0
        self.radiusOfInfluence = 0.0
        self.endToEndDistance = 0.0
        self.mers = []  # a list of mers for polyethylene

    def freelyJointedChainModel(self):
        """
        Execute the freely jointed chain model for one macromolecule.

        Steps
        -----
        1. Pin the initial mer to location (0, 0, 0).
        2. Use Position.getRndDir() to return a random direction.
        3. Place next mer at a distance of segmentLength from current
           location in that direction.
        4. Repeat steps 2 and 3 for remaining links.
        5. Calculate center of mass, radius of gyration, and end-to-end
           distance.
        """
        # Step 1: pin initial mer at the origin
        lastPosition = Position(x=0.0, y=0.0, z=0.0)
        self.mers = []
        self.centerOfMass = Position()
        self.endToEndDistance = 0.0
        self.radiusOfGyration = 0.0

        # Steps 2,3,4: random walk over N links
        M = int(self.N)
        for n in range(M):
            m = molecule(molecularWeight=self.merWt)
            # Add 1 to MW for first and last mer (one extra hydrogen)
            if n == 0 or n == (self.N - 1):
                m.MW += 1
            m.position = lastPosition.getRndPosOnSphere(self.segmentLength)
            self.mers.append(m)
            lastPosition = m.position

        # Step 5: calculate center of mass
        for m in self.mers:
            self.centerOfMass += m.MW * m.position
        self.centerOfMass /= self.MW

        # End-to-end distance
        self.endToEndDistance = (self.mers[0].position -
                                 self.mers[-1].position).mag()

        # Radius of gyration using the original exam formula
        self.radiusOfGyration = (
            sum([
                mer.MW * (mer.position.distTo(self.centerOfMass))
                for mer in self.mers
            ]) / (self.merWt * self.N + 2)
        ) ** 0.5
#endregion