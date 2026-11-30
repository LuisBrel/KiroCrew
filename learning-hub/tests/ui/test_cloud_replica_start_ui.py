"""Replay the reported two-replica opening against the learner's exact one-replica setup."""
import json

from playwright.sync_api import expect

from backend.tutor_worked_visual import select
from test_chat_tutor import assert_clean, boot


def test_signed_cloud_metadata_replaces_model_final_state_with_learner_start(harness, tmp_path):
    question = ("Give me a replica slider for an API tier at 99% and a required database at 98%, "
                "both starting with one replica. Assume independent failures and one available API replica suffices. "
                "What happens when I move the API tier to two replicas?")
    actual = select("cloud-computing", question, "default", "default")
    wrong = {"sim_id": "cloud-sla-architecture-sim", "params": {"topology": "series", "tiers": [
        {"name": "API", "sla": 0.99, "replicas": 2}, {"name": "Database", "sla": 0.98, "replicas": 1}]}}
    rows = [
        {"role": "user", "seq": 1, "content": question, "meta": {"learningHubWorkedVisual": actual}},
        {"role": "assistant", "seq": 2, "meta": {"turn_stats": {"stop_reason": "stop"}},
         "content": "Change only the API slider.\n\n```lh-sim\n" + json.dumps(wrong) + "\n```"},
        {"role": "done", "seq": 3},
    ]
    context, page = boot(harness, tmp_path, {"initialRows": rows}, viewport=(390, 844))
    reply = page.locator('#lh-panel-tutor .lh-log li[data-role="assistant"]')
    expect(reply.locator('.lh-sim-host[data-sim-mounted="true"]')).to_have_count(1)
    card = reply.locator('[data-part="worked-visual"] .lh-sim-host')
    api = card.get_by_role("slider", name="API replicas", exact=False)
    database = card.get_by_role("slider", name="Database replicas", exact=False)
    expect(api).to_have_value("1")
    expect(database).to_have_value("1")
    expect(card.locator(".lh-sim-readout")).to_contain_text("97.0200%")
    plot = card.get_by_role("img")
    expect(plot).to_have_attribute("aria-label", "API: 99.0000%, Database: 98.0000%. Bar scale 90% to 100%.")
    assert plot.locator("text").all_text_contents()[-3:] == ["90%", "95%", "100%"]
    api_bar = plot.locator("rect").nth(1)
    first_width = float(api_bar.get_attribute("width"))
    # The percentage label is drawn above its bar so contrast is independent of bar color.
    label_box = plot.get_by_text("99.0000%", exact=True).bounding_box()
    bar_box = api_bar.bounding_box()
    assert label_box["y"] + label_box["height"] <= bar_box["y"]
    api.press("ArrowRight")
    expect(api).to_have_value("2")
    expect(database).to_have_value("1")
    expect(card.locator(".lh-sim-readout")).to_contain_text("97.9902%")
    assert float(api_bar.get_attribute("width")) > first_width
    expect(plot).to_have_attribute("aria-label", "API: 99.9900%, Database: 98.0000%. Bar scale 90% to 100%.")
    assert_clean(context)
