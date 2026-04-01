import kicad_sch_api as ksa
from pathlib import Path
import time

class SchematicGenerator:
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)
        self.sch_file = self.project_path / f"{self.project_path.stem}.kicad_sch"
        self.sch = None

    def start_new_schematic(self):
        self.sch = ksa.create_schematic(self.project_path.stem)
        self.save()
        return "New schematic created"

    def execute_step(self, step: dict):
        if not self.sch:
            self.start_new_schematic()

        action = step["action"]
        if action == "place_component":
            self.sch.components.add(
                lib_id=step["symbol"],
                reference=step["reference"],
                value=step["value"],
                position=step.get("position", (100, 100)),
                footprint=step.get("footprint")
            )
        elif action == "connect":
            self.sch.add_wire_between_pins(step["from"]["ref"], step["from"]["pin"],
                                           step["to"]["ref"], step["to"]["pin"])
        elif action == "add_power_symbol":
            self.sch.components.add(lib_id=f"power:{step['type']}", reference=step.get("ref", "PWR"),
                                    value=step["type"], position=step.get("position", (50, 50)))
        elif action == "add_label":
            self.sch.add_label(step["text"], position=step.get("position", (100, 100)))

        self.save()
        return f"✓ {action} completed"

    def save(self):
        self.sch.save(str(self.sch_file))