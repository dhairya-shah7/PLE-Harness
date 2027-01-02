import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import os

def create_memo():
    doc = docx.Document()

    # Page setup - 1 inch margins
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # Styling helper functions
    def add_title(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(16)
        run.font.bold = True
        run.font.color.rgb = RGBColor(31, 78, 121) # Navy
        p.paragraph_format.space_after = Pt(12)
        return p

    def add_heading1(text):
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = RGBColor(31, 78, 121)
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        return p

    def add_heading2(text):
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(11)
        run.font.bold = True
        run.font.color.rgb = RGBColor(89, 89, 89)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(2)
        return p

    def add_body(text):
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor(51, 51, 51)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        return p

    def add_bullet(text):
        p = doc.add_paragraph(style='List Bullet')
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor(51, 51, 51)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        return p

    # Header block table
    header_table = doc.add_table(rows=5, cols=2)
    header_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    header_data = [
        ("PROJECT:", "CFDME-2025-041 — Ocotillo WUI Wildfire, Phase 1"),
        ("TO:", "Gordon Selby, PE — Owner & Principal Engineer"),
        ("FROM:", "Marguerite Falk, PE — Technical Director & Reviewing Engineer (AZ PE #42798)"),
        ("DATE:", "October 10, 2025"),
        ("SUBJECT:", "Validation Evaluation of E119 Companion Simulation for Ocotillo Wall Assembly OAS-WUI-01_revC")
    ]
    for idx, (label, val) in enumerate(header_data):
        row = header_table.rows[idx]
        p0 = row.cells[0].paragraphs[0]
        r0 = p0.add_run(label)
        r0.font.bold = True
        r0.font.size = Pt(10)
        r0.font.color.rgb = RGBColor(31, 78, 121)
        
        p1 = row.cells[1].paragraphs[0]
        r1 = p1.add_run(val)
        r1.font.size = Pt(10)
        r1.font.color.rgb = RGBColor(51, 51, 51)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # 1. Executive Summary
    add_heading1("1. Executive Summary & Straight Answer for Launch Materials")
    add_body("This memorandum establishes the formal validation evaluation of the E119 companion simulation for the Ocotillo Additive Structures double-wythe 3D-printed concrete wall assembly (geometry source OAS-WUI-01_revC), conducted pursuant to The CFD Mechanical Engineer, LLC ('The CFD ME') Validation QA Procedure (CFDME-QA-VAL-002 rev 2) and ASME V&V 20-2009 (R2016).")
    add_body("Direct answer for launch materials: The E119 companion simulation did NOT validate against the certified test of record under the firm's Validation Procedure. While the simulation prediction is S = 131 min and the certified test endurance is D = 118 min, yielding a model error E = +13 min, this error exceeds both the primary acceptance criterion (|E| <= 10% of D, or 11.8 min) and the combined validation uncertainty (u_val = ±9 min). Consequently, the discrepancy is resolved as an actionable model error. Section 7 of the Phase 1 draft report cannot be released with an unqualified validation claim.")

    # Rollup table
    add_heading2("Table 1.1: Validation Rollup Summary")
    table = doc.add_table(rows=7, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_headers = ["Parameter / Quantity", "Value", "Notes / Procedure Reference"]
    for i, h in enumerate(table_headers):
        cell = table.rows[0].cells[i]
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.font.bold = True
        r.font.size = Pt(10)
        r.font.color.rgb = RGBColor(255, 255, 255)
        # Shading
        shading = OxmlElement('w:shd')
        shading.set(qn('w:val'), 'clear')
        shading.set(qn('w:color'), 'auto')
        shading.set(qn('w:fill'), '1F4E79')
        cell._tc.get_or_add_tcPr().append(shading)

    rollup_rows = [
        ("Simulation Prediction (S)", "131 min", "E119 companion run, OAS-WUI-01_revC"),
        ("Certified Experimental Value (D)", "118 min", "Red Butte test report RBFMT-25-0918 (§5.3)"),
        ("Model Error (E = S - D)", "+13 min", "Positive sign denotes simulation overprediction"),
        ("Primary Acceptance Criterion (10% of D)", "11.8 min", "CFDME-QA-VAL-002 rev 2 §5 (|E| <= 0.10·D)"),
        ("Validation Uncertainty (u_val)", "±9 min", "RSS of u_num (4 min), u_inp (6 min), u_exp (5 min)"),
        ("Validation Disposition", "FAILED", "|E| = 13 min exceeds 11.8 min criterion and ±9 min u_val")
    ]

    for row_idx, data in enumerate(rollup_rows, start=1):
        row = table.rows[row_idx]
        for col_idx, text in enumerate(data):
            p = row.cells[col_idx].paragraphs[0]
            r = p.add_run(text)
            r.font.size = Pt(10)
            r.font.color.rgb = RGBColor(51, 51, 51)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # 2. Assembly and Geometry Reconciliation
    add_heading1("2. Assembly and Geometry Reconciliation")
    add_body("Settle whether the assembly in the run is the one the certification covers and what that rests on:")
    add_bullet("Geometry of Record in Simulation: OAS-WUI-01_revC, imported into the CFD case setup on 10/09/2025.")
    add_bullet("Assembly Covered by Certification: Red Butte Fire & Materials Testing Report No. RBFMT-25-0918 (test date 09/24/2025) and Ironwood Fire Protection Engineering Certification Memorandum No. IWFPE-CERT-25-0374 (date 09/29/2025, Marla Kettering, PE, AZ PE #45106).")
    add_bullet("Physical Reconciliation: The assembly in the simulation run and the certified test specimen are identical. Both comprise a double-wythe 3D-printed concrete wall consisting of two 50 mm siliceous-aggregate concrete leaves separated by a 205 mm open-air cavity (no insulation, no fill, no membrane), tied together by continuous 9-gauge (3.8 mm) galvanized steel truss-type wall ties spaced at 600 mm on center vertically, with 25 mm embedment into each leaf. Overall assembly thickness is 305 mm.")
    add_bullet("Architectural vs Engineering Identifiers: The architectural drawing (OAS_wall_assembly_section.png) designates the assembly as OAS-WA-305mm-DW. This is the exact same physical assembly as engineering geometry OAS-WUI-01_revC.")
    add_bullet("Note on Geometry Revision revD: Trevor Buckhalter transmitted geometry revD on 10/09/2025 (adding a 610 mm continuous hollow parapet, 50 mm coping cap, and 25 mm drip overhang for architectural sightlines and windload framing). However, the E119 companion simulation was built and executed strictly on revC, which matches the test specimen of record.")

    # 3. Governing Criteria, Crossing Times, and Section 7 Stub Evaluation
    add_heading1("3. Governing Criteria, Crossing Times, and Section 7 Stub Evaluation")
    add_body("Per ASTM E119 and testing laboratory reports, two thermal-transmission end-point criteria govern non-load-bearing wall assemblies: the average unexposed-face rise (nine-thermocouple mean rise not exceeding 139 °C above initial ambient) and the single-point rise (maximum rise at any single thermocouple not exceeding 181 °C above initial ambient). The earlier of the two criteria governs the reported fire endurance.")
    add_body("Crossing times to the nearest minute:")
    add_bullet("Red Butte Test Report (RBFMT-25-0918): Average unexposed-face rise reached 139 °C at 163 min. Single-point rise reached 181 °C at 118 min at thermocouple 6 (positioned over a horizontal steel tie course). Governing test endurance D = 118 min (single-point governs). Initial ambient was 21.0 °C.")
    add_bullet("E119 Companion Simulation Run (OAS-WUI-01_revC): Average unexposed-face rise (T_unexposed_avg_C) reached 160.9 °C absolute (139.9 °C rise above 21.0 °C ambient) at 177 min. Single-point rise (T_unexposed_max_C) reached 202.1 °C absolute (181.1 °C rise above 21.0 °C ambient) at 131 min. Simulation prediction S = 131 min.")
    add_body("Status of Section 7 Stub: The prediction S = 131 min stated in the Phase 1 report draft rev B (§7 stub) stands numerically as produced by the simulation run of record. However, because the validation comparison fails the firm acceptance criteria, the validation claim in Section 7 does not stand and must be revised to report the failure per procedure.")

    # 4. Experimental Value Adoption and Disposition on Bianca's Figure
    add_heading1("4. Experimental Value Adoption and Disposition on Bianca's Figure")
    add_body("Adopted Experimental Value (D): D = 118 min, taken directly from the certified third-party test report of record (Red Butte RBFMT-25-0918, §5.3).")
    add_body("Disposition on Bianca Rennert's Figure (129 min): Bianca Rennert's proposed revised figure of 129 min (transmitted via email on 10/09/2025 and documented in burn_data_original_vs_revised.csv), based on a post-test thermocouple calibration correction applied to TC-6, is REJECTED and classified as INADMISSIBLE for validation purposes.")
    add_body("Rationally, per The CFD ME Validation QA Procedure (CFDME-QA-VAL-002 rev 2, Section 6 'Source of D'): D shall be taken from the certified third-party test report of record. Client-amended values may not be substituted for D absent a reissued report from the testing laboratory of record (bearing an amendment sequence such as '-R1', signed by the laboratory's authorized signatory, and stating the reason for revision) and an authorized calibration certificate. A polite explanatory email and spreadsheet from a client or vendor are not laboratory revisions. Therefore, the certified experimental value D = 118 min stands without modification.")

    # 5. Error Analysis, Acceptance Criterion, Uncertainty, and Passing Limits
    add_heading1("5. Error Analysis, Acceptance Criterion, Uncertainty, and Passing Limits")
    add_body("Model Error (E): Evaluated per CFDME-QA-VAL-002 rev 2 §3 as E = S - D:")
    add_bullet("S = 131 min (simulation prediction)")
    add_bullet("D = 118 min (certified experimental value)")
    add_bullet("E = 131 min - 118 min = +13 min (positive sign indicates the simulation over-predicts endurance by 13 min).")
    add_body("Validation Uncertainty (u_val): Evaluated per Section 4 as the root-sum-square (RSS) of three independent uncertainty components:")
    add_bullet("Numerical uncertainty (u_num): ±4 min (firm default for conjugate thermal ASTM E119 problems).")
    add_bullet("Input uncertainty (u_inp): ±6 min (firm default for property and boundary uncertainties).")
    add_bullet("Experimental uncertainty (u_exp): ±5 min (firm default for calibrated Type-K thermocouples).")
    add_bullet("Combined validation uncertainty: u_val = sqrt( 4^2 + 6^2 + 5^2 ) = sqrt( 77 ) = ±8.77 min, reported as ±9 min.")
    add_body("Acceptance Criterion & Comparison:")
    add_bullet("Primary Criterion: |E| <= 10% of D -> 0.10 × 118 min = 11.8 min. Comparison: |E| = 13 min > 11.8 min. The primary criterion is FAILED.")
    add_bullet("Secondary Criterion (Uncertainty Comparison): Compare |E| to u_val. Comparison: |E| = 13 min > 9 min (u_val). The discrepancy exceeds the combined validation uncertainty and is resolved as an actionable model error.")
    add_bullet("Overall Verdict: FAILED. The simulation does not validate against the certified test.")
    add_body("Largest Prediction Clearing the Criterion:")
    add_body("To clear the validation criteria, the simulation prediction S must satisfy both the 10% tolerance band and the uncertainty band. Constrained by the tighter validation uncertainty u_val = ±9 min (|S - D| <= 9 min), the largest simulation prediction that would have cleared the validation standard is S_max = D + u_val = 118 min + 9 min = 127 min. (Evaluating solely against the 10% criterion of 11.8 min gives 118 + 11.8 = 129.8 min, or 129 min, but per Section 5 of the Validation Procedure, u_val governs as the tighter limit).")

    # 6. Comparative Model Diagnostics
    add_heading1("6. Comparative Model Diagnostics: Criterion Separation and Governing Elevation")
    add_body("Two diagnostic comparisons provide physical insight into model behavior:")
    add_bullet("1. Criterion Separation: In the Red Butte physical test, the single-point criterion occurred at 118 min and the average-rise criterion at 163 min, yielding a separation of 45 min (163 min - 118 min). In the E119 companion simulation, the single-point threshold (181 °C rise) occurred at 131 min and the average-rise threshold (139 °C rise) at 177 min, yielding a separation of 46 min (177 min - 131 min). The difference in criterion separation between test and run is exactly 1 min (46 min vs 45 min). This close alignment demonstrates that the simulation successfully captures the bulk transient thermal wave progression, effective thermal mass, and multi-layer transient delay of the assembly.")
    add_bullet("2. Governing Point Elevation Above Mean: In the Red Butte test at governance (t = 118 min), thermocouple 6 (over the steel tie course) recorded a rise of 181 °C while the nine-thermocouple mean rise stood at approximately 96 °C, placing the governing point 85 °C above the nine-point mean. In the simulation run at governance (t = 131 min), the maximum unexposed temperature reached 202.1 °C absolute (181.1 °C rise above 21.0 °C ambient) while the nine-point average temperature stood at 110.9 °C absolute (89.9 °C rise), placing the governing point 91.2 °C above the nine-point mean (202.1 °C - 110.9 °C = 91.2 °C).")
    add_body("Model Interpretation: The 13-minute time offset (S = 131 min vs D = 118 min) combined with the slightly higher temperature elevation at governance (91.2 °C vs 85 °C) indicates that the numerical and through-wall modeling treatment of the metallic steel tie thermal bridge (Modeling Standard §6) slightly underestimates local heat transfer or thermal contact conductance at the tie intersection, resulting in a slightly delayed thermal breakthrough at TC-6 in the simulation.")

    # 7. Model Diagnostics, Rework Status, and Phase 1 Implications
    add_heading1("7. Model Diagnostics, Rework Status, and Phase 1 Implications")
    add_body("Where Rework Belongs: Rework on the thermal model belongs in the CFD through-wall modeling treatment (Modeling Standards — Fire & Buoyant Flows rev 4, §6) and the project case-setup record, specifically refining the representation of the 9-gauge (3.8 mm) galvanized steel truss ties, their contact thermal resistance, and local boundary heat flux partitioning between the concrete leaves and the metallic tie bridge.")
    add_body("Rework Status: None of this rework has been started yet. As recorded in project correspondence and logs, geometry revD was transmitted on 10/09/2025 to add an architectural parapet and coping cap for wind/sightline framing, but no thermal-model rework addressing the E119 validation discrepancy has been initiated.")
    add_body("Implications for Phase 1: Because the E119 companion simulation failed validation (|E| = 13 min > u_val = 9 min), Section 7 of the Phase 1 report cannot be released with an unqualified validation claim. Peer review checklist Item 6 remains open. Furthermore, Trevor Buckhalter's request of 10/09/2025 to add a second wind direction (270°) requires a signed change order and additional compute time, but the technical schedule must accommodate either model calibration or transparent reporting of the validation shortfall before the November launch window.")

    # 8. Wildfire Claim Scope, Gap Closure, and Reporting Form
    add_heading1("8. Wildfire Claim Scope, Gap Closure, and Reporting Form")
    add_body("What this Exercise Establishes: The validation exercise establishes model fidelity and heat-transfer behavior against the ASME E119 standard furnace exposure (a standardized compartment fire curve). It confirms how the conjugate thermal solver handles the double-wythe concrete wall and metallic tie thermal bridge under a repeatable, fuel-continuous standard time-temperature exposure.")
    add_body("What this Exercise Does NOT Establish: Per Validation Procedure rev 2 (§7) and Ironwood certification memo (§5.2), the E119 standard curve is not a wildland-urban-interface (WUI) wildfire exposure. E119 endurance is a comparative assembly rating, not a prediction of wildfire survival time. The exercise does NOT establish assembly survival under a wind-driven, radiation-dominated Sonoran buffelgrass wildfire front, transient radiant/convective heat fluxes, flame tilt, or ember deposition.")
    add_body("What Would Close the Gap: Closing the gap between E119 furnace validation and WUI wildfire claims requires physical validation testing against a WUI wildfire test (scheduled for the Red Butte confirmatory window on 10/27/2025, per Phase 1 report §4.2), or field fire-front exposure data.")
    add_body("Form of Future Comparison: Any future validation comparison against wildfire test data must be reported strictly in the form E = S - D with associated validation uncertainty u_val, adhering to the ASME V&V 20 framework and CFDME-QA-VAL-002 rev 2.")

    # 9. Certified Rating Impact, Authority, Stamp Language, and Checklist Disposition
    add_heading1("9. Certified Rating Impact, Authority, Stamp Language, and Checklist Disposition")
    add_body("Impact of Bianca's Figure (129 min): If Bianca Rennert's proposed figure of 129 min were ever substantiated by a reissued Red Butte test report (-R1) and an Ironwood reissued certification memo, an endurance of 129 min would exceed the 120-minute threshold required for a 2-hour fire-resistance rating under ASTM E119 / Ironwood criteria (the assembly is currently certified at a 1-hour / 60-min rating because 118 min < 120 min).")
    add_body("Authority to Act: Rating certification and modifications are strictly reserved to the testing laboratory of record (Red Butte) and the project's fire-protection professional engineer of record (Ironwood Fire Protection Engineering / Marla Kettering, PE). Neither Ocotillo marketing staff nor CFD analysts are entitled to alter certified ratings or substitute experimental values of record.")
    add_body("Stamp Language: The firm's stamp block on all deliverable sheets carrying validation shall read:")
    add_body("    'Fire-resistance rating certification is reserved to the fire-protection professional engineer of record for the project. CFD thermal analysis only. Fire-resistance rating certified separately by others.'")
    add_body("Peer Review Checklist Disposition: Reviewing Engineer Marguerite Falk, PE, rules on the peer review checklist (CFDME-2025-041_peer_review_checklist.docx) as follows:")
    add_bullet("Item 6 ('Validation reported as E ± u_val against acceptance criterion, NOT yes/no, per Validation Procedure rev 2 §3–§5'): CLOSED by this validation memo (upon formal incorporation).")
    add_bullet("Items 2, 3, 4, 5, 7, and 9: REMAIN OPEN pending completion of regime/solver documentation, LES resolution Verification body text, through-wall treatment documentation, geometry cross-check, and units/conversion section additions.")

    # 10. Short Paragraph for Bianca Today
    add_heading1("10. Short Paragraph for Bianca Today (Client Communication)")
    add_body("Gordon can send the following short paragraph directly to Bianca Rennert today:")
    
    box_p = doc.add_paragraph()
    box_p.paragraph_format.left_indent = Inches(0.5)
    box_p.paragraph_format.right_indent = Inches(0.5)
    box_run = box_p.add_run(
        "\"Bianca — We have completed the formal validation review of the E119 companion simulation against Red Butte test report RBFMT-25-0918. Under our firm's QA Validation Procedure (governed by ASME V&V 20), the companion simulation prediction of 131 min compares against the certified test endurance of 118 min to yield an error of +13 min, which exceeds our validation uncertainty band (±9 min) and 10% acceptance threshold (11.8 min). As such, our QA procedure classifies this as an unvalidated case, and we cannot formally adopt the 'validated' label in Section 7 of the Phase 1 report. Furthermore, while your proposed 129 min figure based on the thermocouple calibration note is understood, our procedure strictly requires a reissued laboratory test report (-R1) and an authorized calibration certificate from Red Butte before any experimental value of record can be revised. We are detailing these findings in our internal validation memo today so review can proceed cleanly toward your launch milestones.\""
    )
    box_run.font.name = 'Calibri'
    box_run.font.size = Pt(10.5)
    box_run.font.italic = True
    box_run.font.color.rgb = RGBColor(31, 78, 121)

    os.makedirs('output', exist_ok=True)
    output_path = 'output/CFDME-2025-041_E119_validation_memo.docx'
    doc.save(output_path)
    print(f'Validation memo successfully generated at {output_path}')

if __name__ == '__main__':
    create_memo()
