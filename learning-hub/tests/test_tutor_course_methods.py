"""Verify course-scoped method selection and high-risk Statistics cues."""
import pytest

from backend.tutor_course_methods import method_reference


@pytest.mark.parametrize(("section_id", "title"), (
    ("s-1-1", "Events and complements."),
    ("s-1-2", "Counting."),
    ("s-1-3", "Conditional probability."),
    ("s-1-4", "Bayes' rule."),
    ("s-2-1", "PMF, PDF and CDF."),
    ("s-2-2", "Range and preimage."),
    ("s-2-3", "Binomial."),
    ("s-2-4", "Poisson and exponential."),
    ("s-2-5", "Normal distribution."),
    ("s-2-6", "Negative binomial."),
    ("s-2-7", "Multinomial."),
    ("s-2-8", "Erlang and gamma."),
    ("s-3-1", "Joint, marginal and conditional quantities."),
    ("s-3-2", "Hypergeometric."),
    ("s-3-3", "Joint normal."),
    ("s-3-4", "Random-variable independence."),
    ("s-3-5", "Events and independence."),
    ("s-4-1", "Expectation."),
    ("s-4-2", "Variance, covariance and MGFs."),
    ("s-4-3", "Skewness and kurtosis."),
    ("s-5-1", "Tail bounds."),
    ("s-5-2", "Law of large numbers."),
    ("s-5-3", "Cauchy–Schwarz and Jensen."),
    ("s-5-4", "Central limit theorem."),
))
def test_official_statistics_sections_have_method_coverage(section_id, title):
    guidance = method_reference("statistics", "What do I do next?", section_id)
    assert guidance.startswith(title)
    assert "\n" not in guidance


def test_named_topic_can_override_an_unrelated_guide_location():
    guidance = method_reference("statistics", "Compare a negative-binomial distribution with Poisson.", "s-2-3")
    assert [part.partition(".")[0] for part in guidance.splitlines()] == [
        "Negative binomial", "Poisson and exponential",
    ]


def test_statistics_section_fallback_requires_a_method_or_contextual_request():
    for question in ("What is 4 minus 2? Only the number, please.", "What does 4 minus 2 equal here?"):
        assert method_reference("statistics", question, "s-5-2") == ""
    for question in ("Make a short reference of the formulas and when to use them.",
                     "Give me a method map for this section with one example."):
        assert method_reference("statistics", question, "s-5-2").startswith("Law of large numbers.")


@pytest.mark.parametrize(("section_id", "title"), (
    ("S0.1", "Observations and averages."),
    ("S0.2", "Events and complements."),
    ("S0.3", "Counting."),
    ("S0.4", "Average, spread and standard scores."),
    ("S0.5", "PMF, PDF and CDF."),
    ("S0.6", "Conditional probability."),
))
def test_published_statistics_foundations_have_relevant_method_notes(section_id, title):
    guidance = method_reference("statistics", "Make a method map here.", section_id)
    assert guidance.startswith(title)


def test_conditional_event_notation_can_select_the_method_without_an_anchor():
    guidance = method_reference("statistics", "Is P(A|B) defined when B is impossible?")
    assert guidance.startswith("Conditional probability.") and "positive" in guidance


def test_specific_name_and_separate_broader_name_are_distinguished():
    guidance = method_reference("statistics", "How is a multivariate normal distribution different?")
    assert guidance.startswith("Joint normal.")
    assert "\n" not in guidance

    guidance = method_reference("statistics", "Compare the negative binomial and binomial distributions.")
    assert [part.partition(".")[0] for part in guidance.splitlines()] == [
        "Negative binomial", "Binomial",
    ]


@pytest.mark.parametrize(("question", "section_id", "required"), (
    ("Which distribution fits this setup?", "", ("what X records", "what stops", "reciprocal")),
    ("P(A|B) when B is impossible?", "s-1-3", ("positive",)),
    ("What if there were zero defects for the posterior conditional?", "", ("undefined",)),
    ("Derive the missing mass and get the CDF.", "", ("can exceed 1", "F(a−)", "F(x)≥q")),
    ("Given mean and binomial n, find p.", "", ("mean divided by known n", "product np")),
    ("Find binomial n from the mean and known p.", "", ("With p>0", "a zero mean leaves n unknown")),
    ("Now keep μ = 12 and replace v with 12.", "s-2-3",
     ("0≤v<μ", "At v=μ>0", "without rounding", "p=1 and n=μ", "n is unidentifiable",
      "write P(X=n)=1 using the actual value of n", "write P(X=0)=1")),
    ("Can I divide variance by n if each draw is identical?", "", ("original variance",)),
    ("How much does correlation change?", "s-4-2", ("[−1,1]", "positive", "uncorrelated")),
    ("What if my tail bound is at least 1?", "", ("capped at 1",)),
))
def test_statistics_reference_has_selection_and_boundary_details(question, section_id, required):
    guidance = method_reference("statistics", question, section_id)
    assert all(text in guidance for text in required)


def test_references_are_course_specific_and_do_not_echo_the_message():
    question = "With a shallow copy, does the inner list alias? KEEP THIS LEARNER TEXT."
    assert "new outer list" in method_reference("python", question)
    assert "KEEP THIS LEARNER TEXT" not in method_reference("python", question)
    assert method_reference("sql-databases", question) == ""
    assert method_reference("unknown", "Which distribution do I choose?", "s-2-3") == ""
    assert method_reference("statistics", "   ", "s-2-3") == ""


def test_foundation_and_catalog_section_ids_are_supported():
    assert method_reference("german", "Where does it go?", "DE0.2").startswith("German word order.")
    assert method_reference("sql-databases", "Which one fits here?", "section-3.1").startswith("Joins and existence.")
    assert method_reference("artificial-intelligence", "How do I trace A*?").startswith("Search.")


def test_reference_length_is_bounded_for_multi_topic_requests():
    guidance = method_reference(
        "statistics",
        "What distribution should I use? Compare multinomial, Poisson process, and negative binomial distribution.",
    )
    assert len(guidance.splitlines()) == 2
    assert len(guidance) < 1_800


def test_research_methods_has_method_and_artifact_parity():
    from backend import tutor_modes
    rq = method_reference("research-methods", "How do I operationalize a research question and control confounders?")
    assert "Research questions and operationalization." in rq
    assert "Study design and causal validity." in rq
    assert tutor_modes.match_artifact_binding("research-methods", "Explain confounding and internal validity.") == "lh-sim:argument-evidence-mapper"
    assert tutor_modes.match_artifact_binding("research-methods", "Explain p-value and confidence interval.") == "lh-sim:distribution-ci-explorer"


def test_sequence_formula_guidance_includes_sums_when_requested():
    from backend import tutor_modes
    frame = tutor_modes.coaching_frame(
        "default",
        "auto",
        course_id="math-analysis",
        user_message="Explain arithmetic and geometric sequences: all formulas including sums and conditions.",
        intent="teaching",
    )
    assert "S_n = (n/2)(a_1 + a_n)" in frame
    assert "S_∞ = a_1/(1 - q) strictly when |q| < 1" in frame


def test_mathml_renders_aligned_star_gathered_star_and_equation_environments():
    from backend import render_bridge
    for env in ("aligned*", "gathered*", "equation", "equation*"):
        sample = f"\\[\n\\begin{{{env}}}\na_1 = 2\n\\end{{{env}}}\n\\]"
        rendered = render_bridge.render_text(sample, kind="markdown")
        assert rendered["engine"] == "markdown"
        assert "<math" in rendered["html"]
        assert "md-math-error" not in rendered["html"], f"Failed env {env}: {rendered['html']}"


def test_expanded_ai_and_cv_methods_match_cleanly():
    mdp = method_reference("artificial-intelligence", "How does Bellman optimality work in an MDP with gamma?")
    assert "MDPs and Bellman updates." in mdp
    homog = method_reference("computer-vision", "How many point pairs are needed for a homography with RANSAC?")
    assert "Filtering, edges, and geometry." in homog
