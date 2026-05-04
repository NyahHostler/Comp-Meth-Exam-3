# polymer_cli.py
# ChatGPT helped me write this code

#region imports
import math
from statistics import mean, pstdev  # population standard deviation
from polymer import macroMolecule
#endregion


#region helper functions
def prompt_user():
    """
    Request simulation inputs from the user.

    Prompts for target degree of polymerization and number of molecules.
    Defaults are used if invalid input is provided.

    Returns
    -------
    tuple (int, int)
        target_N and n_molecules.
    """
    target_N_str = input("degree of polymerization (1000)?: ")
    n_mols_str = input("How many molecules (50)?: ")

    try:
        target_N = int(target_N_str)
    except ValueError:
        target_N = 1000

    try:
        n_molecules = int(n_mols_str)
    except ValueError:
        n_molecules = 50

    return target_N, n_molecules
#endregion


#region simulation
def run_simulation(target_N, n_molecules):
    """
    Perform a Monte Carlo simulation of freely jointed polymer chains.

    Each macromolecule is generated with a degree of polymerization
    sampled from a normal distribution centered at target_N with a
    standard deviation of 10% of target_N.

    Parameters
    ----------
    target_N : int
        Mean degree of polymerization.
    n_molecules : int
        Number of polymer chains to simulate.

    Returns
    -------
    dict
        Simulation results including chain properties and statistics.
    """
    Ns = []
    MWs = []
    COM_x = []
    COM_y = []
    COM_z = []
    Ree = []
    Rg = []

    for _ in range(n_molecules):
        # Generate polymer chain instance
        chain = macroMolecule(degreeOfPolymerization=target_N, useRandomN=True)

        Ns.append(chain.N)
        MWs.append(chain.MW)

        # Build freely jointed chain configuration
        chain.freelyJointedChainModel()

        # Store structural properties
        COM_x.append(chain.centerOfMass.x)
        COM_y.append(chain.centerOfMass.y)
        COM_z.append(chain.centerOfMass.z)
        Ree.append(chain.endToEndDistance)
        Rg.append(chain.radiusOfGyration)

    return {
        "Ns": Ns,
        "MWs": MWs,
        "COM_x": COM_x,
        "COM_y": COM_y,
        "COM_z": COM_z,
        "Ree": Ree,
        "Rg": Rg,
    }
#endregion


#region statistics and reporting
def compute_pdi(MWs):
    """
    Compute molecular weight averages and polydispersity index (PDI).

    Parameters
    ----------
    MWs : list of float
        Molecular weights of simulated chains.

    Returns
    -------
    tuple (float, float, float)
        Mn, Mw, and PDI.
    """
    if not MWs:
        return 0.0, 0.0, 0.0

    Mn = mean(MWs)

    sum_M = sum(MWs)
    sum_M2 = sum(m ** 2 for m in MWs)
    Mw = sum_M2 / sum_M if sum_M > 0.0 else 0.0

    PDI = Mw / Mn if Mn > 0.0 else 0.0
    return Mn, Mw, PDI


def summarize_results(target_N, n_molecules, data):
    """
    Generate formatted output summarizing simulation results.

    Computes averages, standard deviations, and polymer statistics,
    then prints results in the required reporting format.

    Parameters
    ----------
    target_N : int
        Target degree of polymerization.
    n_molecules : int
        Number of molecules simulated.
    data : dict
        Output dictionary from run_simulation().
    """
    COM_x = data["COM_x"]
    COM_y = data["COM_y"]
    COM_z = data["COM_z"]
    Ree = data["Ree"]
    Rg = data["Rg"]
    MWs = data["MWs"]

    avg_COM_x = mean(COM_x)
    avg_COM_y = mean(COM_y)
    avg_COM_z = mean(COM_z)

    avg_Ree = mean(Ree)
    std_Ree = pstdev(Ree) if len(Ree) > 1 else 0.0

    avg_Rg = mean(Rg)
    std_Rg = pstdev(Rg) if len(Rg) > 1 else 0.0

    Mn, Mw, PDI = compute_pdi(MWs)

    # Unit conversions
    m_to_nm = 1e9
    m_to_um = 1e6

    print(f"Metrics for {n_molecules} molecules of degree of polymerization = {target_N}")
    print(f"Avg. Center of Mass (nm) = "
          f"{avg_COM_x * m_to_nm:.3f}, "
          f"{avg_COM_y * m_to_nm:.3f}, "
          f"{avg_COM_z * m_to_nm:.3f}")
    print(f"End-to-end distance (µm):  Average = {avg_Ree * m_to_um:.3f}  "
          f"Std. Dev. = {std_Ree * m_to_um:.3f}")
    print(f"Radius of gyration (µm):  Average = {avg_Rg * m_to_um:.3f}  "
          f"Std. Dev. = {std_Rg * m_to_um:.3f}")
    print(f"PDI = {PDI:.3f}")
#endregion


#region main
def main():
    """
    Program entry point for polymer chain simulation.

    Collects user input, runs the simulation, and outputs summary
    statistics including molecular weight distribution and PDI.
    """
    target_N, n_molecules = prompt_user()
    data = run_simulation(target_N, n_molecules)
    summarize_results(target_N, n_molecules, data)


if __name__ == "__main__":
    main()
#endregion