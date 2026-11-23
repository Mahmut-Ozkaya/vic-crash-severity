"""Synthetic crash data with the same files, columns and value formats as the real dataset.

Used by the tests and by `crashrisk demo`, so the whole pipeline can run
without downloading anything. The numbers are invented and have a planted
pattern. Never report results from this data.

Formats copied from the real files (Nov 2026 snapshot): times like '10:35:00',
zero-padded speed zones and vehicle types ('060', '01'), plural road-user
descriptions ('Drivers'), the real age bands, a `LGA NAME ALL` column with
quoted commas, and duplicated node rows, some with conflicting DEG_URBAN_NAME.

It also includes some messy rows on purpose (a duplicate crash, a bad date,
blank, 888 and 999 speed zones, a coordinate outside Victoria) so the
cleaning SQL is tested.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

LGAS = [
    "MELBOURNE", "CASEY", "WYNDHAM", "HUME", "MONASH", "GREATER GEELONG",
    "BALLARAT", "LATROBE", "MILDURA", "EAST GIPPSLAND",
]
URBAN = ["MELB_URBAN", "MELBOURNE_CBD", "LARGE_PROVINCIAL_CITIES", "SMALL_CITIES"]
RURAL = ["RURAL_VICTORIA", "SMALL_TOWNS", "TOWNS"]
# Conflicting duplicate node rows seen in the real file, e.g. one row says
# MELB_URBAN and its twin says MELBOURNE_CBD.
CONFLICT = {"MELB_URBAN": "MELBOURNE_CBD", "MELBOURNE_CBD": "MELB_URBAN",
            "SMALL_TOWNS": "RURAL_VICTORIA", "RURAL_VICTORIA": "SMALL_TOWNS",
            "TOWNS": "RURAL_VICTORIA", "LARGE_PROVINCIAL_CITIES": "SMALL_CITIES",
            "SMALL_CITIES": "LARGE_PROVINCIAL_CITIES"}
ADULT_AGES = ["22-25", "26-29", "30-39", "40-49", "50-59", "60-64", "65-69", "Unknown"]
PASSENGER_AGES = ADULT_AGES + ["0-4", "5-12", "13-15", "16-17", "18-21", "70+"]
ACCIDENT_TYPE_DESC = {
    1: "Collision with vehicle", 2: "Struck Pedestrian", 4: "Collision with a fixed object",
    6: "Vehicle overturned (no collision)", 8: "No collision and no object struck",
}
ROAD_USER_DESC = {1: "Pedestrians", 2: "Drivers", 3: "Passengers", 4: "Motorcyclists"}
VEHICLE_DESC = {1: "Car", 2: "Station Wagon", 4: "Utility", 10: "Motor Cycle",
                61: "Prime Mover - Single Trailer", 72: "Heavy Vehicle (Rigid) > 4.5 Tonnes"}
RMA = ["Local Road", "Arterial Other", "Arterial Highway", "Freeway"]
DAY_DESC = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]


def make_fake_data(
    out_dir: Path, n_crashes: int = 4000, seed: int = 0, years: tuple[int, int] = (2012, 2025)
) -> Path:
    rng = np.random.default_rng(seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    n = n_crashes

    year = rng.integers(years[0], years[1] + 1, n)
    dates = pd.to_datetime(year.astype(str), format="%Y") + pd.to_timedelta(rng.integers(0, 365, n), unit="D")
    hour_p = np.array([1, 1, 1, 1, 1, 2, 4, 7, 8, 6, 5, 5, 6, 6, 6, 7, 8, 9, 7, 5, 4, 3, 2, 1], float)
    hour = rng.choice(24, n, p=hour_p / hour_p.sum())
    minute = rng.choice(np.arange(0, 60, 5), n)
    night = (hour >= 20) | (hour <= 5)
    light = np.where(night, rng.choice([3, 4, 5, 6], n, p=[0.6, 0.05, 0.3, 0.05]),
                     rng.choice([1, 2, 9], n, p=[0.9, 0.08, 0.02]))
    speed = rng.choice([30, 40, 50, 60, 70, 75, 80, 100, 110, 888, 999], n,
                       p=[0.01, 0.05, 0.24, 0.25, 0.10, 0.005, 0.12, 0.14, 0.02, 0.005, 0.06])
    geometry = rng.choice([1, 2, 3, 4, 5, 8, 9], n, p=[0.15, 0.25, 0.02, 0.03, 0.50, 0.03, 0.02])
    n_veh = rng.choice([1, 2, 3], n, p=[0.35, 0.55, 0.10])

    ped = rng.random(n) < 0.08
    moto = rng.random(n) < 0.10
    heavy = rng.random(n) < 0.06
    unrestrained = rng.random(n) < 0.05
    young = rng.random(n) < 0.15
    older = rng.random(n) < 0.08
    rural = rng.random(n) < 0.30
    wet = rng.random(n) < 0.15
    rain = wet & (rng.random(n) < 0.7)
    dark = np.isin(light, [3, 4, 5, 6])

    # Planted pattern: the model should rediscover these effects.
    sz = np.where(np.isin(speed, [888, 999]), 60, speed)
    logit = (-1.7 + 0.025 * (sz - 60) + 0.5 * dark + 1.3 * ped + 1.0 * moto + 0.6 * heavy
             + 0.8 * unrestrained + 0.4 * older + 0.2 * young + 0.4 * rural + 0.1 * wet)
    serious = rng.random(n) < 1 / (1 + np.exp(-logit))
    severity = np.where(serious, np.where(rng.random(n) < 0.08, 1, 2), 3)
    severity[rng.random(n) < 0.03] = 4  # non-injury crashes, which the pipeline must drop

    acc_type = np.where(ped, 2, np.where(n_veh > 1, 1, rng.choice([4, 6, 8], n)))
    dca = np.where(ped, rng.integers(100, 110, n),
                   np.where(n_veh > 1, rng.integers(110, 160, n), rng.integers(170, 190, n)))

    accidents, persons, vehicles, nodes, surfaces, weathers = [], [], [], [], [], []
    for i in range(n):
        acc_no = f"T{year[i]}{i:06d}"
        people = []
        for v in range(n_veh[i]):
            vid = "ABC"[v]
            if moto[i] and v == 0:
                vtype = 10
            elif heavy[i] and v == n_veh[i] - 1:
                vtype = int(rng.choice([72, 61]))
            else:
                vtype = int(rng.choice([1, 2, 4]))
            manuf = 0 if rng.random() < 0.03 else int(rng.integers(1990, year[i] + 1))
            vehicles.append({"ACCIDENT_NO": acc_no, "VEHICLE_ID": vid, "VEHICLE_YEAR_MANUF": manuf,
                             "VEHICLE_TYPE": f"{vtype:02d}", "VEHICLE_TYPE_DESC": VEHICLE_DESC[vtype],
                             "TRAFFIC_CONTROL": "00"})
            is_moto = vtype == 10
            if young[i] and v == 0:
                age = str(rng.choice(["16-17", "18-21"]))
            elif older[i] and v == 0:
                age = "70+"
            else:
                age = str(rng.choice(ADULT_AGES))
            belt = (7 if is_moto else 2) if (unrestrained[i] and v == 0) else (6 if is_moto else 1)
            if rng.random() < 0.25:
                belt = 9  # "not known" is very common in the real data
            people.append({"PERSON_ID": vid, "VEHICLE_ID": vid, "AGE_GROUP": age,
                           "HELMET_BELT_WORN": belt, "ROAD_USER_TYPE": 4 if is_moto else 2})
            for _ in range(rng.choice([0, 1, 2], p=[0.6, 0.3, 0.1])):
                people.append({"PERSON_ID": f"{len(people) + 1:02d}", "VEHICLE_ID": vid,
                               "AGE_GROUP": str(rng.choice(PASSENGER_AGES)), "HELMET_BELT_WORN": 1,
                               "ROAD_USER_TYPE": 3})
        if ped[i]:
            people.append({"PERSON_ID": f"{len(people) + 1:02d}", "VEHICLE_ID": "",
                           "AGE_GROUP": str(rng.choice(PASSENGER_AGES)), "HELMET_BELT_WORN": 8,
                           "ROAD_USER_TYPE": 1})

        # The most-hurt person gets the crash's severity; everyone else is less hurt.
        worst = len(people) - 1 if ped[i] else 0
        counts = {1: 0, 2: 0, 3: 0, 4: 0}
        for j, p in enumerate(people):
            inj = severity[i] if j == worst else int(rng.choice([3, 4], p=[0.3, 0.7]))
            inj = max(inj, severity[i])
            counts[inj] += 1
            persons.append({"ACCIDENT_NO": acc_no, **p, "ROAD_USER_TYPE_DESC": ROAD_USER_DESC[p["ROAD_USER_TYPE"]],
                            "SEX": rng.choice(["M", "F", "U"], p=[0.55, 0.43, 0.02]),
                            "INJ_LEVEL": inj, "SEATING_POSITION": "D", "LICENCE_STATE": "V",
                            "TAKEN_HOSPITAL": "Y" if inj <= 2 else "", "EJECTED_CODE": "0"})

        d = dates[i]
        accidents.append({
            "ACCIDENT_NO": acc_no,
            "ACCIDENT_DATE": d.strftime("%Y-%m-%d"),
            "ACCIDENT_TIME": f"{hour[i]:02d}:{minute[i]:02d}:00",
            "ACCIDENT_TYPE": acc_type[i],
            "ACCIDENT_TYPE_DESC": ACCIDENT_TYPE_DESC[acc_type[i]],
            "DAY_OF_WEEK": (d.day_of_week + 1) % 7 + 1,  # 1 = Sunday
            "DAY_WEEK_DESC": DAY_DESC[(d.day_of_week + 1) % 7],
            "DCA_CODE": dca[i],
            "LIGHT_CONDITION": light[i],
            "NODE_ID": i + 1,
            "NO_OF_VEHICLES": n_veh[i],
            "NO_PERSONS_KILLED": counts[1], "NO_PERSONS_INJ_2": counts[2],
            "NO_PERSONS_INJ_3": counts[3], "NO_PERSONS_NOT_INJ": counts[4],
            "NO_PERSONS": len(people),
            "POLICE_ATTEND": 1,
            "ROAD_GEOMETRY": geometry[i],
            "SEVERITY": severity[i],
            "SPEED_ZONE": f"{speed[i]:03d}",
            "RMA": rng.choice(RMA),
        })

        if i == 3:
            lat, lon = 0.0, 0.0  # outside Victoria -> NULL
        elif rural[i]:
            lat, lon = -36.5 + rng.normal(0, 0.8), 144.5 + rng.normal(0, 1.5)
        else:
            lat, lon = -37.81 + rng.normal(0, 0.12), 144.96 + rng.normal(0, 0.15)
        lga = str(rng.choice(LGAS[6:] if rural[i] else LGAS[:6]))
        urban = str(rng.choice(RURAL if rural[i] else URBAN))
        node_row = {
            "ACCIDENT_NO": acc_no, "NODE_ID": i + 1,
            "NODE_TYPE": "I" if geometry[i] in (1, 2, 3, 4) else ("O" if geometry[i] == 8 else "N"),
            "AMG_X": 0, "AMG_Y": 0, "LGA_NAME": lga, "LGA NAME ALL": f"{lga},{lga}",
            "DEG_URBAN_NAME": urban,
            "LATITUDE": round(lat, 5), "LONGITUDE": round(lon, 5), "POSTCODE_CRASH": 3000,
        }
        nodes.append(node_row)
        r = rng.random()
        if r < 0.95:
            nodes.append(dict(node_row))  # exact duplicate, as in the real file
        elif r < 0.98:
            nodes.append({**node_row, "DEG_URBAN_NAME": CONFLICT[urban]})  # conflicting twin

        surf = 9 if rng.random() < 0.05 else (2 if wet[i] else 1)
        surfaces.append({"ACCIDENT_NO": acc_no, "SURFACE_COND": surf,
                         "SURFACE_COND_DESC": {1: "Dry", 2: "Wet", 9: "Unk."}[surf], "SURFACE_COND_SEQ": 1})
        weathers.append({"ACCIDENT_NO": acc_no, "ATMOSPH_COND": 2 if rain[i] else 1,
                         "ATMOSPH_COND_SEQ": 1, "ATMOSPH_COND_DESC": "Raining" if rain[i] else "Clear"})

    acc = pd.DataFrame(accidents)
    # Deliberately messy rows, so the cleaning SQL gets exercised:
    acc.loc[0, "SPEED_ZONE"] = ""  # blank
    acc.loc[1, "ACCIDENT_DATE"] = "not a date"  # unparseable -> dropped
    acc = pd.concat([acc, acc.iloc[[2]]], ignore_index=True)  # duplicate crash

    # Note: ROAD_GEOMETRY_DESC and DCA_DESC are left out on purpose, to test the
    # lookup-table fallback for optional columns.
    acc.to_csv(out_dir / "accident.csv", index=False)
    pd.DataFrame(persons).to_csv(out_dir / "person.csv", index=False)
    pd.DataFrame(vehicles).to_csv(out_dir / "vehicle.csv", index=False)
    pd.DataFrame(nodes).to_csv(out_dir / "node.csv", index=False)
    pd.DataFrame(surfaces).to_csv(out_dir / "road_surface_cond.csv", index=False)
    pd.DataFrame(weathers).to_csv(out_dir / "atmospheric_cond.csv", index=False)
    return out_dir
