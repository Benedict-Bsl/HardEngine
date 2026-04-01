import json, os, sqlite3, datetime
from pathlib import Path

class Persistence:
    def __init__(self):
        self.history_dir = Path(os.path.expanduser("~/.kicad/ai_schematic_agent/history"))
        self.history_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.history_dir / "index.db"
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""CREATE TABLE IF NOT EXISTS generations (
            id TEXT PRIMARY KEY,
            project_name TEXT,
            timestamp TEXT,
            prompt TEXT,
            raw_response TEXT,
            parsed_json TEXT
        )""")
        conn.commit()
        conn.close()

    def save_generation(self, project_name: str, prompt: str, raw_response: dict, parsed: dict):
        gen_id = f"gen_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
        data = {
            "id": gen_id,
            "project_name": project_name,
            "timestamp": datetime.datetime.now().isoformat(),
            "prompt": prompt,
            "raw_response": json.dumps(raw_response),
            "parsed_json": json.dumps(parsed)
        }
        conn = sqlite3.connect(self.db_path)
        conn.execute("INSERT INTO generations VALUES (?,?,?,?,?,?)",
                     (gen_id, project_name, data["timestamp"], prompt, data["raw_response"], data["parsed_json"]))
        conn.commit()
        conn.close()

        # Also save full JSON for easy inspection
        with open(self.history_dir / f"{gen_id}.json", "w") as f:
            json.dump(data, f, indent=2)
        return gen_id

    def list_projects(self):
        conn = sqlite3.connect(self.db_path)
        res = conn.execute("SELECT DISTINCT project_name FROM generations ORDER BY timestamp DESC").fetchall()
        conn.close()
        return [r[0] for r in res]

    def list_generations(self, project_name):
        conn = sqlite3.connect(self.db_path)
        res = conn.execute("SELECT id, timestamp FROM generations WHERE project_name=? ORDER BY timestamp DESC", (project_name,)).fetchall()
        conn.close()
        return res