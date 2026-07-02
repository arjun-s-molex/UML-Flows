# Process Summary: Mendix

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
