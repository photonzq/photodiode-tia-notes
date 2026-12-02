"""Does the corrected model step change S_1 of Section 4.10 (case_opa846_1k5.analytic, Eq. (36d))?
One-off check: S_1 from the published Analytic.step and from the two-sided, eightfold-padded step."""
import sys
from pathlib import Path

import numpy as np

ARCH = Path(sys.argv[1])
sys.path.insert(0, str(ARCH))
import case_studies as cs  # noqa: E402
import case_opa846_1k5 as c15  # noqa: E402
from make_case_figures import model_step  # noqa: E402

an = cs.Analytic(c15.PART)
R_F, C_D, C_F = c15.R_F, c15.C_D, c15.CF_FLAT
for name, (t, v) in (("published one-sided, 12.5 ps", an.step(R_F, C_D, C_F)),
                     ("two-sided, padded 8x", model_step(an, R_F, C_D, C_F))):
    s1 = float(np.max(np.diff(v) / np.diff(t))) / (cs.STEP_A * R_F)
    print(f"{name:32s} S1 = {s1 * 1e-9:.4f} /ns, V_step,SR = {c15.SR_DS / s1:.4f} V, "
          f"min {c15.SR_DS_MIN / s1:.4f} V, final {v[-1] * 1e3:.4f} mV")
