# Reproduce

Needs: git, Lean via elan (toolchain is picked from `lean-toolchain`), Python 3 with numpy, scipy, pytest, a C++17 compiler (g++ or clang++), 8+ GB RAM for Mathlib.

## Lean (swap-distance-lean @ abe7b821a357610726b212776375c6b5789172f6, tag v1.0-gated-split)

    git clone https://github.com/HeywoodGeblomi/swap-distance-lean.git
    cd swap-distance-lean
    git checkout abe7b821a357610726b212776375c6b5789172f6    # = tag v1.0-gated-split
    cat lean-toolchain                                        # leanprover/lean4:v4.35.0
    lake exe cache get                                        # optional: prebuilt Mathlib oleans
    lake build                                                # expect: Build completed successfully (1009 jobs)
    grep -rnwE "sorry|admit|native_decide" SwapDistance SwapDistance.lean   # expect: no output, exit 1
    # axioms: AxiomCheck.lean lives in this bundle (release/lean/AxiomCheck.lean)
    lake env lean /path/to/fbs-gyro-pipeline/release/lean/AxiomCheck.lean > axioms_all.txt
    diff axioms_all.txt /path/to/fbs-gyro-pipeline/release/lean/axioms_all.txt && echo IDENTICAL

`AxiomCheck.lean` is `import SwapDistance`, `open SwapDistance`, then one `#print axioms <name>` per theorem or lemma in `SwapDistance/Gated.lean` and `SwapDistance/Pareto.lean`. Every headline theorem should report `[propext, Classical.choice, Quot.sound]`.

## fbs-gyro-pipeline (code @ 2b181816f0090b6e5648c4909d14ad8ca5d733ad; tag v1.0-locktax = merge commit that adds release/)

    git clone https://github.com/HeywoodGeblomi/fbs-gyro-pipeline.git
    cd fbs-gyro-pipeline
    git checkout v1.0-locktax            # code identical to 2b18181; differs only by license docs, release/ and the release-tag workflow (see MANIFEST.md)
    python3 -m pip install numpy scipy pytest
    make                                  # builds fbs_gyro/_lib/*.so; use `make CXX=clang++` if g++ is absent
    python3 -m pytest -q tests            # expect: 171 passed
    python3 scripts/check_policy_freeze.py    # expect: PASS
    python3 docs/analysis/locktax/lock_tax.py > /tmp/lock_tax.md
    diff /tmp/lock_tax.md docs/analysis/locktax/lock_tax_out.md    # only a trailing blank line differs
    python3 docs/analysis/locktax/bench_end_to_end.py --dims 2,3,4,5 --sizes 10000,100000,1000000 --reps 3 > /tmp/bench.md

Timings depend on the machine and on its load. Check `cat /proc/loadavg` first; the committed numbers were taken at a 1-minute load of 14.4 falling to 5.8 on 8 CPUs. Layer counts and the `ok` check column should match exactly; seconds will not.

## Verify the bundle

    cd release && sha256sum -c SHA256SUMS
    (cd .. && sha256sum -c release/fbs/sha256_key_files.txt)   # source files at the pinned commit
