# Source reconciliation — Introduction to Computer Vision

Source edition: supplied 2024 IU course book. Original source files remain local. The generated prior study_pack is excluded. Corrections below distinguish a technical correction from an optional curriculum extension.

PDF locators count the cover as page 1; the supplied book’s printed page is two smaller. Supporting lectures are mapped to their relevant unit. A mapped source is accounted for, not a claim that every sentence is quoted or every illustration reproduced.

## Technical corrections

### 1.3 — Image array dimensions
A conventional grayscale image is H×W; a conventional channel-last colour image is H×W×C. A flattened vector is an alternative representation, not the definition of grayscale.

### 2.1 — Linearity and shift invariance
Linearity preserves weighted sums. Shift invariance means a spatially shifted input produces the corresponding shifted output; a constant offset is not the definition.

### 2.3 — Gaussian normalization
The continuous 1D normalization is 1/(sqrt(2π)σ); the isotropic 2D normalization is 1/(2πσ²). A finite discrete kernel needs its own normalization.

### 3.1 — Curvature and scale
Laplacian, gradient magnitude and Hessian determinant are different. A mixed derivative is not the sum of first derivatives. Normalizing each second derivative by σ² scales a 2×2 Hessian determinant by σ⁴.

### 3.1 — Difference-of-Gaussians counterexample
Different normalized Gaussian scales can still have zero difference on a constant interior image.

### 3.2 — Second-difference sign
The centred second difference at unit spacing is right - 2×centre + left. Test on a constant or ramp.

### 3.2 — Canny mechanism
Smoothing, first-derivative gradients, non-maximum suppression and hysteresis are distinct from a second-derivative zero-crossing method.

### 3.3 — FAST criterion
A variant-specific contiguous arc is required. A few selected ring samples are a rejection shortcut, not the complete corner criterion.

### 3.3 — Structure tensor versus Hessian
Harris uses first-derivative products. A Hessian contains second derivatives.

### 4.1 — Neural terminology
Weights and additive biases are learned parameters; architecture and learning rate are configuration choices. A CNN is an ANN. Dropout is not permanent deletion.

### 4.2 — Prediction unit
An image/crop class is different from a pixelwise semantic map. Nonparametric and unsupervised methods are not assumption-free.

### 4.3 — DeepLab version attribution
The encoder–decoder with atrous separable convolution is associated with DeepLabv3+, distinguished from DeepLabv3.

### 4.4 — Time-sensitive model ranking
The supplied edition’s YOLOv5 latest-version wording is historical, not a current ranking.

### 5.1–5.3 — Temporal evidence
Flow is apparent image motion; predictions during occlusion are not observations. Deep models still require specified sampling, preprocessing and evaluation.

## Primary reference checks
Checked during the 2026-09-05 rebuild. Version-specific behaviour remains tied to the named source, not a universal latest-version claim.

- OpenCV Canny tutorial: https://docs.opencv.org/4.x/da/d22/tutorial_py_canny.html
- OpenCV FAST tutorial: https://docs.opencv.org/4.x/df/d0c/tutorial_py_fast.html
- DeepLabv3 primary paper: https://arxiv.org/abs/1706.05587
- DeepLabv3+ primary paper: https://arxiv.org/abs/1802.02611
- scikit-learn leakage guidance: https://scikit-learn.org/stable/common_pitfalls.html
- NumPy array documentation: https://numpy.org/doc/stable/user/absolute_beginners.html
