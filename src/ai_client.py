import os
import json
import base64
import requests
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

class GeminiClient:
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-1.5-flash"):
        """
        Initializes the Gemini client. If api_key is not provided, it tries to load it
        from the GEMINI_API_KEY environment variable.
        """
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        self.model = model
        self.use_sdk = False
        
        # Check if the official SDK is installed
        try:
            from google import genai
            from google.genai import types
            self.genai = genai
            self.types = types
            self.use_sdk = True
        except ImportError:
            self.use_sdk = False
            
    def _call_api_rest(self, prompt: str, image_paths: List[str], json_mode: bool) -> str:
        """
        Fallback REST call to Gemini API using requests.
        """
        if not self.api_key:
            raise ValueError(
                "Gemini API Key is not set. Please set the GEMINI_API_KEY environment variable "
                "or pass it to the client, or place it in a .env file."
            )
            
        # Use gemini-1.5-flash or gemini-2.5-flash REST endpoint
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        
        # Build contents structure
        parts = [{"text": prompt}]
        
        # Process images if any
        for path in image_paths:
            if not os.path.exists(path):
                print(f"Warning: Image file not found: {path}")
                continue
                
            mime_type = "image/png"
            if path.lower().endswith(".jpg") or path.lower().endswith(".jpeg"):
                mime_type = "image/jpeg"
            elif path.lower().endswith(".webp"):
                mime_type = "image/webp"
                
            try:
                with open(path, "rb") as f:
                    image_data = base64.b64encode(f.read()).decode("utf-8")
                parts.append({
                    "inlineData": {
                        "mimeType": mime_type,
                        "data": image_data
                    }
                })
            except Exception as e:
                print(f"Error encoding image {path}: {e}")
                
        payload = {
            "contents": [
                {
                    "parts": parts
                }
            ]
        }
        
        # Configure JSON mode if requested
        if json_mode:
            payload["generationConfig"] = {
                "responseMimeType": "application/json"
            }
            
        headers = {
            "Content-Type": "application/json"
        }
        
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code != 200:
            raise Exception(f"Gemini API request failed ({response.status_code}): {response.text}")
            
        resp_json = response.json()
        try:
            text_result = resp_json["candidates"][0]["content"]["parts"][0]["text"]
            return text_result
        except (KeyError, IndexError) as e:
            raise Exception(f"Failed to parse REST response structure: {resp_json}. Error: {e}")

    def generate_content(self, prompt: str, image_paths: Optional[List[str]] = None, json_mode: bool = False) -> str:
        """
        Sends a request to the Gemini model and returns the text response.
        Supports optional image paths for multimodal inputs.
        """
        image_paths = image_paths or []
        
        # If SDK is available, try using it
        if self.use_sdk:
            try:
                # Setup client
                client = self.genai.Client(api_key=self.api_key)
                
                # Setup contents
                contents = [prompt]
                
                # Add images
                for path in image_paths:
                    if not os.path.exists(path):
                        print(f"Warning: Image file not found: {path}")
                        continue
                    # Load image using PIL or raw bytes depending on sdk version
                    from PIL import Image
                    try:
                        img = Image.open(path)
                        contents.append(img)
                    except Exception as e:
                        print(f"Error loading image {path} for SDK: {e}")
                        
                config = {}
                if json_mode:
                    config["response_mime_type"] = "application/json"
                    
                response = client.models.generate_content(
                    model=self.model,
                    contents=contents,
                    config=config
                )
                return response.text
            except Exception as e:
                print(f"SDK call failed, trying REST fallback. Error: {e}")
                # Fall through to REST if SDK fails
                
        # REST Call (fallback or default if SDK not available)
        return self._call_api_rest(prompt, image_paths, json_mode)

if __name__ == "__main__":
    # Test block
    client = GeminiClient()
    print(f"Gemini Client initialized. Using SDK: {client.use_sdk}")
    if client.api_key:
        try:
            res = client.generate_content("Respond with JSON: {'status': 'success'}", json_mode=True)
            print("Response:", res)
        except Exception as e:
            print("Error calling API:", e)
    else:
        print("No API key available for testing.")
