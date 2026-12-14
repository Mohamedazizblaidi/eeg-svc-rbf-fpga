"""prediction_app.py -- interactive demo of the bit-exact hardware model.

Research flag only -- never a diagnosis, not a medical device.

Run:  streamlit run hw/verify/prediction_app.py
"""
import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rtl_emulator import infer, load_mem, VEC  # noqa: E402

st.set_page_config(page_title="SVC-RBF Hardware Model", layout="wide")
st.title("SVC-RBF hardware-model prediction")
st.warning("Research flag only — never a diagnosis, not a medical device.")

mean = load_mem("mean.mem")
inv = load_mem("inv_scale.mem")
dual = load_mem("dual.mem")
lut = load_mem("exp_lut.mem")
sv = load_mem("sv.mem")

# default = first synthetic golden edge case
with open(os.path.join(VEC, "edge_cases.txt"), encoding="utf-8") as f:
    for line in f:
        if line.strip() and not line.startswith("#"):
            parts = line.split()
            defaults = [int(x) for x in parts[3:]]
            expected = (int(parts[1]), int(parts[2]))
            break

st.caption("Enter the 60 selected features as signed 24-bit fixed-point integers (Q10.14). "
           "These are the exact inputs the deployed model receives.")
values = []
cols = st.columns(6)
for i in range(60):
    with cols[i % 6]:
        values.append(st.number_input(f"F{i}", value=int(defaults[i]), key=f"f{i}"))

if st.button("Predict", type="primary"):
    q, bit = infer(values, mean, inv, sv, dual, lut)
    label = "ADHD flag (1)" if bit else "Control flag (0)"
    st.success(f"**Decision value:** {q}   **Bit:** {bit} → {label}")
    st.caption("This is the output of the bit-exact software mirror of the VHDL datapath. "
               "It is not a clinical result.")

with st.expander("Verify against the golden expectation for the default vector"):
    st.write(f"Golden: value={expected[0]}, bit={expected[1]}")
    st.caption("Only meaningful if you have not changed the inputs.")
