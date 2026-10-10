# Python Foundations to Machine Learning and AI - Authoritative Research Base

## Source policy

- Official Python documentation controls language semantics; tool and library projects control their APIs and recommended workflows.
- The curriculum sequence, hours, projects, and internal gates are Learning Protocol design decisions.
- AI may propose code, but the learner owns the specification, expected behavior, test oracle, dependency decision, security decision, and final merge.
- The final test set, production permissions, and security approval are not delegated to an AI assistant.

## Authoritative sources

### PY-TUTORIAL - The Python Tutorial

- Owner: Python Software Foundation
- Authority: official-documentation
- URL: https://docs.python.org/3/tutorial/index.html
- Curriculum use: Primary structural reference for Python syntax, data structures, control flow, functions, modules, errors, classes, and environments.

### PY-DATAMODEL - Python Data Model

- Owner: Python Software Foundation
- Authority: official-documentation
- URL: https://docs.python.org/3/reference/datamodel.html
- Curriculum use: Defines objects, identity, mutability, attributes, classes, iteration, and special methods.

### PY-PEP8 - PEP 8

- Owner: Python Software Foundation
- Authority: standard
- URL: https://peps.python.org/pep-0008/
- Curriculum use: Defines the standard Python style guidance while emphasizing project consistency and justified exceptions.

### PY-TYPING - Python typing specification

- Owner: Python typing community
- Authority: standard
- URL: https://typing.python.org/en/latest/spec/
- Curriculum use: Defines Python's static typing model and clarifies that annotations are not runtime validation.

### PY-PACKAGING - Python Packaging User Guide

- Owner: Python Packaging Authority
- Authority: official-documentation
- URL: https://packaging.python.org/en/latest/
- Curriculum use: Defines modern environment, dependency, pyproject, build, wheel, source-distribution, and installation workflows.

### PY-PYTEST - pytest documentation

- Owner: pytest project
- Authority: official-documentation
- URL: https://docs.pytest.org/en/stable/
- Curriculum use: Defines behavior-focused assertions, fixtures, parametrization, test isolation, and packaging test practices.

### PY-GIT - Git documentation

- Owner: Git project
- Authority: official-documentation
- URL: https://git-scm.com/docs/gittutorial
- Curriculum use: Defines working tree, index, commits, branches, diffs, merges, and recovery fundamentals.

### PY-JUPYTER - Project Jupyter documentation

- Owner: Project Jupyter
- Authority: official-documentation
- URL: https://docs.jupyter.org/en/latest/
- Curriculum use: Defines notebooks as interactive documents combining code, prose, data, and visualization; reproducibility still requires restart-and-run-all.

### PY-NUMPY - NumPy user guide

- Owner: NumPy project
- Authority: official-documentation
- URL: https://numpy.org/doc/stable/user/index.html
- Curriculum use: Defines arrays, shapes, dtypes, indexing, broadcasting, copies/views, vectorization, random generation, and numerical workflows.

### PY-PANDAS - pandas user guide

- Owner: pandas project
- Authority: official-documentation
- URL: https://pandas.pydata.org/docs/user_guide/index.html
- Curriculum use: Defines Series/DataFrame operations, dtypes, missing data, grouping, joins, reshaping, time data, and input/output.

### PY-MATPLOTLIB - Matplotlib quick start

- Owner: Matplotlib project
- Authority: official-documentation
- URL: https://matplotlib.org/stable/users/explain/quick_start.html
- Curriculum use: Defines the Figure/Axes object model and fundamental plotting workflow.

### PY-SCIPY - SciPy user guide

- Owner: SciPy project
- Authority: official-documentation
- URL: https://docs.scipy.org/doc/scipy/tutorial/index.html
- Curriculum use: Defines scientific algorithms built on NumPy, including statistics, optimization, and sparse computation.

### PY-SQLITE - Python sqlite3 documentation

- Owner: Python Software Foundation
- Authority: official-documentation
- URL: https://docs.python.org/3/library/sqlite3.html
- Curriculum use: Defines local relational persistence, transactions, cursors, and parameterized queries.

### PY-SKLEARN - scikit-learn user guide

- Owner: scikit-learn project
- Authority: official-documentation
- URL: https://scikit-learn.org/stable/user_guide.html
- Curriculum use: Defines estimators, transformers, pipelines, model selection, metrics, calibration, inspection, and persistence.

### PY-SKLEARN-PITFALLS - scikit-learn common pitfalls

- Owner: scikit-learn project
- Authority: official-documentation
- URL: https://scikit-learn.org/stable/common_pitfalls.html
- Curriculum use: Explains inconsistent preprocessing and data leakage and recommends split-first pipelines.

### PY-PYTORCH - PyTorch Learn the Basics

- Owner: PyTorch project
- Authority: official-documentation
- URL: https://docs.pytorch.org/tutorials/beginner/basics/intro.html
- Curriculum use: Defines tensors, datasets/loaders, modules, autograd, optimization, and model persistence in a complete workflow.

### PY-PYTORCH-REPRO - PyTorch reproducibility notes

- Owner: PyTorch project
- Authority: official-documentation
- URL: https://docs.pytorch.org/docs/stable/notes/randomness.html
- Curriculum use: Warns that exact reproducibility is not guaranteed across releases, platforms, or devices and motivates environment-scoped claims.

### PY-FASTAPI - FastAPI tutorial

- Owner: FastAPI project
- Authority: official-documentation
- URL: https://fastapi.tiangolo.com/tutorial/
- Curriculum use: Provides an optional typed API implementation for validated request/response contracts and testing.

### PY-NIST-AI - AI Risk Management Framework

- Owner: NIST
- Authority: government
- URL: https://www.nist.gov/itl/ai-risk-management-framework
- Curriculum use: Provides Govern, Map, Measure, and Manage functions for responsible AI risk work.

### PY-NIST-SSDF - Secure Software Development Framework

- Owner: NIST
- Authority: government
- URL: https://csrc.nist.gov/Projects/ssdf
- Curriculum use: Provides secure-development practices for requirements, provenance, review, testing, and vulnerability response.

### PY-OWASP - OWASP Top 10:2025

- Owner: OWASP Foundation
- Authority: standard
- URL: https://owasp.org/Top10/2025/
- Curriculum use: Provides common application-risk categories used to drive concrete tests and controls.

### PY-OPENSSF - Concise guide for evaluating open-source software

- Owner: OpenSSF
- Authority: standard
- URL: https://best.openssf.org/Concise-Guide-for-Evaluating-Open-Source-Software.html
- Curriculum use: Requires checking whether a dependency is necessary, authentic, maintained, secure, suitable, and current.

### PY-AI-NOVICES - How novices use LLM code generators

- Owner: arXiv preprint
- Authority: primary-research
- URL: https://arxiv.org/abs/2309.14049
- Curriculum use: Documents step-by-step, hybrid, manual, and one-shot AI coding patterns and signs of over-reliance.

### PY-AI-LEARNING - Effect of AI code generators on novice learning

- Owner: CHI 2023
- Authority: primary-research
- URL: https://terpconnect.umd.edu/~weintrop/papers/Kazemitabaar_et_al_CHI_2023.pdf
- Curriculum use: Shows potential performance and frustration benefits while motivating independent knowledge checks and cautious transfer claims.
