import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import calendar
import numpy as np
from datetime import datetime
import json  # ✅ Added to write exported energy data
import os

# -----------------------------
# Policy knobs (feel free to tweak)
# -----------------------------
SOC_RESERVE_MWH = 0.2
EXPORT_SHARE_WHEN_SURPLUS = 0.2

# -----------------------------
# Load dataset
# -----------------------------
DF_PATH = "mall_pv_demand_blockchain_ready.csv"
df = pd.read_csv(DF_PATH, parse_dates=["timestamp"])
df = df.set_index("timestamp").sort_index()

# -----------------------------
# Helpers
# -----------------------------
def detect_season(month: int) -> str:
    if month in [12, 1, 2]:
        return "Summer"
    elif month in [3, 4, 5]:
        return "Autumn"
    elif month in [6, 7, 8]:
        return "Winter"
    else:
        return "Spring"

def simulate_battery(
    df_window: pd.DataFrame,
    batt_energy_mwh: float,
    batt_power_mw: float = 1.0,
    rte: float = 0.9,
    soc_reserve_mwh: float = SOC_RESERVE_MWH,
    export_share_when_surplus: float = EXPORT_SHARE_WHEN_SURPLUS,
) -> pd.DataFrame:
    soc = 0.0
    CHG_EFF = np.sqrt(rte)
    DIS_EFF = np.sqrt(rte)

    export, imp, charge, discharge, soc_series = [], [], [], [], []
    pv_vals = df_window["pv_kwh"].values
    load_vals = df_window["load_kwh"].values

    for pv, load in zip(pv_vals, load_vals):
        net = pv - load

        if net > 0:
            direct_export_kwh = net * max(0.0, min(1.0, export_share_when_surplus))
            remaining_surplus_kwh = net - direct_export_kwh

            req_mwh = min(remaining_surplus_kwh / 1000.0, batt_power_mw)
            room = max(0.0, batt_energy_mwh - soc)

            store_mwh = min(req_mwh * CHG_EFF, room)
            ac_to_batt_mwh = store_mwh / CHG_EFF if CHG_EFF > 0 else 0.0
            soc += store_mwh

            charged_kwh = ac_to_batt_mwh * 1000.0
            leftover_after_charge_kwh = max(0.0, remaining_surplus_kwh - charged_kwh)
            exported_kwh = direct_export_kwh + leftover_after_charge_kwh

            export.append(exported_kwh)
            imp.append(0.0)
            charge.append(charged_kwh)
            discharge.append(0.0)

        else:
            deficit_kwh = -net
            need_mwh = min(deficit_kwh / 1000.0, batt_power_mw)

            avail_above_reserve_mwh = max(0.0, soc - soc_reserve_mwh)
            deliverable_mwh = min(need_mwh, avail_above_reserve_mwh * DIS_EFF)

            used_soc_mwh = deliverable_mwh / DIS_EFF if DIS_EFF > 0 else 0.0
            soc -= used_soc_mwh

            discharged_kwh = deliverable_mwh * 1000.0
            remaining_deficit_kwh = max(0.0, deficit_kwh - discharged_kwh)

            discharge.append(discharged_kwh)
            export.append(0.0)
            imp.append(remaining_deficit_kwh)
            charge.append(0.0)

        soc_series.append(soc)

    out = df_window.copy()
    out["export_kwh"] = export
    out["import_kwh"] = imp
    out["batt_soc_mwh"] = soc_series
    out["batt_charge"] = charge
    out["batt_discharge"] = discharge
    return out

def month_num_from_abbr(mabbr: str) -> int:
    return list(calendar.month_abbr).index(mabbr)

def days_in_month(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]

# -----------------------------
# GUI Callbacks
# -----------------------------
def on_mode_change(event=None):
    mode = mode_var.get()
    is_custom = (mode == "Custom Window")
    for w in (start_day_combo, end_day_combo, start_hr_combo, end_hr_combo):
        w.configure(state=("readonly" if is_custom else "disabled"))

def on_month_change(event=None):
    try:
        m = month_num_from_abbr(month_var.get())
        any_year = df.index[0].year
        dim = days_in_month(any_year, m)
        days = [str(d) for d in range(1, dim+1)]
        start_day_combo["values"] = days
        end_day_combo["values"] = days
        if start_day_var.get() and int(start_day_var.get()) > dim:
            start_day_var.set("1")
        if end_day_var.get() and int(end_day_var.get()) > dim:
            end_day_var.set(str(dim))
    except Exception:
        pass

def get_filtered_window():
    mabbr = month_var.get()
    if not mabbr:
        messagebox.showerror("Input error", "Please select a month.")
        return None, None, None

    m = month_num_from_abbr(mabbr)
    season = detect_season(m)

    mode = mode_var.get()
    year = df.index[0].year
    if mode == "Whole Month":
        d0 = datetime(year, m, 1, 0)
        d1 = datetime(year, m, days_in_month(year, m), 23)
    else:
        try:
            sd = int(start_day_var.get())
            ed = int(end_day_var.get())
            sh = int(start_hr_var.get())
            eh = int(end_hr_var.get())
        except Exception:
            messagebox.showerror("Input error", "Please set valid start/end day and hour.")
            return None, None, None
        if (ed, eh) < (sd, sh):
            messagebox.showerror("Input error", "End day/hour must be after start day/hour.")
            return None, None, None
        d0 = datetime(year, m, sd, sh)
        d1 = datetime(year, m, ed, eh)

    mask = (df.index >= d0) & (df.index <= d1)
    window = df.loc[mask]
    if window.empty:
        messagebox.showwarning("No data", "Selected time range has no data.")
        return None, None, None
    return window, mabbr, season

def update_plots(event=None):
    window, mabbr, season = get_filtered_window()
    if window is None:
        return

    batt_capacity = batt_slider.get()
    sim = simulate_battery(window, batt_energy_mwh=batt_capacity)

    for widget in plot_frame.winfo_children():
        widget.destroy()
    for widget in meter_frame.winfo_children():
        widget.destroy()

    plots = [
        ("PV Generation", "pv_kwh", "kWh/h"),
        ("Load Demand", "load_kwh", "kWh/h"),
        ("Energy Exported", "export_kwh", "kWh/h"),
        ("Energy Imported", "import_kwh", "kWh/h"),
        ("Battery SOC", "batt_soc_mwh", "MWh"),
    ]
    row, col = 0, 0
    for title, col_name, ylabel in plots:
        fig, ax = plt.subplots(figsize=(10, 2.2))
        ax.plot(sim.index, sim[col_name])
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_ylabel(ylabel, fontsize=9)
        ax.tick_params(axis='x', labelsize=8)
        ax.tick_params(axis='y', labelsize=8)
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=plot_frame)
        canvas.draw()
        canvas.get_tk_widget().grid(row=row, column=col, padx=8, pady=8, sticky="nsew")

        col += 1
        if col > 1:
            col = 0
            row += 1


    total_pv = sim["pv_kwh"].sum() / 1000
    total_load = sim["load_kwh"].sum() / 1000
    total_exp = sim["export_kwh"].sum() / 1000
    total_imp = sim["import_kwh"].sum() / 1000
    total_chg = sim["batt_charge"].sum() / 1000
    total_dis = sim["batt_discharge"].sum() / 1000
    self_suff = ((total_load - total_imp) / total_load) * 100 if total_load > 0 else 0
    pv_direct_kwh = np.minimum(sim["pv_kwh"], sim["load_kwh"]).sum()
    batt_losses_kwh = max(0.0, sim["batt_charge"].sum() - sim["batt_discharge"].sum())

    # Save total exported energy to a file (in MWh)
    total_exported_energy = sim["export_kwh"].sum() / 1000
    with open("exported_energy_data.json", "w") as f:
        json.dump({"export_mwh": total_exported_energy}, f)


    summary = [
        ("Window", f"{mabbr} ({season}) — {sim.index[0]} ⟶ {sim.index[-1]}"),
        ("PV Generated", f"{total_pv:.2f} MWh"),
        ("Load Demand", f"{total_load:.2f} MWh"),
        ("Exported", f"{total_exp:.2f} MWh"),
        ("Imported", f"{total_imp:.2f} MWh"),
        ("Batt Charged", f"{total_chg:.2f} MWh"),
        ("Batt Discharged", f"{total_dis:.2f} MWh"),
        ("Self-Sufficiency", f"{self_suff:.1f} %"),
        ("PV used directly", f"{pv_direct_kwh/1000:.2f} MWh"),
        ("Battery losses", f"{batt_losses_kwh/1000:.2f} MWh"),
        ("Policy", f"Reserve={SOC_RESERVE_MWH:.1f} MWh | Export share={EXPORT_SHARE_WHEN_SURPLUS:.0%}"),
    ]

    for i, (label, val) in enumerate(summary):
        tk.Label(meter_frame, text=f"{label}:", font=("Arial", 12, "bold"), fg="black", bg="white").grid(row=i, column=0, sticky="w", padx=8, pady=3)
        tk.Label(meter_frame, text=val, font=("Arial", 12), fg="black", bg="white").grid(row=i, column=1, sticky="e", padx=8, pady=3)


# -----------------------------
# GUI Layout
# -----------------------------
root = tk.Tk()
root.title("Mall Energy Simulation – Month / Day / Time Selector")

control_frame = ttk.Frame(root)
control_frame.pack(pady=10, fill="x")

ttk.Label(control_frame, text="Mode:").grid(row=0, column=0, padx=5)
mode_var = tk.StringVar(value="Whole Month")
mode_combo = ttk.Combobox(control_frame, textvariable=mode_var, values=["Whole Month", "Custom Window"], state="readonly")
mode_combo.grid(row=0, column=1, padx=5)
mode_combo.bind("<<ComboboxSelected>>", on_mode_change)

ttk.Label(control_frame, text="Month:").grid(row=0, column=2, padx=5)
month_var = tk.StringVar(value="Jan")
month_combo = ttk.Combobox(control_frame, textvariable=month_var, values=list(calendar.month_abbr)[1:], state="readonly")
month_combo.grid(row=0, column=3, padx=5)
month_combo.bind("<<ComboboxSelected>>", on_month_change)

ttk.Label(control_frame, text="Start Day:").grid(row=0, column=4, padx=5)
start_day_var = tk.StringVar(value="1")
start_day_combo = ttk.Combobox(control_frame, textvariable=start_day_var, values=[str(i) for i in range(1,32)], state="disabled", width=4)
start_day_combo.grid(row=0, column=5, padx=2)

ttk.Label(control_frame, text="End Day:").grid(row=0, column=6, padx=5)
end_day_var = tk.StringVar(value="31")
end_day_combo = ttk.Combobox(control_frame, textvariable=end_day_var, values=[str(i) for i in range(1,32)], state="disabled", width=4)
end_day_combo.grid(row=0, column=7, padx=2)

ttk.Label(control_frame, text="Start Hr:").grid(row=0, column=8, padx=5)
start_hr_var = tk.StringVar(value="0")
start_hr_combo = ttk.Combobox(control_frame, textvariable=start_hr_var, values=[str(i) for i in range(0,24)], state="disabled", width=4)
start_hr_combo.grid(row=0, column=9, padx=2)

ttk.Label(control_frame, text="End Hr:").grid(row=0, column=10, padx=5)
end_hr_var = tk.StringVar(value="23")
end_hr_combo = ttk.Combobox(control_frame, textvariable=end_hr_var, values=[str(i) for i in range(0,24)], state="disabled", width=4)
end_hr_combo.grid(row=0, column=11, padx=2)

ttk.Label(control_frame, text="Battery (MWh):").grid(row=0, column=12, padx=8)
batt_slider = tk.Scale(control_frame, from_=0, to=5, orient="horizontal", resolution=0.5, length=160, command=update_plots)
batt_slider.set(1.0)
batt_slider.grid(row=0, column=13, padx=5)

meter_frame = tk.LabelFrame(control_frame, text="📊 System Metrics", font=("Arial", 13, "bold"),
                            bg="white", bd=3, relief="groove", padx=10, pady=5)
meter_frame.grid(row=0, column=14, padx=12, pady=5, sticky="nsew")

ttk.Button(control_frame, text="Run", command=update_plots).grid(row=0, column=15, padx=10)

plot_frame = ttk.Frame(root)
plot_frame.pack(fill="both", expand=True)

on_month_change()
on_mode_change()
update_plots()
root.mainloop()
