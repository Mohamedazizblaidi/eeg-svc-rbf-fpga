"""Pass 1: fast structural profile of the EEG ADHD CSV, chunked."""
import csv, hashlib, collections, os, sys, json

CSV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Dataset', 'adhdata.csv')
OUT = os.path.dirname(os.path.abspath(__file__))

with open(CSV, 'r', newline='', encoding='utf-8', errors='replace') as fh:
    reader = csv.reader(fh)
    header = next(reader)
    n_rows = 0
    classes = collections.Counter()
    ids = collections.Counter()
    id_classes = collections.defaultdict(collections.Counter)
    missing = collections.Counter()
    non_numeric = collections.Counter()
    # numeric stats via Welford-ish accumulators
    nnum = collections.Counter()
    smin = {}
    smax = {}
    ssum = collections.Counter()
    ssq = collections.Counter()
    # row hash set (full row, all 21 fields)
    row_hashes = collections.Counter()
    bad_len = 0
    sample_bad = []

    for row in reader:
        n_rows += 1
        if len(row) != len(header):
            bad_len += 1
            if len(sample_bad) < 5:
                sample_bad.append((n_rows, len(row), row[:3]))
            continue
        cls = row[-2]
        sid = row[-1]
        classes[cls] += 1
        ids[sid] += 1
        id_classes[sid][cls] += 1
        h = hashlib.blake2b(('\x1f'.join(row)).encode('utf-8'), digest_size=8).digest()
        row_hashes[h] += 1
        for i, val in enumerate(row[:-2]):
            v = val.strip()
            if v == '' or v.lower() in ('na','nan','null','none','?'):
                missing[header[i]] += 1
                continue
            try:
                f = float(v)
            except ValueError:
                non_numeric[header[i]] += 1
                if len(sample_bad) < 5:
                    sample_bad.append((n_rows, header[i], v))
                continue
            nnum[header[i]] += 1
            ssum[header[i]] += f
            ssq[header[i]] += f * f
            if header[i] not in smin or f < smin[header[i]]:
                smin[header[i]] = f
            if header[i] not in smax or f > smax[header[i]]:
                smax[header[i]] = f

summary = {
    'file_bytes': os.path.getsize(CSV),
    'n_rows': n_rows,
    'n_cols': len(header),
    'header': header,
    'bad_len_rows': bad_len,
    'sample_bad': sample_bad,
    'classes': dict(classes),
    'n_unique_ids': len(ids),
    'id_counts': dict(ids),
    'n_ids_with_multiple_classes': sum(1 for s,c in id_classes.items() if len(c) > 1),
    'ids_with_multiple_classes': {s: dict(c) for s,c in id_classes.items() if len(c) > 1},
    'missing': dict(missing),
    'non_numeric': dict(non_numeric),
    'n_unique_full_rows': len(row_hashes),
    'n_duplicate_full_rows': sum(c-1 for c in row_hashes.values() if c > 1),
    'max_row_multiplicity': max(row_hashes.values()),
    'numeric_stats': {},
}
for col in header[:-2]:
    n = nnum[col]
    summary['numeric_stats'][col] = {
        'n_numeric': n,
        'min': smin.get(col),
        'max': smax.get(col),
        'mean': (ssum[col] / n) if n else None,
        'std_pop': ((ssq[col] / n) - (ssum[col]/n)**2) ** 0.5 if n else None,
    }

with open(os.path.join(OUT, 'profile_pass1.json'), 'w', encoding='utf-8') as fh:
    json.dump(summary, fh, indent=2, default=str)

print('rows:', n_rows)
print('cols:', len(header))
print('classes:', dict(classes))
print('n_unique_ids:', len(ids))
print('ids multi-class:', summary['n_ids_with_multiple_classes'])
print('bad length rows:', bad_len)
print('missing:', dict(missing))
print('non_numeric:', dict(non_numeric))
print('unique full rows:', len(row_hashes), 'duplicate rows:', summary['n_duplicate_full_rows'], 'max multiplicity:', max(row_hashes.values()))
print('sample bad:', sample_bad[:5])
