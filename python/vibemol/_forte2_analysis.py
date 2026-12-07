"""Optional results v2 analysis from Forte2's published values."""


def _spectra(doc, driver, stage):
    solver = getattr(driver, "ci_solver", None)
    if solver is None:
        raise ValueError("Occupation spectra require a Forte2 active-space solver.")
    space, = doc["orbitals"]["spaces"]
    rows = []
    for state in doc["states"]:
        index = state["index"]
        rows.append({
            "id": f"spectrum-state-{index}", "density": {"state": index},
            "space": space["id"], "stage": stage, "occupations": solver.nat_occs[:, index].tolist(),
        })
    if solver.nat_occs_avg is not None:
        ensemble, = doc["stateAveraging"]
        rows.append({
            "id": "spectrum-ensemble", "density": {"ensemble": ensemble["id"]},
            "space": space["id"], "stage": stage, "occupations": solver.nat_occs_avg.tolist(),
        })
    doc["orbitals"]["spectra"] = rows
    doc.setdefault("blockRevisions", {})["orbitals.spectra"] = 1


def add_analysis(doc, driver, stage, options):
    if tuple(options) != ("spectra",):
        raise ValueError("Unsupported Forte2 analysis options. Expected 'spectra'.")
    _spectra(doc, driver, stage)
