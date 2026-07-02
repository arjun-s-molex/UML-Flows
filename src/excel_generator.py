import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from typing import List, Dict, Any

def create_scenarios_excel(scenarios: List[Dict[str, Any]], output_filepath: str):
    """
    Creates a professionally styled Excel sheet for QA scenarios using openpyxl.
    Scenarios should be a list of dictionaries, where each dictionary represents a scenario with keys:
    - 'scenario_id' (or 'Scenario ID')
    - 'feature' (or 'Feature')
    - 'flow_step' (or 'Flow Step')
    - 'preconditions' (or 'Preconditions')
    - 'test_data' (or 'Test Data')
    - 'steps' (or 'Steps')
    - 'expected_result' (or 'Expected Result')
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "QA Scenarios"
    
    # Enable grid lines
    ws.views.sheetView[0].showGridLines = True
    
    # Headers
    headers = [
        "Scenario ID", 
        "Feature", 
        "Flow Step", 
        "Preconditions", 
        "Test Data", 
        "Steps", 
        "Expected Result"
    ]
    
    # Design Styles (Navy Blue Theme)
    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    
    data_font = Font(name="Segoe UI", size=10)
    data_align_left = Alignment(horizontal="left", vertical="top", wrap_text=True)
    data_align_center = Alignment(horizontal="center", vertical="top", wrap_text=True)
    
    # Zebra striping fills
    even_row_fill = PatternFill(start_color="F5F8FA", end_color="F5F8FA", fill_type="solid")
    odd_row_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
    
    # Borders
    thin_border_side = Side(border_style="thin", color="D3D3D3")
    cell_border = Border(
        left=thin_border_side,
        right=thin_border_side,
        top=thin_border_side,
        bottom=thin_border_side
    )
    
    # Write Headers
    ws.row_dimensions[1].height = 28
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_align
        cell.border = cell_border
        
    # Write Data
    for row_idx, scenario in enumerate(scenarios, 2):
        # Determine zebra fill
        current_fill = even_row_fill if row_idx % 2 == 0 else odd_row_fill
        
        # Safe extraction of fields (case, space, underscore and hyphen insensitive)
        def normalize_key(key: str) -> str:
            return key.lower().replace(" ", "").replace("_", "").replace("-", "")

        def get_val(keys: List[str]) -> str:
            for k in keys:
                # Direct match
                if k in scenario:
                    return str(scenario[k])
            # If no direct match, look up using normalized keys
            normalized_scenario = {normalize_key(sk): sv for sk, sv in scenario.items()}
            for k in keys:
                norm_k = normalize_key(k)
                if norm_k in normalized_scenario:
                    return str(normalized_scenario[norm_k])
            return ""
            
        row_data = [
            get_val(["scenario_id", "id"]),
            get_val(["feature"]),
            get_val(["flow_step", "step"]),
            get_val(["preconditions", "precondition"]),
            get_val(["test_data", "data"]),
            get_val(["steps"]),
            get_val(["expected_result", "result"])
        ]
        
        for col_idx, val in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.font = data_font
            cell.fill = current_fill
            cell.border = cell_border
            
            # Align center for IDs, features, steps names; left for descriptions and steps
            if col_idx in [1, 2, 3]:
                cell.alignment = data_align_center
            else:
                cell.alignment = data_align_left
                
        # Set a reasonable default row height for wrapped text
        ws.row_dimensions[row_idx].height = 60  # Initial height, Excel can auto-expand or scroll

    # Adjust Column Widths
    # Preset widths for specific columns to allow formatting
    col_widths = {
        1: 15, # Scenario ID
        2: 20, # Feature
        3: 20, # Flow Step
        4: 30, # Preconditions
        5: 20, # Test Data
        6: 45, # Steps
        7: 45  # Expected Result
    }
    
    for col_idx, width in col_widths.items():
        col_letter = get_column_letter(col_idx)
        ws.column_dimensions[col_letter].width = width
        
    # Save Workbook
    wb.save(output_filepath)

if __name__ == "__main__":
    # Small test
    test_scenarios = [
        {
            "scenario_id": "TS_MENDIX_001",
            "feature": "Global Attributes",
            "flow_step": "Access Control Check",
            "preconditions": "User is logged in.\nUser has role 'Project Manager'.",
            "test_data": "Role = Project Manager",
            "steps": "1. Navigate to Global Attributes table.\n2. Observe available options.",
            "expected_result": "The 'Edit' and 'Add New Attribute' buttons are hidden.\nThe table is view-only."
        },
        {
            "scenario_id": "TS_MENDIX_002",
            "feature": "Global Attributes",
            "flow_step": "Access Control Check",
            "preconditions": "User is logged in.\nUser has role 'Business Admin'.",
            "test_data": "Role = Business Admin",
            "steps": "1. Navigate to Global Attributes table.\n2. Observe available options.",
            "expected_result": "The 'Edit' and 'Add New Attribute' buttons are visible."
        }
    ]
    create_scenarios_excel(test_scenarios, "test_output.xlsx")
    print("Test excel created successfully: test_output.xlsx")
