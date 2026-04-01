import requests, json, os
from pathlib import Path

class GrokClient:
    def __init__(self):
        config_path = Path(__file__).parent / "config.json"
        with open(config_path) as f:
            self.config = json.load(f)
        self.api_key = self.config["xai_api_key"]
        self.model = self.config["default_model"]

    def generate_steps(self, prompt: str, project_name: str):
        system_prompt = """You are an expert electronics engineer. 
Output ONLY valid JSON with this exact structure for a KiCad schematic:
{
  "project_name": "...",
  "component_library": [array of {ref, symbol, value, pins: [{number, name, type, alt_functions}]} ],
  "steps": [array of step objects: place_component, connect, add_power_symbol, add_label, etc.]
}
Use only real KiCad library symbols (Device:R, MCU_ATmega328P, etc.).
Never add extra text."""
        
        response = requests.post(
            "https://api.x.ai/v1/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Project: {project_name}\n\n{prompt}"}
                ],
                "temperature": 0.3,
                "max_tokens": 8000
            }
        )
        response.raise_for_status()
        raw = response.json()
        content = raw["choices"][0]["message"]["content"]
        try:
            parsed = json.loads(content)
            return raw, parsed
        except:
            raise ValueError("Grok did not return valid JSON")