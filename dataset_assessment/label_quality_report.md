# Label / Target Quality Audit

## 1. Target existence and type

- Target column: `Class`
- Type: binary, nominal, string-valued (`ADHD`, `Control`)
- Availability: complete (0 missing)
- Cardinality: 2

## 2. Class counts and percentages

| Level | ADHD | Control | Imbalance |
|---|---:|---:|---|
| Rows | 1,207,069 (55.718%) | 959,314 (44.282%) | 1.26:1 |
| Subjects | 61 (50.4%) | 60 (49.6%) | 1.02:1 |

At the independent-subject level the target is essentially balanced; no balancing technique
is required. The row-level imbalance is an artifact of unequal recording lengths and should
not be "corrected" with synthetic oversampling — the correct fix is to change the unit of
analysis to the subject.

## 3. Label consistency

| Check | Result |
|---|---|
| Subjects with conflicting labels | 0 / 121 |
| Distinct (ID, Class) groups | 121 |
| Invalid label strings | 0 |
| Missing labels | 0 |

Internally the labels are perfectly consistent: every row of a given subject carries the same
class. There is no evidence of annotation conflicts, duplicate labels with contradictory
values, or corrupted target strings.

## 4. Ground-truth provenance — **Unknown**

No documentation was supplied. The following cannot be determined:

- Whether labels come from clinical diagnosis, self-report, proxy variable, or derived rule
- Diagnostic criteria (e.g., DSM version), rater count, or inter-rater agreement
- Whether medication status, comorbidity, or severity was considered
- Whether labels were assigned at subject level and then broadcast to rows (observed structure
  strongly suggests this, but provenance is unconfirmed)
- Label confidence or uncertainty

**Ground-truth quality ranking: Unknown.** Internal consistency is good; external validity is
unverifiable.

## 5. Label leakage and construction concerns

### 5.1 Subject-level label on row-level data (critical)
The label is constant within each subject. Any split that separates rows of the same subject
across train and test gives the model access to the subject's identity. This is the dominant
weakness of the target as distributed.

### 5.2 ID encodes cohort (high)
The numeric portion of `ID` is strongly associated with class:

| ID-number range | ADHD subjects | Control subjects |
|---|---:|---:|
| 1–25 | 15 | 0 |
| 26–50 | 14 | 10 |
| 51–75 | 0 | 10 |
| 101–125 | 0 | 16 |
| 126–150 | 0 | 10 |
| 176–200 | 8 | 0 |
| 201–225 | 6 | 0 |
| 226–250 | 8 | 0 |
| 251–275 | 5 | 0 |
| 301–325 | 0 | 9 |

The `p` suffix is also enriched in ADHD (29/61) versus Control (20/60), though not
deterministic. `ID` must be treated strictly as a grouping key and never as a feature.

### 5.3 No post-outcome or derived-from-feature labels observed
There is no evidence that the label was computed from the feature values themselves, and no
post-event variables are present. This concern is **low**, subject to the unknown provenance.

## 6. Label assessment verdict

| Dimension | Rating |
|---|---|
| Reliability (internal) | Good |
| Reliability (provenance) | Unknown |
| Noise level | Not measurable without documentation |
| Ambiguity | Low at subject level; high at row level (target semantics) |
| Class balance | Good (subject level) |
| Leakage potential | Critical |

**Overall label quality: Partially reliable.** Suitable for exploratory subject-level research
only after the target is re-framed to one observation per subject and documentation is obtained.
