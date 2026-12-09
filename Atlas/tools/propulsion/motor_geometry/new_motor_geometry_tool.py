import re
import math
from pathlib import Path

# Imposta a True se vuoi che lo script aggiorni automaticamente motor.csv
UPDATE_MOTOR_CSV = False

# 1. Trova automaticamente la root "Atlas" partendo dalla posizione dello script
ATLAS_DIR = next(p for p in Path(__file__).resolve().parents if p.name == "Atlas")

# 2. Cerca il file dei parametri dentro tools/propulsion/thrust_curve/ATLAS_1500
PROPULSION_DIR = ATLAS_DIR / "tools" / "propulsion"
SEARCH_DIR = PROPULSION_DIR / "thrust_curve" / "ATLAS_1500"
matches = list(SEARCH_DIR.rglob("ATLAS_PARAMETERS*.txt")) if SEARCH_DIR.exists() else []
if not matches:
    matches = list(PROPULSION_DIR.rglob("ATLAS_PARAMETERS*.txt"))
if not matches:
    raise FileNotFoundError(
        f"File 'ATLAS_PARAMETERS*.txt' non trovato in '{SEARCH_DIR}'."
    )
PARAMS_FILE = matches[0]

# 3. Percorso del file motor.csv di destinazione
MOTOR_CSV = ATLAS_DIR / "simulation_inputs" / "propulsion_data" / "SRAD" / "v1.3_1500" / "motor.csv"

# 4. Legge tutti i parametri dal file .txt
text = PARAMS_FILE.read_text(encoding="utf-8")
p = {k: float(v) for k, v in re.findall(r'"([^"]+)"\s*=\s*([0-9.]+)', text)}
mm = lambda key: p[key] / 1000.0

# 5. Lunghezze e diametri in metri
L_nozzle = mm("L_total")
nozzle_in_tp = mm("nozzle_inside_tp")
L_ring = mm("L_nozzle_ring")
L_tp = mm("length_tp")
L_spacer = mm("L_tot_spacer")
L_cc = mm("L_cc")
L_bulkhead = mm("L_bulkhead")
nozzle_protrusion = 0.020  # 2 cm da commento in motor.csv

# 6. Separazione stimata di M_casing tra tubo cilindrico (Al 6061) e bulkhead
rho_al = 2700.0  # kg/m^3
r_cc_int = mm("D_cc") / 2.0
r_cc_ext = mm("D_cc_outer") / 2.0
V_tube = math.pi * (r_cc_ext**2 - r_cc_int**2) * L_cc
m_tube = min(rho_al * V_tube, p["M_casing"])
m_bulkhead = p["M_casing"] - m_tube

# 7. Posizioni assiali z_cm (dal piano di uscita ugello z = 0 verso il bulkhead)
z_nozzle = L_nozzle / 2.0
z_ring = L_nozzle - nozzle_in_tp - (L_ring / 2.0)
z_tp_start = L_nozzle - nozzle_in_tp
z_tp = z_tp_start + (L_tp / 2.0)
z_spacer = z_tp_start + L_tp + (L_spacer / 2.0)
z_tube = nozzle_protrusion + (L_cc / 2.0)
z_bulkhead = nozzle_protrusion + L_cc - (L_bulkhead / 2.0)

# 8. Componenti a secco (cilindri cavi coassiali)
componenti = [
    {"nome": "Tubo Casing", "m": m_tube, "r_int": r_cc_int, "r_ext": r_cc_ext, "L": L_cc, "z_cm": z_tube},
    {"nome": "Bulkhead", "m": m_bulkhead, "r_int": 0.0, "r_ext": r_cc_int, "L": L_bulkhead, "z_cm": z_bulkhead},
    {"nome": "TP", "m": p["M_tp"], "r_int": (mm("D_tp") - 2 * mm("tp_thickness")) / 2.0, "r_ext": mm("D_tp") / 2.0, "L": L_tp, "z_cm": z_tp},
    {"nome": "Spacer", "m": p["M_spacer"], "r_int": mm("D_internal_spacer") / 2.0, "r_ext": mm("D_spacer") / 2.0, "L": L_spacer, "z_cm": z_spacer},
    {"nome": "Nozzle Ring", "m": p["M_nozzle_ring"], "r_int": mm("D_nozzle_ring_int") / 2.0, "r_ext": mm("D_nozzle_ring_ext") / 2.0, "L": L_ring, "z_cm": z_ring},
    {"nome": "Ugello", "m": p["M_nozzle"], "r_int": mm("D_throat") / 2.0, "r_ext": mm("D_conv") / 2.0, "L": L_nozzle, "z_cm": z_nozzle},
]

# 9. Calcolo massa totale, baricentro e inerzie al baricentro (Huygens-Steiner)
m_dry = sum(c["m"] for c in componenti)
z_dry = sum(c["m"] * c["z_cm"] for c in componenti) / m_dry

I33 = 0.0
I11 = 0.0
for c in componenti:
    m, ri, re, L, z = c["m"], c["r_int"], c["r_ext"], c["L"], c["z_cm"]
    I33 += 0.5 * m * (re**2 + ri**2)
    I11_loc = (1.0 / 12.0) * m * (3.0 * (re**2 + ri**2) + L**2)
    I11 += I11_loc + m * (z - z_dry)**2

nuovi_valori = {
    "motor_dry_mass_position": f"{z_dry:.4f}",
    "motor_inertia_11": f"{I11:.4f}",
    "motor_inertia_33": f"{I33:.4f}",
}

print(f"Letto da:  {PARAMS_FILE}")
print(f"Target:    {MOTOR_CSV}\n")
print("=== VALORI CALCOLATI ===")
print(f"motor_dry_mass          = {m_dry:.4f} kg")
for k, v in nuovi_valori.items():
    print(f"{k:<23} = {v}")

# 10. Aggiornamento opzionale delle ultime 3 righe in motor.csv
if UPDATE_MOTOR_CSV:
    lines = MOTOR_CSV.read_text(encoding="utf-8").splitlines()
    updated_lines = []
    for line in lines:
        if not line.startswith("#") and "," in line:
            parts = line.split(",")
            if parts[0] in nuovi_valori:
                parts[1] = nuovi_valori[parts[0]]
                line = ",".join(parts)
        updated_lines.append(line)
    MOTOR_CSV.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")
    print(f"\nFile aggiornato con successo: {MOTOR_CSV}")