import os
import numpy as np

# Rruga drejt dosjes së ESA-s 
ESA_DIR = "/kaggle/working/SpOC3/Challenge 3 Programmable Cubes"


def load_problem(name="ISS"):
    """Lexon të dhënat e një problemi dhe i kthen në një fjalor."""
    folder = os.path.join(ESA_DIR, "data", name)
    return {
        "init_pos":     np.load(os.path.join(folder, "Initial_Config.npy")),
        "init_types":   np.load(os.path.join(folder, "Initial_Cube_Types.npy")),
        "target_pos":   np.load(os.path.join(folder, "Target_Config.npy")),
        "target_types": np.load(os.path.join(folder, "Target_Cube_Types.npy")),
    }