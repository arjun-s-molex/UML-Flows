# Missing Requirements & Gaps: Mendix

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
