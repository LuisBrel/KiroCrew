"""Lesson references stay relevant to the mathematical decision in the current turn."""

import pytest

from backend.tutor_math_methods import method_reference


@pytest.mark.parametrize(("question", "formula", "condition"), [
    ("How do I add two fractions?", "(ad±bc)/(bd)", "b,d are nonzero"),
    ("A probe moves from −8 m to +3 m. Give its signed change and distance, then explain (−4)² and −4².",
     "final minus initial", "total distance traveled is undetermined"),
    ("Which recovery multiplier do I use after a 20% decrease?", "1+r", "r=−d"),
    ("Explain percent change and its units.", "initial≠0", "Percentage points measure absolute differences"),
    ("Which ratio shows direct proportion?", "y=kx", "fixed starting charge"),
    ("When do I use substitution versus elimination for two equations?", "aligned coefficients", "0=c"),
    ("When does the quadratic formula work?", "b²−4ac", "a≠0"),
    ("Rearrange A=(b+c)h/2 to recover c if A, b and h are known.",
     "what must be nonzero", "substituting it into the original equation"),
    ("Can I use a ratio for monotonic sequences?", "aₙ₊₁/aₙ", "every term is positive"),
    ("When does the ratio test tell me that a series converges?", "L<1", "L=1 is inconclusive"),
    ("How can I find a term of an arithmetic sequence?", "aₙ=aₘ+(n−m)d", "permitted integer result"),
    ("Can I recover a common ratio from two non-neighboring terms?", "q^(n−m)=aₙ/aₘ", "even gap may admit two real signs"),
    ("I wrote an inverse of ±√x for f(x)=x² on x≥0.", "both compositions", "branch is fixed"),
    ("Find the inverse of f(x)=x²+2x for x≥−1.", "two signs coincide", "excluded side with a strict inequality"),
    ("Which log should I use to recover x in 3^x=5?", "ln(A)/ln(b)", "A>0"),
    ("How do I find exact sine in the second quadrant?", "sin²θ+cos²θ=1", "cos θ≠0"),
    ("How do I find a tangent line from the graph?", "f′(a)(x−a)", "one-sided slopes"),
    ("Why did multiplying the two derivatives fail?", "u′v+uv′", "original domain restrictions"),
    ("How do I find the limit of (x²-4)/(x-2)?", "punctured neighborhood", "0/0"),
    ("How can I bound the error of my Taylor polynomial?", "M|x−a|^(n+1)/(n+1)!", "Taylor's theorem hypotheses"),
    ("What if the second derivative vanishes at a critical point?", "f″=0 switch to sign checks", "change in concavity"),
    ("What is ∂f/∂x here?", "∂f/∂x", "hold the other independent inputs fixed"),
    ("Should I integrate by parts or substitution?", "∫u dv=uv−∫v du", "if it simplifies the remaining integral"),
    ("What is the area between the graphs?", "F(b)−F(a)", "curves cross"),
    ("What if the integral now has upper limit x²?", "f(g(x))g′(x)", "g is differentiable"),
    ("Change only the lower limit in the definite integral. Why isn't the geometric area zero?",
     "F(g(b))−F(g(a))", "does not require g to be one-to-one"),
    ("How does the disk formula change when we revolve the graph around y=2?", "R²−r²", "|f(x)−c|"),
    ("How do I classify y'=2y+3?", "y′ + p(x)y = q(x)", "leading coefficient is nonzero"),
    ("Does dividing by y remove the zero solution in a homogeneous first-order differential equation?", "ln|y|", "y = 0 to check separately"),
    ("When does the forcing term require changing my trial solution?", "(μy)′", "overlaps the homogeneous solution"),
    ("What is the order of the heat equation?", "u_t = k u_xx", "initial or boundary data"),
])
def test_reference_pairs_a_method_with_a_condition(question, formula, condition):
    reference = method_reference("math-analysis", question)
    assert formula in reference
    assert condition in reference


def test_a_named_topic_takes_priority_over_the_current_guide_section():
    reference = method_reference(
        "math-analysis", "Which formulas work for linear systems of equations?", "s-3-3",
    )
    assert "aligned coefficients" in reference
    assert "Maclaurin" not in reference


@pytest.mark.parametrize("question", [
    "Show a decision guide for first-order separable and linear differential equations.",
    "Show how to solve the separable equation y′=xy².",
    "When can both separation of variables and an integrating factor work?",
])
def test_separation_reference_checks_equilibria_and_explains_the_linear_overlap(question):
    reference = method_reference("math-analysis", question, "s-5-3")
    assert "y′ = g(x)h(y)" in reference
    assert reference.index("h(c)=0") < reference.index("∫dy/h(y)")
    assert "(μy)′ = μq" in reference and "equilibrium y=c" in reference


@pytest.mark.parametrize("section_id", ["s-3-3", "section-3.3"])
def test_scoped_overview_resolves_published_and_catalog_ids(section_id):
    assert "Maclaurin" in method_reference(
        "math-analysis", "What formulas should I use in this section?", section_id,
    )


def test_scoped_methods_for_specific_sequences_default_to_term_rules():
    reference = method_reference("math-analysis", "What formulas do I use here?", "s-1-3")
    assert "aₙ=aₘ+(n−m)d" in reference
    assert "p-series" not in reference


@pytest.mark.parametrize(("section_id", "required"), [
    ("P0.14", ("solve f(x)=b", "input must lie in the domain")),
    ("P0.15", ("mixed prerequisite assessment", "withhold the strategy")),
    ("P0.20", ("a²−b²=(a−b)(a+b)", "original denominator")),
    ("P0.22", ("positive log argument", "identify the first and last index")),
])
def test_foundations_section_references_match_their_subject(section_id, required):
    guidance = method_reference("math-analysis", "What formulas should I use in this section?", section_id)
    assert all(text in guidance for text in required)


@pytest.mark.parametrize(("course", "message", "section"), [
    ("statistics", "What is the ratio test?", "s-1-2"),
    ("math-analysis", "", "P0.5"),
    ("math-analysis", "What about the second option?", "s-3-3"),
    ("math-analysis", "What formula do I use?", "not-a-section"),
    ("math-analysis", "Limit your response to one sentence.", ""),
])
def test_reference_requires_a_math_topic_or_a_resolved_section_request(course, message, section):
    assert not method_reference(course, message, section)
