# Phase 4 frozen verification protocol

Research flag only. Never a diagnosis, not a medical device.

1. Original files in `hw/vectors/` are not modified. New vector sets are written only to
   `tb_extra/vectors/`.
2. Random vectors are sampled from the per-feature empirical distribution of the 102
   train+validation subjects only. Each feature is sampled independently; the loss of cross-feature
   correlation is stated as a limitation. No test subject values are used.
3. Saturation-targeted vectors are constructed by replacing selected features of a training-derived
   vector with extreme raw 24-bit values. They are not fitted or selected using test data.
4. Edge-case vectors include all-zero input, one vector per support vector transformed into raw
   fixed-point space, input equal to the exported means, extreme raw values, and long sequences.
5. For every vector the expected decision is computed independently by
   `software_outputs/golden_reference.py` and by `hw/verify/rtl_emulator.py`. Any disagreement is
   reported as a defect before any GHDL run; it is not patched quietly.
6. GHDL runs the original `hw/tb/tb_svc_rbf_infer.vhd` on each new set for Architectures A and B.
   A failed run is reported with the exact error, not skipped.
7. Saturation-event counts are computed by a counting copy of the deployed arithmetic. Stages that
   cannot be reached by the input domain are reported as unreachable, not as zero accidentally.
8. Regression list: every defect fixed in the project is recorded with symptom, root cause, fix and
   the vector set that would catch it again.
9. No Vivado tool or Vivado number is used or cited.
