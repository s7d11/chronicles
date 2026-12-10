/-!
# Mali Governance, Sovereign Debt, Resources & Employment Proofs — Basic Definitions

Basis-point fixed-point scale (`bpScale = 10000` representing `1.0000`) and
verified 2025 empirical witness constants for Mali (`MLI`).
Zero `sorry`, zero custom `axiom`.
-/

namespace MaliGovProofs

/-- Basis-point scale `10000` (`1.0000 = 100.00%`). -/
def bpScale : Int := 10000

/-- Verified 2025 Mali empirical labor & governance witness constants (in basis points). -/
structure Mali2025Witness where
  headlineUnempBp   : Int := 283   -- 2.83% strict ILO unemployment (SL.UEM.TOTL.ZS)
  youthNeetBp       : Int := 3012  -- 30.12% youth NEET (SL.UEM.NEET.ZS)
  vulnerableEmpBp   : Int := 7576  -- 75.76% vulnerable/informal share of employed (SL.EMP.VULN.ZS)
  publicDebtGdpBp   : Int := 5140  -- 51.40% public debt / GDP (IMF WEO GGXWDG_NGDP)
  uemoaDebtCapBp    : Int := 7000  -- 70.00% UEMOA convergence ceiling
  miningCapture2019 : Int := 2000  -- 20.00% statutory max share (2019 Code)
  miningCapture2023 : Int := 3500  -- 35.00% statutory State+National share (Loi 2023-040)
  deriving Repr, DecidableEq

def mali2025 : Mali2025Witness := {}

end MaliGovProofs
