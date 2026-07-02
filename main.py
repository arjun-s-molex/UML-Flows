import os
import argparse
import sys
from typing import List, Dict
from src.parser import parse_jira_xml, JiraStory
from src.analyzer import RequirementsAnalyzer, save_epic_outputs

def find_xml_files(directory: str) -> List[str]:
    """
    Recursively finds all XML files in the specified directory.
    """
    if os.path.isfile(directory) and directory.lower().endswith('.xml'):
        return [directory]
        
    xml_files = []
    if not os.path.exists(directory):
        print(f"Error: Directory or file does not exist: {directory}")
        return []
        
    for root, _, files in os.walk(directory):
        for file in files:
            if file.lower().endswith('.xml'):
                xml_files.append(os.path.join(root, file))
    return xml_files

def main():
    parser = argparse.ArgumentParser(
        description="Jira XML Export to Business Process Flow & QA Scenarios Generator."
    )
    parser.add_argument(
        "--input-dir", "-i",
        default="UserStories",
        help="Path to the directory containing Jira XML exports or a single XML file (default: UserStories)"
    )
    parser.add_argument(
        "--output-dir", "-o",
        default="Outputs",
        help="Path to the directory where generated files should be saved (default: Outputs)"
    )
    parser.add_argument(
        "--attachments-dir", "-a",
        default="",
        help="Path to the directory containing attachments/screenshots (default: same as input-dir)"
    )
    parser.add_argument(
        "--api-key", "-k",
        default="",
        help="Gemini API Key (optional, defaults to GEMINI_API_KEY environment variable)"
    )
    parser.add_argument(
        "--model", "-m",
        default="gemini-1.5-flash",
        help="Gemini model to use (default: gemini-1.5-flash)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse XML files and group them, but do not call the Gemini API."
    )
    
    args = parser.parse_args()
    
    # Resolve API Key
    api_key = args.api_key or os.environ.get("GEMINI_API_KEY")
    if not api_key and not args.dry_run:
        # Prompt user if key is missing and they are not in dry-run
        print("WARNING: GEMINI_API_KEY environment variable or --api-key argument is not set.")
        print("If you plan to run this, please set the key in a .env file or pass it as an argument.")
        print("Running in dry-run mode instead...")
        args.dry_run = True

    # 1. Discover files
    xml_files = find_xml_files(args.input_dir)
    if not xml_files:
        print(f"No XML files found in '{args.input_dir}'. Exiting.")
        sys.exit(1)
        
    print(f"Found {len(xml_files)} XML file(s) to process.")
    
    # 2. Parse stories
    all_stories: List[JiraStory] = []
    for file_path in xml_files:
        try:
            stories = parse_jira_xml(file_path)
            all_stories.extend(stories)
            print(f"  Parsed {len(stories)} stories from: {os.path.basename(file_path)}")
        except Exception as e:
            print(f"  Failed to parse {file_path}: {e}")
            
    if not all_stories:
        print("No user stories successfully parsed. Exiting.")
        sys.exit(1)
        
    print(f"Total stories parsed: {len(all_stories)}")
    
    # 3. Group stories by Epic
    epics_map: Dict[str, List[JiraStory]] = {}
    for story in all_stories:
        epic_name = story.epic or "Unassigned Epic"
        if epic_name not in epics_map:
            epics_map[epic_name] = []
        epics_map[epic_name].append(story)
        
    print(f"Grouped stories into {len(epics_map)} Epic/Feature(s):")
    for epic_name, stories in epics_map.items():
        print(f"  - Epic: '{epic_name}' ({len(stories)} stories)")
        for s in stories:
            print(f"    * {s.key}: {s.summary}")
            
    # Resolve attachments directory
    attachments_dir = args.attachments_dir or (args.input_dir if os.path.isdir(args.input_dir) else os.path.dirname(args.input_dir))
    
    # 4. Perform AI analysis & generate outputs
    if args.dry_run:
        print("\n[Dry Run] Parsing and grouping completed successfully. No API calls will be made.")
        sys.exit(0)
        
    print("\nStarting AI analysis and output generation...")
    analyzer = RequirementsAnalyzer(api_key=api_key, model=args.model)
    
    success_count = 0
    failure_count = 0
    
    for epic_name, stories in epics_map.items():
        try:
            print(f"\nProcessing Epic: '{epic_name}'...")
            result = analyzer.analyze_epic(epic_name, stories, attachment_dir=attachments_dir)
            save_epic_outputs(epic_name, result, args.output_dir, stories)
            print(f"Successfully processed Epic: '{epic_name}'")
            success_count += 1
        except Exception as e:
            print(f"Failed to process Epic '{epic_name}': {e}")
            failure_count += 1
            
    print(f"\nExecution finished. Successful Epics: {success_count}, Failed Epics: {failure_count}")

if __name__ == "__main__":
    main()
