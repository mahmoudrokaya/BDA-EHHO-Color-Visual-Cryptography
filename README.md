# BDA–EHHO Color Visual Cryptography

[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-blue.svg)](https://creativecommons.org/licenses/by/4.0/)
![Python](https://img.shields.io/badge/Language-Python-blue)
![Experiments](https://img.shields.io/badge/Experiments-E1%E2%80%93E13-green)
![Research](https://img.shields.io/badge/Purpose-Research%20Reproducibility-orange)

## 1. Overview

This repository accompanies a research study on progressive single-objective and multi-objective optimization frameworks for color visual cryptography (VC).

The proposed framework investigates the integration of the Binary Dragonfly Algorithm (BDA) and Enhanced Harris Hawks Optimization (EHHO) to characterize competing objectives associated with secure color image sharing, including:

- Secret-image reconstruction quality.
- Individual-share statistical concealment.
- Robustness against image perturbations.
- Representation complexity.
- Computational efficiency.
- Population diversity and search behavior.
- Pareto-set quality and objective-space coverage.

The repository supports research transparency, independent verification, computational reproducibility, and further development of optimization-based visual cryptography.

## 2. Implemented Optimization Frameworks

The research adopts a progressive experimental framework comprising five optimization variants.

| Framework | Description |
|---|---|
| HHO-VC | Harris Hawks Optimization for color visual cryptography. |
| EHHO-VC | Enhanced Harris Hawks Optimization incorporating diversity-enhancement mechanisms. |
| BEHHO-VC | Binary adaptation of Enhanced Harris Hawks Optimization. |
| BDA–EHHO-VC | Hybrid Binary Dragonfly Algorithm and Enhanced Harris Hawks Optimization. |
| MO-BDA–EHHO-VC | Multi-objective extension incorporating Pareto-based optimization and external archive management. |

The hybrid framework integrates complementary binary search mechanisms within a shared population through evaluation-budget-dependent probabilistic operator allocation.

The multi-objective extension explicitly explores competing visual cryptography objectives and generates diverse nondominated alternatives rather than relying exclusively on a predefined scalar objective.

## 3. Experimental Framework

The experimental framework comprises thirteen complementary experiments designed to investigate algorithmic performance, statistical validity, robustness, parameter sensitivity, and computational reproducibility.

| Experiment | Description |
|---|---|
| E1–E3 | Progressive scalar optimization, diversity enhancement, binary adaptation, hybridization, and statistical comparisons. |
| E4 | Multi-objective optimization and Pareto-set quality assessment. |
| E5 | Individual-share concealment, reconstruction quality, robustness, and randomness assessments. |
| E6 | Computational efficiency, convergence behavior, and runtime analysis. |
| E7 | Matched four-objective comparisons with established multi-objective optimization algorithms. |
| E8 | Normalization sensitivity, reference-set construction, and archive-cardinality analysis. |
| E9 | Independent validation using unseen image collections. |
| E10 | Complementary experimental assessments supporting the revised framework. |
| E11 | Component-level ablation and comparisons with recent scalar optimization algorithms. |
| E12 | Systematic parameter sensitivity analysis. |
| E13 | Numerical benchmark evaluation across multiple functions and problem dimensions. |

## 4. Comparative Optimization Algorithms

The experimental evaluation includes established and recent optimization algorithms.

### Multi-Objective Optimization Algorithms

- Nondominated Sorting Genetic Algorithm II (NSGA-II).
- Nondominated Sorting Genetic Algorithm III (NSGA-III).
- Multi-Objective Evolutionary Algorithm Based on Decomposition (MOEA/D).
- Reference Vector Guided Evolutionary Algorithm (RVEA).
- Adaptive Geometry Estimation-Based Multi-Objective Evolutionary Algorithm II (AGE-MOEA-II).

### Recent Scalar Optimization Algorithms

- Fourier Transform Optimizer.
- Octopus Optimization Algorithm.
- Gray Langurs Optimizer.

### Component-Level Ablation

The ablation experiments investigate the individual contributions of:

- Isolated BDA search operators.
- Isolated EHHO search operators.
- Evaluation-budget-dependent hybrid operator allocation.
- Population diversity and terminal optimization performance.

Comparisons are conducted under controlled experimental conditions and matched evaluation budgets.

## 5. Parameter Sensitivity Analysis

The parameter sensitivity experiments investigate the influence of:

- External archive capacity.
- Crowding-distance-based and random archive pruning.
- Hybrid operator probability schedules.
- Population diversity thresholds.
- Diversity restoration fractions.

These experiments examine the sensitivity of optimization performance to parameter configurations and provide empirical evidence supporting the adopted settings.

## 6. Numerical Benchmark Functions

The numerical benchmark experiments evaluate the search mechanisms independently of the visual cryptography application.

### Scalar Benchmark Functions

- Sphere.
- Sum Squares.
- Rastrigin.
- Mixed Sphere–Rastrigin.

### Multi-Objective Benchmark Functions

- DTLZ1.
- DTLZ2.
- DTLZ3.
- DTLZ4.

The benchmarks investigate three dimensional configurations:

- 5 decision variables.
- 10 decision variables.
- 20 decision variables.

The experiments examine terminal optimization performance and population diversity under controlled computational budgets.

## 7. Datasets

The experimental evaluation uses publicly available image datasets.

| Dataset | Purpose | Source |
|---|---|---|
| BSDS500 | Development, calibration, comparative evaluation, and independent testing. | [Berkeley Segmentation Dataset](https://www2.eecs.berkeley.edu/Research/Projects/CS/vision/grouping/resources.html) |
| USC-SIPI Image Database | Independent validation using additional color images. | [USC-SIPI Image Database](https://sipi.usc.edu/database/) |

The original datasets remain subject to their respective ownership, licensing, and usage conditions.

Users should obtain the original images directly from their official sources where redistribution is restricted.

## 8. Evaluation Metrics

The experimental framework employs complementary quantitative measures.

### Image Reconstruction and Statistical Concealment

- Normalized Mean Squared Error (NMSE).
- Peak Signal-to-Noise Ratio (PSNR).
- Normalized Mutual Information (NMI).
- Empirical statistical leakage measures.
- Image randomness indicators.
- Absolute post-perturbation reconstruction quality.
- Relative reconstruction degradation.

### Multi-Objective Optimization

- Hypervolume (HV).
- Inverted Generational Distance (IGD).
- Additive epsilon indicator.
- Nondominated archive cardinality.
- Objective-space coverage.

### Computational and Search Performance

- Objective-function evaluations.
- Wall-clock runtime.
- Convergence behavior.
- Population bit diversity.
- Diversity restoration frequency.
- Hybrid operator utilization.

## 9. Statistical Analysis

The experimental methodology incorporates:

- Repeated independent optimization runs.
- Matched image-level experimental comparisons.
- Controlled initialization and random seeds.
- Matched objective-function evaluation budgets.
- Friedman nonparametric omnibus tests.
- Wilcoxon signed-rank tests.
- Holm multiple-comparison correction.
- Paired performance differences.
- Win, tie, and loss analysis.
- Effect-size assessment.

Statistical significance is interpreted jointly with practical performance differences, computational requirements, and experimental limitations.

Nonsignificant differences are not interpreted as proof of statistical equivalence.

## 10. Principal Experimental Findings

The principal findings reported in the revised manuscript include:

- No statistically significant overall difference among the four original scalar optimization variants (Friedman statistic = 5.4995, p = 0.1387).
- MO-BDA–EHHO-VC achieved a median hypervolume of 0.91116, IGD of 0.00718, and additive epsilon of 0.04817 when compared with the original scalar singleton solutions.
- The multi-objective framework generated a median of 40 nondominated solutions under the corresponding evaluation protocol.
- The matched four-objective comparison yielded a median IGD of 0.00572 for MO-BDA–EHHO-VC, representing the lowest median IGD among the ten evaluated methods under that protocol.
- Reference-set construction and cardinality-matched solution selection influenced relative IGD rankings.
- Component-level ablation demonstrated an advantage over isolated BDA, while isolated EHHO achieved a small scalar fitness advantage over the hybrid.
- Octopus Optimization Algorithm and Gray Langurs Optimizer achieved marginal scalar advantages, whereas the Fourier Transform Optimizer showed no significant difference.
- Reducing archive capacity from 100 to 50 increased median IGD from 0.013551 to 0.014926.
- Numerical benchmarks demonstrated increasing optimization difficulty with dimensionality despite sustained population diversity under a fixed evaluation budget.
- Independent validation on 200 BSDS500 test images and 14 USC-SIPI color images reproduced the principal comparative findings.
- Multi-objective optimization provided greater trade-off flexibility at the expense of additional computational cost.

The principal contribution is the explicit characterization of competing color visual cryptography objectives through diverse nondominated alternatives rather than universal superiority in scalar optimization.

## 11. Software Environment

The experimental implementations are developed in Python.

The principal software dependencies include:

- NumPy.
- pandas.
- SciPy.
- Pillow.
- pymoo.
- Numba.

The experimental framework uses different documented Python environments for different experimental stages, including Python 3.10 and Python 3.12.1.

For exact dependency versions, parameter configurations, and execution settings, refer to the documentation accompanying the corresponding experimental implementation.

## 12. Reproducibility Guidelines

To reproduce the experimental findings:

1. Clone the repository:

   ```bash
   git clone https://github.com/mahmoudrokaya/BDA-EHHO-Color-Visual-Cryptography.git
   ```

2. Navigate to the repository:

   ```bash
   cd BDA-EHHO-Color-Visual-Cryptography
   ```

3. Retrieve the required datasets from their official sources.
4. Configure the Python environment according to the requirements of the selected experiment.
5. Locate the corresponding experimental scripts and configuration files.
6. Preserve the documented random seeds, initialization procedures, parameter settings, and evaluation budgets.
7. Execute the selected experimental procedures.
8. Generate the corresponding statistical summaries and performance indicators.
9. Compare the reproduced results with the reported experimental outputs.

Exact execution procedures may differ between experimental stages.

For version-specific reproducibility, users should refer to the corresponding tagged release.

## 13. Experimental Results and Releases

The repository is intended to provide access to the computational implementation and experimental materials associated with experiments E1–E13, including:

- Experimental source code.
- Run-level experimental outputs.
- Image-level aggregated results.
- Statistical comparison outputs.
- Parameter sensitivity results.
- Component-level ablation results.
- Numerical benchmark results.
- Supporting experimental documentation.

The versioned research packages are available through the repository's [Releases](https://github.com/mahmoudrokaya/BDA-EHHO-Color-Visual-Cryptography/releases) section once published.

Users are encouraged to reference the specific release version used in their research.

## 14. Scientific Scope and Limitations

The proposed framework is intended for research and experimental evaluation of optimization-based color visual cryptography.

The reported individual-share concealment, randomness, and robustness measurements constitute empirical statistical assessments and should not be interpreted as formal cryptographic security guarantees.

Similarly, nondominated approximation sets should not be interpreted as verified globally optimal Pareto fronts.

The experimental findings remain specific to the investigated visual cryptography architecture, decision-space representation, datasets, evaluation protocols, and computational configurations.

The numerical benchmark experiments characterize optimization behavior under controlled evaluation budgets and do not independently establish scalability with respect to image resolution.

## 15. Citation

Researchers using the implementation, experimental results, or methodological framework are requested to cite the associated research manuscript and the corresponding versioned repository release.

**Repository:**

BDA–EHHO Color Visual Cryptography

https://github.com/mahmoudrokaya/BDA-EHHO-Color-Visual-Cryptography

The formal bibliographic citation and publication DOI will be provided when available.

## 16. License

This work is licensed under the **Creative Commons Attribution 4.0 International License (CC BY 4.0)**.

Under this license, users are free to:

- **Share:** Copy and redistribute the licensed material in any medium or format.
- **Adapt:** Remix, transform, and build upon the licensed material for any purpose, including commercial purposes.

These permissions are subject to the following conditions:

- Appropriate credit must be provided to the original creators.
- A link to the license must be included.
- Any modifications must be indicated.
- Attribution must not imply endorsement by the original authors.
- No additional legal or technological restrictions may be imposed that prevent others from exercising the licensed rights.

The license applies to original repository materials for which the authors hold the necessary rights. Third-party datasets, software libraries, and externally sourced implementations remain subject to their respective licenses and usage conditions.

- [CC BY 4.0 License Summary](https://creativecommons.org/licenses/by/4.0/)
- [CC BY 4.0 Full Legal Code](https://creativecommons.org/licenses/by/4.0/legalcode)

## 17. Acknowledgments

The authors acknowledge the Deanship of Graduate Studies and Scientific Research at Taif University for supporting this research.

The authors also acknowledge the developers and maintainers of the publicly available datasets, optimization algorithms, and scientific software libraries used throughout the experimental framework.

## 18. Contact and Contributions

Questions, technical issues, reproducibility observations, and suggestions for further development may be submitted through the repository's [Issues](https://github.com/mahmoudrokaya/BDA-EHHO-Color-Visual-Cryptography/issues) section.

Contributions supporting research transparency, experimental reproducibility, methodological improvements, and further development of optimization-based visual cryptography are welcome.

---

**BDA–EHHO Color Visual Cryptography**

Research Implementation | Experimental Evaluation | Computational Reproducibility

Licensed under Creative Commons Attribution 4.0 International (CC BY 4.0).
