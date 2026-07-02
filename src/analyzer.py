import os
import json
import re
from typing import List, Dict, Any, Tuple
from src.parser import JiraStory
from src.ai_client import GeminiClient
from src.excel_generator import create_scenarios_excel

# System and user prompts for requirements analysis
SYSTEM_INSTRUCTIONS = (
    "You are a Principal Business Systems Analyst and QA Architect. Your job is to analyze "
    "Jira user stories, merge them into a single, cohesive business process flow, and generate "
    "Mermaid flowcharts, QA test scenarios, summaries, and missing requirements reports.\n\n"
    "Ensure your output matches the exact JSON schema requested. Do not return any text outside the JSON."
)

def build_analysis_prompt(epic_name: str, stories: List[JiraStory]) -> str:
    prompt = f"Analyze the following user stories under the Epic/Feature: '{epic_name}'.\n\n"
    
    for story in stories:
        prompt += f"=== USER STORY: {story.key} ===\n"
        prompt += f"Summary: {story.summary}\n"
        prompt += f"Description:\n{story.description}\n"
        if story.linked_stories:
            prompt += f"Linked Stories:\n"
            for link in story.linked_stories:
                prompt += f"  - {link['direction'].capitalize()}ly links to {link['key']} (Type: {link['type']}, Info: {link['description']})\n"
        if story.attachments:
            prompt += f"Attachments referenced in description:\n"
            for att in story.attachments:
                prompt += f"  - Attachment ID: {att['id']}, Filename: {att['name']}\n"
        prompt += "\n"
        
    prompt += """
---
## TASKS

1. **Understand & Merge**: Combine the business logic from all these stories into one unified business process flow. Eliminate duplicate steps. Connect the logical dots between roles, inputs, decision points, and exceptions.
2. **Identify Flow Elements**:
   - Start and End states.
   - User actions vs. automated System actions.
   - Decision points and validation rules.
   - Happy paths (positive), alternate paths, error paths, and permission boundaries.
3. **Generate Mermaid Flowchart**:
   - Output a clean, readable Mermaid diagram using `flowchart TD` syntax.
   - Use standard styles:
     - Rounded edges for Start/End: `Start([Start])`, `End([End])`
     - Rectangles for Actions: `action[Action Name]`
     - Rhombus/Diamonds for Decisions: `decision{Decision Name?}`
     - Subroutines or system calls where appropriate.
     - Keep connection labels short (e.g. `-->|Yes|`, `-->|Admin|`).
     - Keep text inside nodes concise. If a node label is longer than 5 words or 35 characters, insert `<br>` HTML tags to break it into multiple shorter lines (e.g., `ShowWarning["Display warning pop-up:<br>'Changing this...<br>Do you want to continue?'"]`). This prevents the node text from getting cut off or stretched too wide in rendering.
4. **Generate QA Scenarios**:
   - For every decision point, action, validation, and error path, generate specific scenarios.
   - Cover: Positive, Negative, Validation, Permission, Boundary, and Exception cases.
   - For each scenario, provide:
     - **scenario_id**: Unique ID (e.g., TS_<EPIC>_<NUMBER>)
     - **feature**: The feature/component name
     - **flow_step**: The specific step in the flow this tests
     - **preconditions**: System state before test
     - **test_data**: Values, roles, or configurations to use
     - **steps**: Bulleted or numbered list of test steps
     - **expected_result**: Expected system behavior
5. **Identify Gaps / Missing Requirements**:
   - Critically evaluate the user stories.
   - Spot missing validations, logical contradictions (e.g., if one part says a user is view-only, but another says they can edit via a different path), ambiguous paths, missing dependencies, or unaddressed error states. Do not resolve them yourself; list them explicitly.
6. **Provide Summary**:
   - A short, high-level business process description that a product owner can read to understand how this epic works.

---
## OUTPUT SCHEMA
You MUST respond with a single JSON object containing these keys:
{
  "flowchart": "Mermaid flowchart TD code string here",
  "summary": "Markdown-formatted business summary string here",
  "missing_requirements": "Markdown-formatted missing requirements and gaps report here",
  "scenarios": [
    {
      "scenario_id": "TS_EPIC_001",
      "feature": "Feature Name",
      "flow_step": "Flow Step Name",
      "preconditions": "Preconditions here",
      "test_data": "Test data here",
      "steps": "1. Step 1\\n2. Step 2",
      "expected_result": "Expected result here"
    }
  ]
}
"""
    return prompt

class RequirementsAnalyzer:
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-1.5-flash"):
        self.client = GeminiClient(api_key=api_key, model=model)
        
    def analyze_epic(self, epic_name: str, stories: List[JiraStory], 
                     attachment_dir: Optional[str] = None) -> Dict[str, Any]:
        """
        Runs the full analysis for a list of stories under an epic.
        """
        # Formulate prompt
        prompt = build_analysis_prompt(epic_name, stories)
        
        # Determine if we have any screenshots available locally
        screenshot_paths = []
        if attachment_dir and os.path.exists(attachment_dir):
            for story in stories:
                for att in story.attachments:
                    att_path = os.path.join(attachment_dir, att['name'])
                    if os.path.exists(att_path):
                        print(f"Including local attachment: {att['name']}")
                        screenshot_paths.append(att_path)
                        
        print(f"Calling Gemini API to analyze epic '{epic_name}' with {len(stories)} stories and {len(screenshot_paths)} images...")
        
        # Call Gemini (with system instructions prefix in prompt or using system_instruction if available)
        full_prompt = f"{SYSTEM_INSTRUCTIONS}\n\n{prompt}"
        response_text = self.client.generate_content(
            prompt=full_prompt, 
            image_paths=screenshot_paths, 
            json_mode=True
        )
        
        # Clean response text if there is any markdown wrapping (sometimes models return ```json ... ``` despite json_mode)
        cleaned_text = response_text.strip()
        if cleaned_text.startswith("```json"):
            cleaned_text = cleaned_text[7:]
        if cleaned_text.endswith("```"):
            cleaned_text = cleaned_text[:-3]
        cleaned_text = cleaned_text.strip()
        
        try:
            result = json.loads(cleaned_text)
            return result
        except json.JSONDecodeError as e:
            print("Failed to decode JSON from AI response. Raw output:")
            print(response_text)
            # Try to rescue by extracting JSON block
            match = re.search(r'\{.*\}', cleaned_text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(0))
                except Exception:
                    pass
            raise Exception(f"Failed to parse Gemini output as JSON: {e}")

def get_html_content(epic_name: str, raw_mermaid: str, direction: str, stories_info: List[Dict[str, str]]) -> str:
    """
    Generates flowchart-only HTML content with interactive pan & zoom controls,
    adjusting the Mermaid direction to TB or LR, and rendering story details.
    Uses custom styles, fonts, and grid lines for a whiteboard Miro-like design.
    """
    title = f"Business Process Flowchart ({direction}): {epic_name}"
    header_title = f"{epic_name} Flowchart ({'Top-to-Bottom' if direction == 'TB' else 'Left-to-Right'})"
    
    # Adjust Mermaid direction in string
    if direction == 'LR':
        adjusted_mermaid = re.sub(r'^flowchart\s+(TD|TB|BT|RL)', 'flowchart LR', raw_mermaid, flags=re.IGNORECASE)
    else:
        adjusted_mermaid = re.sub(r'^flowchart\s+(LR|RL|BT)', 'flowchart TD', raw_mermaid, flags=re.IGNORECASE)
        
    # Parse node IDs and group them dynamically for styling classes using re.finditer
    start_end_nodes = []
    decision_nodes = []
    action_nodes = []
    warning_nodes = []
    success_nodes = []
    
    for match in re.finditer(r'\b(\w+)\s*(\{|\(\[|\[)', adjusted_mermaid):
        node_id = match.group(1)
        shape = match.group(2)
        
        # Skip Mermaid keywords
        if node_id.lower() in ['flowchart', 'subgraph', 'click', 'style', 'classdef', 'class']:
            continue
            
        if shape == '{':
            if node_id not in decision_nodes:
                decision_nodes.append(node_id)
        elif shape == '([':
            if node_id not in start_end_nodes:
                start_end_nodes.append(node_id)
        elif shape == '[':
            # Check context line text for semantic categorization
            start_pos = match.start()
            end_of_line = adjusted_mermaid.find('\n', start_pos)
            line = adjusted_mermaid[start_pos:end_of_line] if end_of_line != -1 else adjusted_mermaid[start_pos:]
            text_content = line.lower()
            
            if 'unlock' in text_content:
                if node_id not in success_nodes:
                    success_nodes.append(node_id)
            elif any(w in text_content for w in ['lock', 'warning', 'block', 'error', 'fail', 'deny']):
                if node_id not in warning_nodes:
                    warning_nodes.append(node_id)
            elif any(s in text_content for s in ['success', 'save', 'proceed', 'allow', 'enable']):
                if node_id not in success_nodes:
                    success_nodes.append(node_id)
            else:
                if node_id not in action_nodes:
                    action_nodes.append(node_id)

    # Append styles only if classes aren't manually defined in the Mermaid code
    if "classDef" not in raw_mermaid:
        styling_lines = [
            "",
            "    %% Styling Classes",
            "    classDef startEnd fill:#f3e8ff,stroke:#a855f7,stroke-width:2px,color:#6b21a8,font-weight:600;",
            "    classDef decision fill:#ffedd5,stroke:#f97316,stroke-width:2px,color:#9a3412,font-weight:600;",
            "    classDef action fill:#e0f2fe,stroke:#0ea5e9,stroke-width:2px,color:#0369a1,font-weight:500;",
            "    classDef warning fill:#fee2e2,stroke:#ef4444,stroke-width:2px,color:#991b1b,font-weight:600;",
            "    classDef success fill:#dcfce7,stroke:#22c55e,stroke-width:2px,color:#15803d,font-weight:600;"
        ]
        if start_end_nodes:
            styling_lines.append(f"    class {','.join(start_end_nodes)} startEnd;")
        if decision_nodes:
            styling_lines.append(f"    class {','.join(decision_nodes)} decision;")
        if action_nodes:
            styling_lines.append(f"    class {','.join(action_nodes)} action;")
        if warning_nodes:
            styling_lines.append(f"    class {','.join(warning_nodes)} warning;")
        if success_nodes:
            styling_lines.append(f"    class {','.join(success_nodes)} success;")
            
        adjusted_mermaid = adjusted_mermaid.rstrip() + "\n" + "\n".join(styling_lines)

    # Construct stories HTML
    stories_html_parts = []
    for s in stories_info:
        part = f"""
            <div class="story-item">
                <span class="story-badge">{s['key']}</span>
                <span class="story-summary">{s['summary']}</span>
            </div>"""
        stories_html_parts.append(part)
    stories_html = "\n".join(stories_html_parts)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;700&family=Quicksand:wght@500;600;700&display=swap');
        
        body {{
            font-family: 'Quicksand', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            line-height: 1.6;
            color: #334155;
            max-width: 1400px;
            margin: 0 auto;
            padding: 40px 20px;
            background-color: #f1f5f9;
            background-image: radial-gradient(#cbd5e1 1.5px, transparent 1.5px);
            background-size: 24px 24px;
            display: flex;
            flex-direction: column;
            align-items: center;
        }}
        .card {{
            background-color: #ffffff;
            padding: 40px;
            border-radius: 24px;
            box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.05), 0 8px 10px -6px rgba(15, 23, 42, 0.05);
            border: 2px solid #e2e8f0;
            width: 100%;
            box-sizing: border-box;
            display: flex;
            flex-direction: column;
        }}
        .header {{
            border-bottom: 2px dashed #e2e8f0;
            padding-bottom: 25px;
            margin-bottom: 30px;
            text-align: center;
        }}
        .header h1 {{
            font-family: 'Outfit', sans-serif;
            color: #0f172a;
            margin: 0;
            font-size: 2.6rem;
            font-weight: 700;
            letter-spacing: -0.02em;
        }}
        .story-list {{
            margin-top: 20px;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 12px;
        }}
        .story-item {{
            display: flex;
            align-items: center;
            gap: 14px;
            font-size: 1.15rem;
            background-color: #f8fafc;
            padding: 8px 20px;
            border-radius: 30px;
            border: 2px solid #e2e8f0;
            max-width: 90%;
            box-shadow: 0 2px 4px rgba(0,0,0,0.02);
            transition: all 0.2s;
        }}
        .story-item:hover {{
            transform: translateY(-1px);
            box-shadow: 0 4px 6px rgba(0,0,0,0.04);
            border-color: #cbd5e1;
        }}
        .story-badge {{
            background: linear-gradient(135deg, #3b82f6, #1d4ed8);
            color: #ffffff;
            font-weight: 700;
            padding: 4px 14px;
            border-radius: 20px;
            font-size: 0.9rem;
            white-space: nowrap;
            letter-spacing: 0.02em;
        }}
        .story-summary {{
            color: #1e293b;
            font-weight: 600;
            text-align: left;
        }}
        .canvas-container {{
            width: 100%;
            height: 65vh;
            border: 3px dashed #cbd5e1;
            border-radius: 20px;
            background-color: #fafafa;
            position: relative;
            overflow: hidden;
            box-shadow: inset 0 2px 8px rgba(0,0,0,0.02);
        }}
        .mermaid-canvas {{
            width: 100%;
            height: 100%;
            margin: 0;
            padding: 0;
            cursor: grab;
        }}
        .mermaid-canvas:active {{
            cursor: grabbing;
        }}
        /* Force Quicksand font inside SVG nodes and style them nicely */
        .mermaid-canvas svg * {{
            font-family: 'Quicksand', sans-serif !important;
        }}
        .mermaid-canvas svg .node text {{
            font-size: 13px !important;
            font-weight: 500 !important;
        }}
        /* Styling control box instruction */
        .instruction {{
            position: absolute;
            bottom: 15px;
            right: 15px;
            background-color: rgba(15, 23, 42, 0.85);
            backdrop-filter: blur(4px);
            color: #ffffff;
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 500;
            pointer-events: none;
            box-shadow: 0 4px 6px rgba(0,0,0,0.08);
            display: flex;
            align-items: center;
            gap: 6px;
        }}
    </style>
    <!-- Load svg-pan-zoom library -->
    <script src="https://cdn.jsdelivr.net/npm/svg-pan-zoom@3.6.1/dist/svg-pan-zoom.min.js"></script>
</head>
<body>
    <div class="card">
        <div class="header">
            <h1>{header_title}</h1>
            <div class="story-list">
                {stories_html}
            </div>
        </div>
        
        <div class="canvas-container">
            <div class="mermaid-canvas" id="diagram-container">
{adjusted_mermaid}
            </div>
            <div class="instruction">💡 Drag to Pan | Scroll or Use Buttons to Zoom</div>
        </div>
    </div>

    <!-- Load Mermaid & initialize pan-zoom -->
    <script type="module">
        import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs';
        mermaid.initialize({{
            startOnLoad: false,
            theme: 'base',
            themeVariables: {{
                fontFamily: '"Quicksand", sans-serif',
                fontSize: '13px',
                nodePadding: '20px',
                lineColor: '#64748b',
                textColor: '#0f172a',
                mainBkg: '#ffffff',
                nodeBorder: '#cbd5e1'
            }}
        }});
        
        async function drawDiagram() {{
            const container = document.getElementById("diagram-container");
            const code = container.textContent.trim();
            
            try {{
                // Render SVG
                const {{ svg }} = await mermaid.render('flowchart-svg-element', code);
                container.innerHTML = svg;
                
                const svgEl = container.querySelector('svg');
                if (svgEl) {{
                    // Set full dimensions to allow svg-pan-zoom control
                    svgEl.setAttribute('width', '100%');
                    svgEl.setAttribute('height', '100%');
                    svgEl.style.width = '100%';
                    svgEl.style.height = '100%';
                    
                    // Initialize svg-pan-zoom
                    window.zoomInstance = svgPanZoom(svgEl, {{
                        zoomEnabled: true,
                        controlIconsEnabled: true,
                        fit: true,
                        center: true,
                        minZoom: 0.1,
                        maxZoom: 15,
                        zoomScaleSensitivity: 0.2
                    }});
                }}
            }} catch (err) {{
                console.error("Mermaid render error:", err);
                container.innerHTML = `<div style="color: #ef4444; padding: 20px; font-weight: 500;">Failed to render flowchart: ${{err.message}}</div>`;
            }}
        }}
        
        window.addEventListener("DOMContentLoaded", drawDiagram);
    </script>
</body>
</html>
"""



def save_epic_outputs(epic_name: str, analysis_result: Dict[str, Any], output_dir: str, stories: List[JiraStory]):
    """
    Saves the analyzed flowchart, scenarios, summary, and gaps into the output directory.
    """
    safe_epic_name = "".join([c if c.isalnum() or c in (' ', '_', '-') else '' for c in epic_name]).strip().replace(' ', '_')
    epic_dir = os.path.join(output_dir, safe_epic_name)
    os.makedirs(epic_dir, exist_ok=True)
    
    # Extract stories info for HTML header
    stories_info = [{"key": s.key, "summary": s.summary} for s in stories]
    
    # 1. Save flowchart
    flowchart_path = os.path.join(epic_dir, f"{safe_epic_name}_flowchart.md")
    flowchart_content = analysis_result.get("flowchart", "No flowchart generated.")
    # Ensure it is wrapped in mermaid tags
    if "```mermaid" not in flowchart_content:
        flowchart_content = f"```mermaid\n{flowchart_content}\n```"
    with open(flowchart_path, "w", encoding="utf-8") as f:
        f.write(f"# Mermaid Flowchart: {epic_name}\n\n{flowchart_content}\n")
    print(f"Saved flowchart to: {flowchart_path}")
    
    # 2. Save QA scenarios Excel
    excel_path = os.path.join(epic_dir, f"{safe_epic_name}_qa_scenarios.xlsx")
    scenarios = analysis_result.get("scenarios", [])
    create_scenarios_excel(scenarios, excel_path)
    print(f"Saved {len(scenarios)} QA scenarios to: {excel_path}")
    
    # 3. Save Summary
    summary_path = os.path.join(epic_dir, f"{safe_epic_name}_summary.md")
    summary_content = analysis_result.get("summary", "No summary generated.")
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(f"# Process Summary: {epic_name}\n\n{summary_content}\n")
    print(f"Saved process summary to: {summary_path}")
    
    # 4. Save Missing Requirements
    missing_path = os.path.join(epic_dir, f"{safe_epic_name}_missing_requirements.md")
    missing_content = analysis_result.get("missing_requirements", "No missing requirements identified.")
    with open(missing_path, "w", encoding="utf-8") as f:
        f.write(f"# Missing Requirements & Gaps: {epic_name}\n\n{missing_content}\n")
    print(f"Saved missing requirements to: {missing_path}")
    
    # 5. Save self-contained Flowchart HTML Reports (TB and LR options)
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
    raw_mermaid = analysis_result.get("flowchart", "")
    raw_mermaid = re.sub(r'^#.*?\n+', '', raw_mermaid)
    raw_mermaid = re.sub(r'^```mermaid\s*', '', raw_mermaid, flags=re.IGNORECASE)
    raw_mermaid = re.sub(r'\s*```$', '', raw_mermaid, flags=re.IGNORECASE)
    raw_mermaid = raw_mermaid.strip()
    
    # Save Top-to-Bottom
    html_content_tb = get_html_content(epic_name, raw_mermaid, 'TB', stories_info)
    with open(html_path_tb, "w", encoding="utf-8") as f:
        f.write(html_content_tb)
    print(f"Saved TB HTML flowchart to: {html_path_tb}")
    
    # Save Left-to-Right
    html_content_lr = get_html_content(epic_name, raw_mermaid, 'LR', stories_info)
    with open(html_path_lr, "w", encoding="utf-8") as f:
        f.write(html_content_lr)
    print(f"Saved LR HTML flowchart to: {html_path_lr}")




