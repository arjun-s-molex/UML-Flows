import xml.etree.ElementTree as ET
import html
import re
import os
from typing import List, Dict, Any, Optional

def clean_html(html_content: str) -> str:
    """
    Decodes HTML entities and converts common HTML tags into clean Markdown-like text
    for easier processing by the LLM.
    """
    if not html_content:
        return ""
    
    # Unescape HTML entities (e.g., &lt;p&gt; -> <p>)
    text = html.unescape(html_content)
    
    # Replace headers
    text = re.sub(r'<h1>(.*?)</h1>', r'# \1\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<h2>(.*?)</h2>', r'## \1\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<h3>(.*?)</h3>', r'### \1\n', text, flags=re.IGNORECASE)
    
    # Convert lists
    text = re.sub(r'<li>(.*?)</li>', r'* \1\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<ul>', r'\n', text, flags=re.IGNORECASE)
    text = re.sub(r'</ul>', r'\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<ol>', r'\n', text, flags=re.IGNORECASE)
    text = re.sub(r'</ol>', r'\n', text, flags=re.IGNORECASE)
    
    # Convert bold / italics
    text = re.sub(r'<b>(.*?)</b>', r'**\1**', text, flags=re.IGNORECASE)
    text = re.sub(r'<strong>(.*?)</strong>', r'**\1**', text, flags=re.IGNORECASE)
    text = re.sub(r'<i>(.*?)</i>', r'*\1*', text, flags=re.IGNORECASE)
    text = re.sub(r'<em>(.*?)</em>', r'*\1*', text, flags=re.IGNORECASE)
    
    # Line breaks and paragraphs
    text = re.sub(r'<br\s*/?>', r'\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<p>(.*?)</p>', r'\1\n\n', text, flags=re.IGNORECASE)
    
    # Clean up image tags to simple [Image: filename] references
    text = re.sub(r'<img[^>]*alt="([^"]+)"[^>]*>', r'[Image: \1]', text, flags=re.IGNORECASE)
    text = re.sub(r'<img[^>]*src="([^"]+)"[^>]*>', r'[Image: \1]', text, flags=re.IGNORECASE)
    
    # Strip any remaining HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Clean up excessive newlines
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    return text.strip()

class JiraStory:
    def __init__(self, key: str, summary: str, description: str, epic: str, 
                 linked_stories: List[Dict[str, str]], attachments: List[Dict[str, str]],
                 story_points: Optional[float] = None, sprint: Optional[str] = None):
        self.key = key
        self.summary = summary
        self.raw_description = description
        self.description = clean_html(description)
        self.epic = epic or "Unassigned Epic"
        self.linked_stories = linked_stories
        self.attachments = attachments
        self.story_points = story_points
        self.sprint = sprint

    def to_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "summary": self.summary,
            "description": self.description,
            "epic": self.epic,
            "linked_stories": self.linked_stories,
            "attachments": self.attachments,
            "story_points": self.story_points,
            "sprint": self.sprint
        }

    def __str__(self) -> str:
        return f"[{self.key}] {self.summary} (Epic: {self.epic})"

def parse_jira_xml(file_path: str) -> List[JiraStory]:
    """
    Parses a Jira XML export file and returns a list of JiraStory objects.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"XML file not found: {file_path}")
        
    tree = ET.parse(file_path)
    root = tree.getroot()
    
    stories = []
    
    # Find all issue items (under channel/item)
    for item in root.findall('.//item'):
        key_elem = item.find('key')
        key = key_elem.text if key_elem is not None else ""
        
        summary_elem = item.find('summary')
        summary = summary_elem.text if summary_elem is not None else ""
        
        desc_elem = item.find('description')
        description = desc_elem.text if desc_elem is not None else ""
        
        # Extract Epic Link
        epic = ""
        # Search in customfields
        for customfield in item.findall('.//customfield'):
            cf_name = customfield.find('customfieldname')
            if cf_name is not None and cf_name.text == "Epic Link":
                cf_value = customfield.find('.//customfieldvalue')
                if cf_value is not None:
                    epic = cf_value.text
                    break
        
        # If epic link is not found, check parent
        if not epic:
            parent_elem = item.find('parent')
            if parent_elem is not None:
                epic = parent_elem.text
        
        # Extract Story Points
        story_points = None
        for customfield in item.findall('.//customfield'):
            cf_name = customfield.find('customfieldname')
            if cf_name is not None and cf_name.text == "Story Points":
                cf_value = customfield.find('.//customfieldvalue')
                if cf_value is not None:
                    try:
                        story_points = float(cf_value.text)
                    except ValueError:
                        pass
                    break
                    
        # Extract Sprint
        sprint = None
        for customfield in item.findall('.//customfield'):
            cf_name = customfield.find('customfieldname')
            if cf_name is not None and cf_name.text == "Sprint":
                cf_values = customfield.findall('.//customfieldvalue')
                if cf_values:
                    # Sprints can be multiple, grab the first or join them
                    sprint = ", ".join([v.text for v in cf_values if v.text])
                    break
                    
        # Extract Attachments
        attachments = []
        attachments_elem = item.find('attachments')
        if attachments_elem is not None:
            for attachment in attachments_elem.findall('attachment'):
                att_id = attachment.get('id', '')
                att_name = attachment.get('name', '')
                attachments.append({
                    "id": att_id,
                    "name": att_name
                })
                
        # Extract Linked Stories
        linked_stories = []
        issuelinks_elem = item.find('issuelinks')
        if issuelinks_elem is not None:
            for linktype in issuelinks_elem.findall('issuelinktype'):
                typename_elem = linktype.find('name')
                typename = typename_elem.text if typename_elem is not None else ""
                
                # Check outward links
                outward = linktype.find('outwardlinks')
                if outward is not None:
                    out_desc = outward.get('description', '')
                    for issue in outward.findall('issuelink'):
                        key_link = issue.find('.//key')
                        if key_link is not None:
                            linked_stories.append({
                                "key": key_link.text,
                                "type": typename,
                                "direction": "outward",
                                "description": out_desc
                            })
                            
                # Check inward links
                inward = linktype.find('inwardlinks')
                if inward is not None:
                    in_desc = inward.get('description', '')
                    for issue in inward.findall('issuelink'):
                        key_link = issue.find('.//key')
                        if key_link is not None:
                            linked_stories.append({
                                "key": key_link.text,
                                "type": typename,
                                "direction": "inward",
                                "description": in_desc
                            })
                            
        story = JiraStory(
            key=key,
            summary=summary,
            description=description,
            epic=epic,
            linked_stories=linked_stories,
            attachments=attachments,
            story_points=story_points,
            sprint=sprint
        )
        stories.append(story)
        
    return stories

if __name__ == "__main__":
    # Small test
    import sys
    if len(sys.argv) > 1:
        test_file = sys.argv[1]
        try:
            stories = parse_jira_xml(test_file)
            print(f"Parsed {len(stories)} stories:")
            for s in stories:
                print(s)
                print(f"  Description length: {len(s.description)}")
                print(f"  Attachments: {s.attachments}")
                print(f"  Links: {s.linked_stories}")
                print("-" * 40)
        except Exception as e:
            print(f"Error: {e}")
    else:
        print("Please provide a path to a Jira XML export file to run parser tests.")
