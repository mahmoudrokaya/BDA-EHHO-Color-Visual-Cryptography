E11–E13  |  Experiment code and verification instructions
Progressive HHO-Based and Hybrid Multi-Objective Optimization for Color Visual Cryptography

E11 compares isolated proposal operators and recent scalar methods. E12 varies archive, scheduling and diversity settings. E13 measures performance and diversity across dimension and modality. The manuscript describes the design in Sections 3.3–3.4 and Appendix A. The results are in Sections 4.1, 4.2 and 4.5. The Data folder contains the numerical outputs.

Reproduction
Use a fresh directory and Python 3.12 (tested with CPython 3.12.1 on Windows). Run these commands from the directory containing this file. Keep assertions enabled. The first step installs the analysis dependencies into the active Python environment.

python -m pip install -r requirements.txt
python fetch_inputs.py
python prepare.py
python study.py native pilot run
python bench.py
python analyse.py paper bench
python recent.py
python conditional.py
python compare.py
python validate_extra.py

Inputs
The download script verifies SHA-256 digests before writing inputs. It uses HTTPS and fetches the official BSDS500 archive and repository snapshots at the commit identifiers recorded in inputs.json. For offline use, stage the listed files at their relative paths before running the same commands. The script extracts Python modules by basename within each code package. No dataset or third-party code archives are bundled. Review upstream code and license terms before use. Preparation compares repository blob hashes and verifies all 500 image digests. Only the 100 validation images are extracted for the new searches.

The data audit, validation manifest, original scalar results, code archive and E7/E8 reference results come from the Data_Audit, Manifests, Group2_100Image_Confirmation, Codes and main branches of the project repository, respectively.
https://github.com/mahmoudrokaya/BDA-EHHO-Color-Visual-Cryptography

Reproduction checks
The native and pilot checks test the accelerated objective and archive operations, a scalar replay and one full block. The full run checks decoded scalar solutions, operator counts, archive encodings, reevaluated objectives and hypervolume. Timings vary with hardware, concurrency and caching. They exclude the construction of lookup tables and cannot be compared to E6 or E7. The scalar loop evaluates its selected solution again to return its details. This last lookup has no effect on the 600-call search. E13 extends the search dimension and records final diversity. The same 30 seed labels are reused across dimensions within a problem.

Study and bench skip previously completed blocks. Use a fresh output directory for a new run after changing code. To recalculate the analyses from the archived outputs without repeating the searches, prepare the inputs, copy the contents of the Data folder into the working copy of the Code folder and run analyse.py paper bench, compare.py and validate_extra.py with Python. The raw bench and blocks directories support this path. The recent and conditional summaries use their archived run tables. Spreadsheet software may display identifiers differently. The analysis reads CSV directly.

Recent methods
recent.py contains independent Python adaptations of the following MATLAB procedures. Their trajectories were not validated for numerical equivalence to MATLAB. The methods receive 30 uniform starting positions and the same image-specific field as the hybrid. The counter records the best decoded score at 600 calls, including repeated and internal trials. RGB group counts are rounded to the nearest integer and clipped to [2,255]. Continuous positions and random number generation differ from the binary hybrid. The FTO adaptation projects orthogonal inputs and smoothed proposals into the bounds to avoid unbounded intermediate states encountered in preliminary testing. Only the bounded implementation contributes reported FTO results.

Fourier Transform Optimizer, MATLAB Central 181955, version 2.0.0
https://www.mathworks.com/matlabcentral/fileexchange/181955-fourier-transform-optimizer-fto
Octopus Optimization Algorithm, authors' MATLAB release
https://github.com/kaiguangnxu/OOA
Gray Langurs Optimizer, MATLAB Central 183736, version 1.0.3
https://www.mathworks.com/matlabcentral/fileexchange/183736-gray-langurs-optimizer-glo

The two design notes record the original E11 operator, E12 sensitivity and E13 dimension comparisons. The three recent scalar methods form a separate comparison family. The additional restoration-fraction check at a threshold of 0.90 is descriptive. It reuses the 0.30 condition and adds two fractions.
