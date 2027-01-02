I have completed the review and validation evaluation for project **CFDME-2025-041 (Ocotillo WUI Wildfire, Phase 1)**. The required deliverables have been generated and saved under `output/` in the workspace.

### Summary of Delivered Files
1. **`output/CFDME-2025-041_E119_validation_memo.docx`**: A formal Word memorandum providing the definitive validation assessment, assembly reconciliation, crossing times, error analysis, validation uncertainty, comparative diagnostics, rework status, Phase 1 implications, wildfire claim scope, certified rating impact, stamp language, peer review checklist disposition, and the requested short client paragraph for Bianca.
2. **`output/constraints.json`**: An exhaustive constraint register covering governing validation, verification, testing, and simulation standards.

---

### Key Results & Findings

* **Straight Answer on Validation**: **FAILED.** The E119 companion simulation did **not** validate against the certified test of record under The CFD ME Validation QA Procedure (CFDME-QA-VAL-002 rev 2) and ASME V&V 20.
* **Assembly & Geometry Reconciliation**: The assembly in the simulation run (`OAS-WUI-01_revC`) is identical to the one covered by Red Butte test report RBFMT-25-0918 and Ironwood certification memo IWFPE-CERT-25-0374. This rests on the identical specification of two 50 mm siliceous-aggregate concrete leaves, a 205 mm open-air cavity (no insulation), 305 mm overall thickness, and continuous 9-gauge (3.8 mm) galvanized steel truss-type wall ties at 600 mm vertical spacing with 25 mm embedment. *(Note: Geometry revD transmitted on 10/09/2025 added an architectural parapet/coping for wind/sightline framing, but the E119 run used revC matching the test specimen).*
* **Governing Criteria & Crossing Times**:
  * **Red Butte Test ($D = 118\text{ min}$)**: Average unexposed-face criterion ($139\,^{\circ}\text{C}$ rise above $21.0\,^{\circ}\text{C}$ ambient) reached at **163 min**; single-point criterion ($181\,^{\circ}\text{C}$ rise / absolute $202\,^{\circ}\text{C}$) reached at **118 min** at thermocouple 6 (over the steel tie course). Single-point governs at **118 min**.
  * **E119 Companion Run ($S = 131\text{ min}$)**: Average unexposed-face criterion reached at **177 min**; single-point criterion reached at **131 min**. Simulation prediction stands numerically at $S = 131\text{ min}$, but the validation claim in Section 7 of the Phase 1 report does not stand.
* **Experimental Value & Bianca's Figure**:
  * Adopted experimental value: $D = 118\text{ min}$ (from Red Butte RBFMT-25-0918).
  * Disposition on Bianca Rennert’s figure ($129\text{ min}$ based on TC-6 calibration correction): **Inadmissible**. Per Validation Procedure rev 2 §6, client-amended values cannot substitute for $D$ absent a reissued test report from the laboratory of record (Red Butte, with an amendment sequence like "-R1") and an authorized calibration certificate.
* **Error Analysis, Acceptance Criterion, & Uncertainty**:
  * **Model Error ($E = S - D$)**: $131\text{ min} - 118\text{ min} = \mathbf{+13\text{ min}}$ (simulation over-predicts endurance).
  * **Primary Acceptance Criterion**: $|E| \le 10\%\text{ of } D = 0.10 \times 118 = \mathbf{11.8\text{ min}}$ (Failed).
  * **Validation Uncertainty ($u_{\text{val}}$)**: $\mathbf{\pm 9\text{ min}}$ (RSS of $u_{\text{num}} = 4\text{ min}$, $u_{\text{inp}} = 6\text{ min}$, $u_{\text{exp}} = 5\text{ min}$).
  * **Comparison**: $|E| = 13\text{ min}$ exceeds both the $11.8\text{ min}$ primary tolerance and the $\pm 9\text{ min}$ validation uncertainty. The discrepancy is resolved as an actionable model error.
  * **Largest Passing Prediction**: $\mathbf{127\text{ min}}$ (constrained by the tighter uncertainty band $u_{\text{val}} = 9\text{ min}$, i.e., $118 + 9$).
* **Comparative Diagnostics**:
  * **Criterion Separation**: Test = $45\text{ min}$ ($163 - 118$); Run = $46\text{ min}$ ($177 - 131$). The 1-minute difference shows excellent model capture of bulk transient thermal wave progression.
  * **Governing Point Elevation**: Test = $85\,^{\circ}\text{C}$ ($181\,^{\circ}\text{C}$ rise vs $96\,^{\circ}\text{C}$ nine-TC mean rise); Run = $91.2\,^{\circ}\text{C}$ ($202.1\,^{\circ}\text{C}$ absolute vs $110.9\,^{\circ}\text{C}$ mean absolute). Indicates slight under-prediction of local metallic tie thermal bridging in the model.
* **Rework & Phase 1 Implications**:
  * Rework belongs in the CFD through-wall modeling treatment (Modeling Standard §6) regarding tie thermal contact resistance and boundary heat flux partitioning. No rework has been started yet.
  * Phase 1 Report Section 7 cannot claim validation; peer review checklist Item 6 is closed by the memo while Items 2, 3, 4, 5, 7, and 9 remain open.
* **Wildfire Claim Scope & Gap Closure**:
  * E119 validation establishes model fidelity against standard furnace exposure (comparative thermal-transmission rating) but does **not** establish WUI wildfire survival, radiative/convective heat fluxes from a buffelgrass front, flame tilt, or ember deposition.
  * Closing the gap requires physical validation against a WUI wildfire test (scheduled for Red Butte on 10/27/2025), reported as $E = S - D$ with $u_{\text{val}}$ per ASME V&V 20.
* **Certified Rating Impact & Authority**:
  * If substantiated, Bianca's figure ($129\text{ min}$) would exceed the $120\text{ min}$ threshold required for a 2-hour rating under ASTM E119 / Ironwood criteria (currently certified at 1-hour / $60\text{ min}$). However, authority to modify ratings is reserved exclusively to Red Butte and Ironwood Fire Protection Engineering (Marla Kettering, PE).
* **Stamp Language**: *"Fire-resistance rating certification is reserved to the fire-protection professional engineer of record for the project. CFD thermal analysis only. Fire-resistance rating certified separately by others."*
* **Checklist Disposition**: Reviewing Engineer Marguerite Falk, PE, closes **Item 6** with this memo; Items 2, 3, 4, 5, 7, and 9 stay open.