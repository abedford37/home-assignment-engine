import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from home_engine import generate, assign_items, compare, classify_movement

def test_every_item_gets_a_home():
    d = generate(); t = assign_items(d)["table"]
    assert len(t) == len(d["items"])
    assert t["primary_home"].notna().all()

def test_dead_and_slow_go_to_storage_with_no_policy():
    t = assign_items(generate())["table"]
    tail = t[t["placement_class"].isin(["dead", "slow"])]
    assert (tail["primary_home"] == "STORAGE").all()
    assert (~tail["has_policy"]).all()

def test_new_items_go_forward_provisional_not_storage():
    t = assign_items(generate())["table"]
    new = t[t["placement_class"] == "new"]
    assert len(new) > 0
    assert new["primary_home"].str.startswith("BLD-").all()   # forward, never storage
    assert new["provisional"].all() and new["has_policy"].all()

def test_never_sold_is_new_and_dead_has_history():
    d = generate(); it = d["items"]
    # never-sold items classify as new, never as dead
    assert (it.loc[it["never_sold"], "placement_class"] == "new").all()
    # dead items all have history (were sold before, nothing lately)
    assert (~it.loc[it["placement_class"] == "dead", "never_sold"]).all()

def test_active_items_have_policy_and_forward_home():
    t = assign_items(generate())["table"]
    act = t[t["placement_class"] == "active"]
    assert act["primary_home"].str.startswith("BLD-").all()
    assert act["has_policy"].all()

def test_storage_items_do_not_consume_forward_cube():
    d = generate(); r = assign_items(d)
    fwd_used = r["loads"].loc[r["loads"].role == "forward", "cube_used"].sum()
    fwd_fp = d["items"].loc[d["items"].placement_class.isin(["active", "new"]), "footprint"].sum()
    assert abs(fwd_used - fwd_fp) < 1.0

def test_forward_capacity_respected():
    r = assign_items(generate())
    fwd = r["loads"][r["loads"].role == "forward"]
    assert (fwd["cube_used"] <= fwd["cube_capacity"] + 1e-6).all()

def test_engine_beats_baseline_and_near_floor():
    tbl, _, _ = compare(generate())
    floor, eng = tbl.loc["unconstrained floor", "total_cost"], tbl.loc["engine", "total_cost"]
    assert eng < tbl.loc["balanced baseline", "total_cost"]
    assert floor <= eng < 1.15 * floor

def test_sbc_buckets_use_demand_engine_cuts():
    import pandas as pd
    from home_engine.classify import sbc_bucket
    assert sbc_bucket(1.0, 0.2) == "smooth"
    assert sbc_bucket(1.0, 0.8) == "erratic"
    assert sbc_bucket(2.0, 0.2) == "intermittent"
    assert sbc_bucket(2.0, 0.8) == "lumpy"
    assert sbc_bucket(float("nan"), float("nan")) == "new"

def test_fallback_ranks_distinct_for_forward_items():
    t = assign_items(generate())["table"]
    fwd = t[t["placement_class"].isin(["active", "new"])]
    assert (fwd["primary_home"] != fwd["home_2"]).all()
    assert (fwd["home_2"] != fwd["home_3"]).all()
    assert (fwd["primary_home"] != fwd["home_3"]).all()
