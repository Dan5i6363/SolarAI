import pytest
from simulation.data_sources import DemoSource, ReplaySource, LiveSource

def test_demo_source():
    src = DemoSource("Normal", seed=10)
    res = src.read()
    assert "source" in res
    assert "SIMULATED" in res["source"]
    assert res["irradiance"] > 0
    assert "LIVE" not in res["source"].upper()

def test_live_source_unavailable():
    src = LiveSource(adapter=None)
    with pytest.raises(RuntimeError) as exc:
        src.read()
    assert "NOT CONFIGURED" in str(exc.value)

def test_replay_source_empty(tmp_path):
    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_text("irradiance,voltage,current,power,temperature,mppt_reference_voltage\n")
    src = ReplaySource(empty_csv)
    with pytest.raises(ValueError) as exc:
        src.read()
    assert "no usable telemetry" in str(exc.value)

def test_replay_source_progression(tmp_path):
    data_csv = tmp_path / "data.csv"
    data_csv.write_text("time,irradiance,voltage,current,power,temperature,mppt_reference_voltage\n0,1,2,3,4,5,6\n1,10,20,30,40,50,60\n")
    src = ReplaySource(data_csv)
    
    # Next sample
    r1 = src.read()
    assert r1["time"] == 0
    assert r1["irradiance"] == 1.0
    
    # Progression
    r2 = src.read()
    assert r2["time"] == 1
    
    # Loop back
    r3 = src.read()
    assert r3["time"] == 0
    
    # Reset
    src.reset()
    r4 = src.read()
    assert r4["time"] == 0

def test_replay_source_reloads_changed_file(tmp_path):
    data_csv = tmp_path / "changing.csv"
    data_csv.write_text("time,irradiance,voltage,current,power,temperature,mppt_reference_voltage\n0,1,2,3,4,5,6\n")
    first = ReplaySource(data_csv)
    assert first.read()["irradiance"] == 1.0

    data_csv.write_text("time,irradiance,voltage,current,power,temperature,mppt_reference_voltage\n0,10,20,30,40,50,60\n")
    updated = ReplaySource(data_csv)
    assert updated.read()["irradiance"] == 10.0

def test_replay_source_nan_handling(tmp_path):
    data_csv = tmp_path / "nan.csv"
    data_csv.write_text("time,irradiance,voltage,current,power,temperature,mppt_reference_voltage\n0,,2,3,4,5,6\n")
    src = ReplaySource(data_csv)
    r = src.read()
    import math
    assert math.isnan(r["irradiance"])

def test_replay_source_duplicate_irregular_timestamps(tmp_path):
    data_csv = tmp_path / "irreg.csv"
    data_csv.write_text("time,irradiance,voltage,current,power,temperature,mppt_reference_voltage\n0,1,2,3,4,5,6\n0,1,2,3,4,5,6\n10,1,2,3,4,5,6\n")
    src = ReplaySource(data_csv)
    r1 = src.read()
    r2 = src.read()
    r3 = src.read()
    assert r1["time"] == 0
    assert r2["time"] == 0
    assert r3["time"] == 10

def test_malformed_csv(tmp_path):
    data_csv = tmp_path / "malformed.csv"
    data_csv.write_text("time,irradiance\n0,1,EXTRA_COL\n")
    with pytest.raises(Exception):
        ReplaySource(data_csv)
