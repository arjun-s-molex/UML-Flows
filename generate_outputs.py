import os
import json
import re
from src.excel_generator import create_scenarios_excel
from src.analyzer import get_html_content

def main():
    epic_name = "Mendix"
    safe_epic_name = "Mendix"
    output_dir = "Outputs"
    epic_dir = os.path.join(output_dir, safe_epic_name)
    os.makedirs(epic_dir, exist_ok=True)
    
    print(f"Generating outputs for Epic: {epic_name}...")
    
    # 1. Generate Summary
    summary_path = os.path.join(epic_dir, f"{safe_epic_name}_summary.md")
    summary_content = """# Process Summary: Mendix

This Epic manages role-based permissions and safety controls for **Global Attributes**. The system ensures data integrity and prevents downstream errors when attributes or attribute values that impact product descriptions are modified.

### Key Roles
1. **Admins (Business Admin / Digital Admin)**:
   - Full read/write access to the Global Attributes table.
   - Authorized to add new global attributes and values.
   - Guided by a confirmation warning when edits impact existing product name descriptions.

2. **Business Users (Project Manager / Project Engineer)**:
   - View-only access to the Global Attributes table.
   - Cannot add, edit, or delete attributes globally.
   - Authorized to add and map attributes locally for specific products under their ownership.

### Critical Safeguard Control
- If an Admin makes changes that affect the part number description of any product, users are prevented from creating new CVP requests for that product.
- This block remains in place until the Project Manager/Engineer edits the product and fixes the character limit violations.
"""
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(summary_content)
    print(f"Created: {summary_path}")
    
    # 2. Generate Flowchart
    flowchart_path = os.path.join(epic_dir, f"{safe_epic_name}_flowchart.md")
    flowchart_content = """# Mermaid Flowchart: Mendix

```mermaid
flowchart TD
    Start(["User opens Global<br>Attributes Table"]) --> CheckRole{Check User Role}
    
    %% PM/PE Path
    CheckRole -->|Project Manager / Project Engineer| ViewOnly["Display View-only<br>Table"]
    ViewOnly --> PMEditProd{"Edit Product Name?"}
    PMEditProd -->|No| EndPM(["End"])
    PMEditProd -->|Yes| NavigateProd["Navigate to<br>Product Name page"]
    NavigateProd --> PMAddAttr["Add/Map attribute locally<br>for specific product"]
    PMAddAttr --> EndPM
    
    %% Admin Path
    CheckRole -->|Business Admin / Digital Admin| DisplayEditable["Display Table with<br>Add / Edit options"]
    DisplayEditable --> SelectAction{"Select Action"}
    
    SelectAction -->|Add / Edit Attribute| ValidateImpact{"Impacts Part Number Description<br>of other product names?"}
    
    ValidateImpact -->|No| SaveSuccess["Save Changes"]
    SaveSuccess --> EndAdmin(["End"])
    
    ValidateImpact -->|Yes| ShowWarning["Display warning pop-up:<br>'Changing this attribute will affect...<br>Do you want to continue?'"]
    ShowWarning --> UserChoice{"User clicks Yes or No?"}
    
    UserChoice -->|No| CancelAction["Cancel action,<br>stay on same page"]
    CancelAction --> DisplayEditable
    
    UserChoice -->|Yes| ProceedSave["Save Changes & Apply<br>to Product Names"]
    ProceedSave --> LockProduct["Lock/Block raising new CVP requests<br>for affected product names"]
    LockProduct --> FixLimit{"Character limit fixed<br>in description?"}
    FixLimit -->|No| KeepLocked["CVP requests remain locked"]
    FixLimit -->|Yes| UnlockProduct["Enable raising new<br>CVP requests"]
    UnlockProduct --> EndAdmin
```
"""
    with open(flowchart_path, "w", encoding="utf-8") as f:
        f.write(flowchart_content)
    print(f"Created: {flowchart_path}")
    
    # 3. Generate Missing Requirements
    missing_path = os.path.join(epic_dir, f"{safe_epic_name}_missing_requirements.md")
    missing_content = """# Missing Requirements & Gaps: Mendix

During the analysis of `CVPD-560: Global Attributes - Role access`, the following requirement gaps, ambiguities, and potential contradictions were identified:

### 1. PM/PE Role Contradiction on Attribute Creation
- **Ambiguity**: The user story states that PMs and PEs "cannot add or edit any attributes or attribute value from Global Attribute table" (view-only). However, a note later states: *"Product Manager and Product Engineer can add any new attribute or attribute values for their product name and map it to their product name by clicking on Edit option for the product name."*
- **Gap**: If a PM/PE adds a new attribute or attribute value locally, does it automatically get added to the Global Attributes table behind the scenes? If yes, it bypasses the "view-only" restriction. If no, does the system support "local/product-specific" attributes that do not exist in the Global table? This needs architectural clarification.

### 2. Definition of "Part Number Description Character Limit"
- **Gap**: The story mentions blocking CVP requests "until the part number description character limit is fixed."
  - What is the exact maximum length (character limit) for the part number description?
  - What is the rule or formula used to construct the part number description from attributes (e.g., `<Attribute1> - <Attribute2> - <Attribute3>`)?
  - How is a character limit breach detected? Is it validation on save, or does the system check it dynamically?

### 3. Admin Impact Dashboard / Visibility
- **Gap**: When an Admin clicks "Yes" on the pop-up warning, the system saves the change and blocks CVP requests for all affected products.
  - Is there an automated notification sent to the respective Product Managers/Engineers that their product is locked?
  - Is there an Admin dashboard listing all currently locked products and description violations so they can coordinate fixes?

### 4. Lock Scope & Permissions
- **Gap**: Is the lock on CVP requests global (meaning no user can raise requests for that product) or restricted only to Project Engineers?
- **Gap**: Can an Admin override the block to raise an urgent CVP request even if the character limit is exceeded?
"""
    with open(missing_path, "w", encoding="utf-8") as f:
        f.write(missing_content)
    print(f"Created: {missing_path}")
    
    # 4. Generate QA Scenarios (Excel)
    scenarios = [
        {
            "Scenario ID": "TS_MENDIX_001",
            "Feature": "Global Attributes",
            "Flow Step": "Check User Role (PM/PE)",
            "Preconditions": "User is logged in as Project Manager or Project Engineer.",
            "Test Data": "Role = Project Manager",
            "Steps": "1. Navigate to the Global Attributes page.\\n2. Inspect the Global Attributes data table.\\n3. Look for 'Edit' options next to rows and the 'Add New Attribute' button.",
            "Expected Result": "The table displays in view-only mode.\\nThe 'Edit' links/icons and 'Add New Attribute' button are hidden."
        },
        {
            "Scenario ID": "TS_MENDIX_002",
            "Feature": "Global Attributes",
            "Flow Step": "Check User Role (Admin)",
            "Preconditions": "User is logged in as Business Admin or Digital Admin.",
            "Test Data": "Role = Business Admin",
            "Steps": "1. Navigate to the Global Attributes page.\\n2. Observe options available above and within the table.",
            "Expected Result": "The 'Edit' options next to rows and the 'Add New Attribute' button are visible and active."
        },
        {
            "Scenario ID": "TS_MENDIX_003",
            "Feature": "Global Attributes",
            "Flow Step": "Edit Attribute (No Impact)",
            "Preconditions": "User is logged in as Business Admin.\\nAttribute to edit does NOT impact any part description of product names.",
            "Test Data": "Attribute: 'Color', New Value: 'Matte Black'",
            "Steps": "1. Click 'Edit' next to the target attribute.\\n2. Change the value.\\n3. Click 'Save'.",
            "Expected Result": "The value is saved successfully without any informational pop-ups.\\nUser remains on the attributes list page."
        },
        {
            "Scenario ID": "TS_MENDIX_004",
            "Feature": "Global Attributes",
            "Flow Step": "Edit Attribute Warning (Yes)",
            "Preconditions": "User is logged in as Business Admin.\\nAttribute to edit impacts the part description of one or more product names.",
            "Test Data": "Attribute: 'Housing Type', New Value: 'Dual Row Right Angle'",
            "Steps": "1. Click 'Edit' next to the target attribute.\\n2. Change the value.\\n3. Click 'Save'.\\n4. Observe warning dialog.\\n5. Click 'Yes'.",
            "Expected Result": "Warning pop-up appears: 'Changing this attribute will affect the part number description of other product names. Do you want to continue?'\\nClicking 'Yes' saves the changes, updates affected products, and closes the pop-up."
        },
        {
            "Scenario ID": "TS_MENDIX_005",
            "Feature": "Global Attributes",
            "Flow Step": "Edit Attribute Warning (No)",
            "Preconditions": "User is logged in as Business Admin.\\nAttribute to edit impacts the part description of one or more product names.",
            "Test Data": "Attribute: 'Housing Type', New Value: 'Dual Row Vertical'",
            "Steps": "1. Click 'Edit' next to the target attribute.\\n2. Change the value.\\n3. Click 'Save'.\\n4. Observe warning dialog.\\n5. Click 'No'.",
            "Expected Result": "Warning pop-up appears.\\nClicking 'No' cancels the action, does not save the change, closes the pop-up, and remains on the edit screen with modified values unsaved."
        },
        {
            "Scenario ID": "TS_MENDIX_006",
            "Feature": "Global Attributes",
            "Flow Step": "Lock Product CVP Requests",
            "Preconditions": "Admin has saved an attribute change that affects product part description character limits.",
            "Test Data": "Product Name: 'Molex Terminal A' (Affected, exceeded char limit)",
            "Steps": "1. Log in as Project Manager.\\n2. Navigate to the CVP requests module.\\n3. Attempt to create and raise a new CVP request for 'Molex Terminal A'.",
            "Expected Result": "The system blocks the request creation.\\nAn error message is displayed: 'Cannot raise CVP request. Product part number description character limit is exceeded. Please fix it first.'"
        },
        {
            "Scenario ID": "TS_MENDIX_007",
            "Feature": "Global Attributes",
            "Flow Step": "Unlock Product CVP Requests",
            "Preconditions": "Product 'Molex Terminal A' has CVP requests locked due to description limit violation.",
            "Test Data": "Product Name: 'Molex Terminal A'",
            "Steps": "1. Log in as Product Manager / Engineer.\\n2. Navigate to the product list and click 'Edit' for 'Molex Terminal A'.\\n3. Adjust the local product attribute mapping to fix the description length.\\n4. Save the product description.\\n5. Attempt to create and raise a new CVP request for 'Molex Terminal A'.",
            "Expected Result": "Product description edits save successfully.\\nCVP request creation is unlocked and user can raise the request without error."
        },
        {
            "Scenario ID": "TS_MENDIX_008",
            "Feature": "Global Attributes",
            "Flow Step": "Local Attribute Mapping (PM/PE)",
            "Preconditions": "User is logged in as Project Manager.",
            "Test Data": "Product Name: 'Connector B', Attribute: 'Local Pitch', Value: '1.25mm'",
            "Steps": "1. Navigate to the Product Name page.\\n2. Find 'Connector B' and click 'Edit'.\\n3. Click option to add/map a local attribute or value for this product.\\n4. Fill in values and save.",
            "Expected Result": "PM is able to map and save attribute details for their specific product name successfully, despite having view-only access to the Global Attributes table."
        }
    ]
    
    excel_path = os.path.join(epic_dir, f"{safe_epic_name}_qa_scenarios.xlsx")
    create_scenarios_excel(scenarios, excel_path)
    print(f"Created: {excel_path}")
    
    # 5. Generate self-contained Flowchart HTML Reports (TB and LR options)
    html_path_tb = os.path.join(epic_dir, f"{safe_epic_name}_flowchart_tb.html")
    html_path_lr = os.path.join(epic_dir, f"{safe_epic_name}_flowchart_lr.html")
    
    # Clean up deprecated single HTML files if present
    for old_file in [f"{safe_epic_name}_report.html", f"{safe_epic_name}_flowchart.html"]:
        old_path = os.path.join(epic_dir, old_file)
        if os.path.exists(old_path):
            try:
                os.remove(old_path)
                print(f"Removed deprecated file: {old_path}")
            except Exception:
                pass
                
    # Strip markdown fences and headings from flowchart
    raw_mermaid = flowchart_content
    raw_mermaid = re.sub(r'^#.*?\n+', '', raw_mermaid)
    raw_mermaid = re.sub(r'^```mermaid\s*', '', raw_mermaid, flags=re.IGNORECASE)
    raw_mermaid = re.sub(r'\s*```$', '', raw_mermaid, flags=re.IGNORECASE)
    raw_mermaid = raw_mermaid.strip()
    
    stories_info = [{"key": "CVPD-560", "summary": "Global Attributes - Role access"}]
    
    # Save Top-to-Bottom
    html_content_tb = get_html_content(epic_name, raw_mermaid, 'TB', stories_info)
    with open(html_path_tb, "w", encoding="utf-8") as f:
        f.write(html_content_tb)
    print(f"Created: {html_path_tb}")
    
    # Save Left-to-Right
    html_content_lr = get_html_content(epic_name, raw_mermaid, 'LR', stories_info)
    with open(html_path_lr, "w", encoding="utf-8") as f:
        f.write(html_content_lr)
    print(f"Created: {html_path_lr}")
    print("\nAll outputs generated successfully!")


if __name__ == "__main__":
    main()
