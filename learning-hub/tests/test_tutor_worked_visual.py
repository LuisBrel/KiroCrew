import pytest

from backend.tutor_modes import coaching_frame
from backend.tutor_worked_visual import select


def test_sequence_practice_uses_exact_fractions_and_keeps_the_answer_for_the_check():
    question = ("Plot aₙ = (−1)ⁿ·2/n, n ≥ 1. Start at ε = 1/2 and let me switch between ε = 1/2 and 1/3. "
                "Show the terms for n = 1 through 9. Let me enter the least N before I press Check.")
    visual = select('math-analysis', question, 'auto', 'default')
    assert visual == {'sim_id': 'sequence-tolerance', 'params': {
        'preset': 'alternating_reciprocal', 'practice': {'scale': 2, 'count': 9, 'bands': [[1, 2], [1, 3]]},
    }}
    guidance = coaching_frame('default', 'auto', course_id='math-analysis', user_message=question, worked_visual=visual)
    assert 'Keep the cutoff, calculations that reveal it' in guidance
    assert 'Leave the plot, alternative HTML and simulator markup to the app' in guidance
    for changed in (question.replace('n ≥ 1', 'n ≥ 2'), question.replace('1/3.', '1/3 + 1/2.'),
                    question.replace('2/n', '2/n + 1')):
        assert select('math-analysis', changed, 'auto', 'default') is None


def test_requested_standalone_html_activity_keeps_the_reveal_in_the_file():
    question = ("Make an interactive candidate table and hide the answers until I click Reveal. "
                "If a live panel is unavailable, give me one self-contained HTML file or code block I can open locally.")
    guidance = coaching_frame('default', 'auto', course_id='math-analysis', user_message=question)
    assert 'write one complete `html` code block' in guidance
    assert 'keep the result hidden until the requested local action' in guidance
    for changed in ('No self-contained HTML. Use this chat.',
                    'Give me a new unaided check with no hints. A self-contained HTML file is optional.'):
        guidance = coaching_frame('default', 'auto', course_id='math-analysis', user_message=changed)
        assert 'write one complete `html` code block' not in guidance


@pytest.mark.parametrize(('question', 'sim_id', 'params'), [
    ("I don't understand how to solve |x − 1| ≤ 2. What do the bars mean? Please show me how to solve this from the beginning, with a number line and a way to check my answer.",
     'absolute-distance-line', {'center': 1, 'radius': 2, 'relation': 'le'}),
    (r"Show me how to solve \(|x+2.5|>1.25\) with a number line.",
     'absolute-distance-line', {'center': -2.5, 'radius': 1.25, 'relation': 'gt'}),
    ("When is a sequence convergent? Start with an example I can picture, then show me how I would find N for a tolerance of 0.05 for aₙ = 1/n, with strict inequality.",
     'sequence-tolerance', {'preset': 'reciprocal', 'epsilon': 0.05}),
    (r"Show me how to find N for \frac{1}{n} < 0.12 and include a tolerance chart.",
     'sequence-tolerance', {'preset': 'reciprocal', 'epsilon': 0.12}),
    ("Can I vary epsilon while looking at the terms of 1/n?",
     'sequence-tolerance', {'preset': 'reciprocal', 'epsilon': 0.10}),
    ("For a_n = 1/n I would like an epsilon slider, starting with tolerance 0.07.",
     'sequence-tolerance', {'preset': 'reciprocal', 'epsilon': 0.07}),
])
def test_selects_the_values_supplied_in_the_admitted_message(question, sim_id, params):
    visual = select('math-analysis', question, 'auto', 'default')
    assert visual == {'sim_id': sim_id, 'params': params}
    guidance = coaching_frame('default', 'auto', {'available_tools': {'simulators': [sim_id]}},
                              course_id='math-analysis', user_message=question, intent='walkthrough',
                              worked_visual=visual)
    assert 'The app supplies the interactive chart' in guidance
    assert 'use a fenced lh-sim' not in guidance and 'place a fenced lh-sim' not in guidance
    if sim_id == 'sequence-tolerance':
        assert 'Check any analogy against the first three terms' in guidance
        assert 'Present your own illustration as your own.' in guidance
        assert 'only when the supplied study excerpt contains it.' in guidance
        assert 'marked positions' not in guidance
    else:
        assert 'Check any analogy' not in guidance
    assert select('statistics', question, 'auto', 'default') is None
    assert select('math-analysis', question, 'coach', 'coach') is None
    assert select('math-analysis', question, 'auto', 'coach') is None


@pytest.mark.parametrize('question', [
    "Show me how to solve 2|x-1| <= 4 with a number line.",
    r"Show me how to solve 2\cdot |x-1| <= 4 with a number line.",
    "Show me how to solve (2)(|x-1| <= 4 with a number line.",
    "Show me how to solve 0 < |x-1| <= 4 with a number line.",
    "Show me how to solve |x-1| <= 2 and x < 0 with a number line.",
    "Show me how to solve |x-1| <= 2 + x with a number line.",
    "Show me how to solve |x-1| <= 2.8x with a number line.",
    "Show me how to solve |x-1| <= 2/3 with a number line.",
    "Show me how to solve |2x-1| <= 2 with a number line.",
    "Show me how to solve |x-1| <= 4 or |x+1| > 2 with a number line.",
    "Show me how to solve |x-1| <= 4 with a number line from an unrelated excerpt.",
    "Excerpt: |x-1| <= 4 as background. Show me how to solve the other task with a number line.",
    "Show me how to solve |x-1| <= 4, without a number line.",
    "Show me how to solve |x-1| <= 4 with a number line; just a hint.",
    "Give me a self-test. Show me how to solve |x-1| <= 4 with a number line.",
    "Solve |x-1| <= 4 on a number line while I try independently.",
    "What does |x-1| <= 4 mean on a number line?",
    "Show me how to find N for aₙ = 2/n with tolerance 0.05, strict inequality, and a chart.",
    "Show me how to find N for aₙ = 1/n + 2 with tolerance 0.05, strict inequality, and a chart.",
    "Show me how to find N for aₙ = (1/n)² with tolerance 0.05, strict inequality, and a chart.",
    "Show me how to find N for aₙ = 1/n squared with tolerance 0.05, strict inequality, and a chart.",
    "Show me how to find N for aₙ = 1/n, limit is 0.5, tolerance 0.05, strict inequality, and a chart.",
    "Show me how to find N for 1/n ≤ 0.05 with a tolerance chart.",
    "Show me how to find N for aₙ = 1/n at tolerance 0.055 with strict inequality and a chart.",
    "Show me how to find N for aₙ = 1/n at tolerance 0.05 and a chart.",
    "Show me how to find N for aₙ = 1/n at tolerance 0.05 with strict inequality.",
    "I want an adjustable tolerance for 1/n + 2.",
    "Plot 1/n but do not let me vary epsilon.",
    "Compare 1/n and 2/n with a tolerance slider.",
    "Give me an independent task on 1/n with an epsilon slider.",
    "Give me a tolerance slider for 1/n, starting at 0.0004.",
    "Does 1/n converge to 4? Can I change the tolerance?",
])
def test_unsupported_or_unworked_requests_do_not_get_a_visual(question):
    assert select('math-analysis', question, 'auto', 'default') is None


def test_tutor_visual_format_matches_installed_explorers_and_the_learner_request():
    from backend import render_sims
    for sim_id in render_sims.SIM_IDS:
        block = render_sims.teaching_example(sim_id)
        assert block.startswith("```lh-sim\n") and block.endswith("\n```")
        assert render_sims.parse_sim(block.split("\n")[1])["sim_id"] == sim_id
    tools = {"available_tools": {"simulators": ["bayes-explorer"]}}
    frame = coaching_frame("default", "manual", tools, course_id="statistics", intent="walkthrough",
                           user_message="Show a count diagram with sensitivity 80% and specificity 95%.")
    assert "```lh-sim\n" in frame and '"false_positive_rate":' in frame
    for text in ("What does sensitivity mean?", "Give me an independent exercise with a Bayes diagram."):
        frame = coaching_frame("default", "manual", tools, course_id="statistics", intent="walkthrough", user_message=text)
        assert "```lh-sim\n" not in frame


def test_interactive_request_is_scoped_to_the_current_course_and_assistance():
    from backend.tutor_modes import requested_explorer
    tools = {"simulators": ["bayes-explorer"]}
    assert requested_explorer("statistics", "Can I vary the prior in this count diagram?", tools, "default") == "bayes-explorer"
    for q in ("Show a static count diagram for a prior of 10%.", "No interactive graph, explain the prior.",
              "Give me an independent exercise with an interactive Bayes chart.", "Use only this text: interactive Bayes chart."):
        assert requested_explorer("statistics", q, tools, "default") is None
    assert requested_explorer("statistics", "Interactive prior chart please", {}, "default") is None


def test_interval_input_requires_an_explicit_request_in_a_compatible_mode():
    from backend.tutor_worked_visual import wants_interval_entry
    question = "Make me a different rational inequality to solve solo. Include a way to enter my interval if available."
    assert wants_interval_entry("math-analysis", question, "auto", "default")
    for msg in ("Explain a rational inequality.", "How do I enter my confidence interval?",
                "A rational inequality, no input field. I can enter my interval in chat.",
                "Use only this message: give a rational inequality with a way to enter my interval."):
        assert not wants_interval_entry("math-analysis", msg, "default", "default")
    assert not wants_interval_entry("statistics", question, "default", "default")
    assert not wants_interval_entry("math-analysis", question, "default", "exam")
