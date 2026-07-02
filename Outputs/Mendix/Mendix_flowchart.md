# Mermaid Flowchart: Mendix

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
