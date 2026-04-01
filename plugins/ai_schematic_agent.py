import wx
import wx.adv
import json
from pathlib import Path
from .grok_client import GrokClient
from .persistence import Persistence
from .generator import SchematicGenerator

class AISchematicAgent(wx.Frame):
    def __init__(self):
        super().__init__(None, title="AI Schematic Agent (Grok)", size=(900, 700))
        self.persistence = Persistence()
        self.grok = GrokClient()
        self.generator = None
        self.current_steps = []
        self.current_step_index = 0
        self.is_paused = False

        self.panel = wx.Panel(self)
        self.sizer = wx.BoxSizer(wx.VERTICAL)

        # Dashboard
        self.project_list = wx.ListBox(self.panel, choices=self.persistence.list_projects())
        self.project_list.Bind(wx.EVT_LISTBOX_DCLICK, self.on_load_project)
        self.sizer.Add(wx.StaticText(self.panel, label="Previous Projects (double-click to load)"), 0, wx.ALL, 5)
        self.sizer.Add(self.project_list, 1, wx.EXPAND | wx.ALL, 5)

        # New generation
        self.prompt_ctrl = wx.TextCtrl(self.panel, style=wx.TE_MULTILINE, size=(-1, 100))
        self.sizer.Add(wx.StaticText(self.panel, label="Describe your circuit (or paste BOM/block diagram)"), 0, wx.ALL, 5)
        self.sizer.Add(self.prompt_ctrl, 0, wx.EXPAND | wx.ALL, 5)

        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_generate = wx.Button(self.panel, label="Generate New Schematic")
        self.btn_generate.Bind(wx.EVT_BUTTON, self.on_generate)
        btn_sizer.Add(self.btn_generate, 0, wx.ALL, 5)

        self.btn_history = wx.Button(self.panel, label="View History")
        self.btn_history.Bind(wx.EVT_BUTTON, self.on_show_history)
        btn_sizer.Add(self.btn_history, 0, wx.ALL, 5)

        self.sizer.Add(btn_sizer, 0, wx.ALIGN_CENTER)

        self.panel.SetSizer(self.sizer)
        self.Show()

    def on_generate(self, event):
        prompt = self.prompt_ctrl.GetValue().strip()
        if not prompt:
            wx.MessageBox("Enter a prompt!", "Error")
            return

        project_name = f"project_{int(time.time())}"
        wx.MessageBox(f"Starting new project: {project_name}\n\nGrok is thinking...", "Info")

        try:
            raw, parsed = self.grok.generate_steps(prompt, project_name)
            self.persistence.save_generation(project_name, prompt, raw, parsed)
            self.generator = SchematicGenerator(str(Path.home() / "kicad_projects" / project_name))  # adjust path as needed
            self.current_steps = parsed["steps"]
            self.current_step_index = 0
            self.run_step_by_step()
        except Exception as e:
            wx.MessageBox(f"Error: {e}", "API Error")

    def run_step_by_step(self):
        # Live build dialog
        dlg = wx.Dialog(self, title="Live Schematic Build", size=(600, 400))
        vbox = wx.BoxSizer(wx.VERTICAL)
        self.status_text = wx.StaticText(dlg, label="Ready...")
        vbox.Add(self.status_text, 0, wx.ALL, 10)

        self.progress = wx.Gauge(dlg, range=len(self.current_steps), size=(550, 25))
        vbox.Add(self.progress, 0, wx.ALL, 10)

        btn_box = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_pause = wx.Button(dlg, label="Pause")
        self.btn_next = wx.Button(dlg, label="Next Step")
        self.btn_undo = wx.Button(dlg, label="Undo Last")
        btn_box.Add(self.btn_pause, 0, wx.ALL, 5)
        btn_box.Add(self.btn_next, 0, wx.ALL, 5)
        btn_box.Add(self.btn_undo, 0, wx.ALL, 5)
        vbox.Add(btn_box, 0, wx.ALIGN_CENTER)

        dlg.SetSizer(vbox)

        self.btn_pause.Bind(wx.EVT_BUTTON, lambda e: setattr(self, 'is_paused', not self.is_paused))
        self.btn_next.Bind(wx.EVT_BUTTON, lambda e: self.do_next_step(dlg))
        self.btn_undo.Bind(wx.EVT_BUTTON, lambda e: self.do_undo(dlg))

        dlg.ShowModal()

    def do_next_step(self, dlg):
        if self.current_step_index >= len(self.current_steps):
            wx.MessageBox("Schematic complete!", "Done")
            dlg.Destroy()
            return
        step = self.current_steps[self.current_step_index]
        self.status_text.SetLabel(f"Step {self.current_step_index+1}: {step['action']} {step.get('reference','')}")
        result = self.generator.execute_step(step)
        self.progress.SetValue(self.current_step_index + 1)
        self.current_step_index += 1
        wx.MessageBox(f"{result}\n\nFile saved.\n\nPlease press F5 or File → Reload in EEschema to see update.", "Step Complete", wx.OK)

    def do_undo(self, dlg):
        if self.current_step_index > 0:
            self.current_step_index -= 1
            self.status_text.SetLabel(f"Undid step {self.current_step_index+1}")
            # Re-save from scratch or keep simple for v1
            wx.MessageBox("Undo performed (full re-generate on next run for v1)", "Undo")

    def on_load_project(self, event):
        # Load saved generation and replay
        wx.MessageBox("Offline replay coming in v1.1 – for now use Generate again", "Info")

    def on_show_history(self, event):
        wx.MessageBox("History is saved in ~/.kicad/ai_schematic_agent/history\nOpen any .json file to inspect Grok responses", "History Location")

# Register as KiCad action plugin
def register():
    return AISchematicAgent