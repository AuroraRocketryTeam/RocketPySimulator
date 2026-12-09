from pathlib import Path
import pandas as pd
import numpy as np

# 1. Trova automaticamente la cartella dello script e la root "Atlas"
SCRIPT_DIR = Path(__file__).resolve().parent
ATLAS_DIR = next(p for p in Path(__file__).resolve().parents if p.name == "Atlas")

# 2. Cerca thrust_curve.txt nella cartella ATLAS_1500 (o nelle sue sottocartelle)
DATA_DIR = SCRIPT_DIR / "ATLAS_1500"
matches = list(DATA_DIR.rglob("thrust_curve_ATLAS.txt")) if DATA_DIR.exists() else []
if not matches:
    raise FileNotFoundError(
        f"File 'thrust_curve_ATLAS.txt' non trovato in '{DATA_DIR}'. "
        "Verifica di aver copiato la cartella ATLAS_1500 accanto allo script."
    )
INPUT_TXT = matches[0]

# 3. Percorso di destinazione del nuovo CSV (modifica)
OUTPUT_DIR = ATLAS_DIR / "simulation_inputs" / "propulsion_data" / "SRAD" / "v1.3_1500"
OUTPUT_CSV = OUTPUT_DIR / "thrust_curve.csv"

# Controllo di sicurezza se "thrust_curve.csv" esiste ancora come cartella
if OUTPUT_CSV.is_dir():
    raise IsADirectoryError(
        f"'{OUTPUT_CSV}' è una cartella! Eliminala prima di rieseguire lo script."
    )

# 4. Legge il file di spinta
df = pd.read_csv(INPUT_TXT, sep="\t")

# 5. Sottocampiona a 1 ms (1 riga ogni 100) mantenendo l'ultimo punto
df_1ms = df.iloc[::100].copy()
if df_1ms.iloc[-1, 0] != df.iloc[-1, 0]:
    df_1ms = pd.concat([df_1ms, df.iloc[[-1]]], ignore_index=True)

# 6. Uniforma intestazioni e formati
df_1ms.columns = ["time [s]", "thrust [N]"]
df_1ms["time [s]"] = df_1ms["time [s]"].map(lambda x: f"{x:.3f}")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
df_1ms.to_csv(OUTPUT_CSV, index=False)

# 7. Verifica impulso (compatibile con NumPy 1.x e 2.x)
t = df_1ms["time [s]"].astype(float).values
F = df_1ms["thrust [N]"].astype(float).values


print(f"Letto da:   {INPUT_TXT}")
print(f"Salvato in: {OUTPUT_CSV}")
print(f"Righe: {len(df_1ms)} | Impulso: {np.trapezoid(F, t):.2f} N*s | Burn time: {t[-1]:.3f} s")