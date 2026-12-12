"""Desktop window. The form is generated from the field lists in ``cases.CASES``."""
import sys
import tkinter as tk
from tkinter import ttk

from .cases import CASES, calculate
from .materials import DEFAULT_MATERIAL, MATERIALS, Material
from .units import UNITS, to_base

OTHER = "Other [please specify]"


def _number(text: str, label: str) -> float:
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"{label}: enter a number") from None


class _Form(ttk.Frame):
    """Inputs for one case. Calls ``on_change`` whenever anything is edited."""

    def __init__(self, parent, case, on_change):
        super().__init__(parent)
        self.case = case
        self._on_change = on_change
        self._readers = {}
        self.columnconfigure(1, weight=1)
        row = 0
        for field in case.fields:
            ttk.Label(self, text=field.label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=3)
            if field.kind == "material":
                row = self._add_material(field, row)
            else:
                self._add_quantity(field, row)
            row += 1
            if field.hint:
                ttk.Label(self, text=field.hint, style="Hint.TLabel").grid(
                    row=row, column=1, sticky="w", pady=(0, 4))
                row += 1

    def _var(self, value):
        var = tk.StringVar(self, value=value)
        var.trace_add("write", lambda *_: self._on_change())
        return var

    def _value_with_unit(self, parent, value, kind):
        value_var, unit_var = self._var(value), self._var(next(iter(UNITS[kind])))
        entry = ttk.Entry(parent, textvariable=value_var, width=12)
        unit = ttk.Combobox(parent, textvariable=unit_var, values=list(UNITS[kind]),
                            state="readonly", width=5)
        entry.pack(side="left")
        unit.pack(side="left", padx=(4, 0))
        return value_var, unit_var, entry, unit

    def _add_quantity(self, field, row):
        box = ttk.Frame(self)
        box.grid(row=row, column=1, sticky="w", pady=3)
        value, unit, *_ = self._value_with_unit(box, f"{field.default:g}", field.kind)
        self._readers[field.key] = lambda: to_base(
            _number(value.get(), field.label), field.kind, unit.get())

    def _add_material(self, field, row):
        name = tk.StringVar(self, value=DEFAULT_MATERIAL)
        ttk.Combobox(self, textvariable=name, values=[*MATERIALS, OTHER], state="readonly",
                     width=38).grid(row=row, column=1, sticky="w", pady=(3, 1))
        box = ttk.Frame(self)
        box.grid(row=row + 1, column=1, sticky="w", pady=(0, 5))
        ttk.Label(box, text="E").pack(side="left", padx=(0, 4))
        modulus, unit, modulus_entry, unit_box = self._value_with_unit(box, "", "modulus")
        ttk.Label(box, text="ν").pack(side="left", padx=(12, 4))
        poisson = self._var("")
        poisson_entry = ttk.Entry(box, textvariable=poisson, width=7)
        poisson_entry.pack(side="left")

        def selected(*_):
            known = MATERIALS.get(name.get())
            if known:
                unit.set("GPa")
                modulus.set(f"{known.youngs_gpa:g}")
                poisson.set(f"{known.poisson:g}")
            state = "disabled" if known else "normal"
            modulus_entry.configure(state=state)
            poisson_entry.configure(state=state)
            unit_box.configure(state="disabled" if known else "readonly")
            self._on_change()

        def read():
            if name.get() in MATERIALS:
                return MATERIALS[name.get()]
            return Material(
                field.label,
                to_base(_number(modulus.get(), f"{field.label}, Young's modulus"),
                        "modulus", unit.get()),
                _number(poisson.get(), f"{field.label}, Poisson's ratio"),
            )

        self._readers[field.key] = read
        name.trace_add("write", selected)
        selected()
        return row + 1

    def inputs(self) -> dict:
        return {key: read() for key, read in self._readers.items()}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Elastic Compression Calculator")
        scale = self.winfo_fpixels("1i") / 96
        self.geometry(f"{int(1290 * scale)}x{int(730 * scale)}")
        style = ttk.Style(self)
        style.configure("Hint.TLabel", foreground="#666666")
        style.configure("Title.TLabel", font=("Segoe UI", 13, "bold"))
        style.configure("Result.TLabel", font=("Segoe UI", 20, "bold"))
        style.configure("Warn.TLabel", foreground="#a33c00")

        self._forms = {}
        self._form = None
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._tree = ttk.Treeview(self, show="tree", selectmode="browse")
        self._tree.column("#0", width=int(420 * scale))
        self._tree.grid(row=0, column=0, sticky="nsew")
        groups = {}
        for case in CASES.values():
            if case.group not in groups:
                groups[case.group] = self._tree.insert("", "end", text=case.group, open=True)
            self._tree.insert(groups[case.group], "end", iid=str(case.number),
                              text=f"{case.number}. {case.title}")
        self._tree.bind("<<TreeviewSelect>>", self._case_selected)

        self._main = ttk.Frame(self, padding=16)
        self._main.grid(row=0, column=1, sticky="nsew")
        self._main.columnconfigure(0, weight=1)
        self._title = ttk.Label(self._main, style="Title.TLabel")
        self._title.grid(row=0, column=0, sticky="w", pady=(0, 8))
        self._build_results().grid(row=2, column=0, sticky="ew", pady=(12, 0))

        self._tree.selection_set("1")

    def _build_results(self):
        box = ttk.LabelFrame(self._main, text="Elastic compression", padding=12)
        box.columnconfigure(0, weight=1)
        self._value = ttk.Label(box, style="Result.TLabel")
        self._value.grid(row=0, column=0, sticky="w")
        self._copy = ttk.Button(box, text="Copy", command=self._copy_result)
        self._copy.grid(row=0, column=1, sticky="ne")
        self._other_units = ttk.Label(box)
        self._other_units.grid(row=1, column=0, columnspan=2, sticky="w")

        columns = {
            "load": "Normal force [N]", "alpha": "Compression [µm]",
            "size": "Contact half-size [µm]", "pressure": "Max pressure [MPa]",
        }
        self._table = ttk.Treeview(box, columns=list(columns), height=2, selectmode="none")
        self._table.heading("#0", text="Contact", anchor="w")
        self._table.column("#0", width=130)
        for key, text in columns.items():
            self._table.heading(key, text=text, anchor="e")
            self._table.column(key, width=170, anchor="e")
        self._table.grid(row=2, column=0, columnspan=2, sticky="ew", pady=8)

        self._message = ttk.Label(box, style="Warn.TLabel", wraplength=760, justify="left")
        self._message.grid(row=3, column=0, columnspan=2, sticky="w")
        self._formula = ttk.Label(box, style="Hint.TLabel", wraplength=760, justify="left")
        self._formula.grid(row=4, column=0, columnspan=2, sticky="w", pady=(4, 0))
        ttk.Label(
            box, style="Hint.TLabel", wraplength=760, justify="left",
            text="Assumes smooth, frictionless, elastic contact. Compare the maximum pressure "
                 "with your material's limit: the result is not valid beyond it.",
        ).grid(row=5, column=0, columnspan=2, sticky="w", pady=(4, 0))
        return box

    def _case_selected(self, _event=None):
        selection = self._tree.selection()
        if not selection or not selection[0].isdigit():
            return
        number = int(selection[0])
        if self._form:
            self._form.grid_remove()
            self._form = None  # no recalculation while the next form is being built
        if number not in self._forms:
            self._forms[number] = _Form(self._main, CASES[number], self._recalculate)
        self._form = self._forms[number]
        self._form.grid(row=1, column=0, sticky="ew")
        self._title.configure(text=f"Case {number}: {CASES[number].title}")
        self._formula.configure(text=CASES[number].formula)
        self._recalculate()

    def _recalculate(self):
        if not self._form:
            return
        self._table.delete(*self._table.get_children())
        try:
            result = calculate(self._form.case.number, **self._form.inputs())
        except (ValueError, OverflowError, ZeroDivisionError) as error:
            self.result = None
            self._value.configure(text="–")
            self._other_units.configure(text="")
            self._message.configure(text=str(error))
            self._copy.state(["disabled"])
            return
        self.result = result
        self._value.configure(text=f"{result.micrometres:.3f} µm")
        self._other_units.configure(
            text=f"{result.nanometres:.0f} nm    {result.microinches:.2f} µin")
        self._message.configure(text="\n".join(result.warnings))
        self._copy.state(["!disabled"])
        for c in result.contacts:
            self._table.insert("", "end", text=c.name, values=(
                f"{c.load:.4g}", f"{c.compression * 1e3:.3f}",
                f"{c.semi_major * 1e3:.4g} × {c.semi_minor * 1e3:.4g}",
                f"{c.max_pressure:.4g}"))

    def _copy_result(self):
        self.clipboard_clear()
        self.clipboard_append(
            f"{self._title.cget('text')}\t{self.result.micrometres:.3f} µm")


def main():
    if sys.platform == "win32":
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # sharp text on scaled displays
        except (AttributeError, OSError):
            pass
    App().mainloop()
