"""R16 H6: the three tutor add-ons work together inside H1's real tutor view.

H2 (Create), H3 (offers) and H4 (session pack) were each tested in their own harness with a fake ctx. Here the real
ui/app/views/tutor.mjs mounts the real modules on G4's chat harness (test_chat_tutor.boot: fake host, the REAL
render bridge), and one reply carrying an lh-offer block runs the whole chain: H1's composer sends it with Enter,
the bridge lifts the offer into render.offers, H1's onReply hands it to H3, H3's chip calls H2's createResource.
Offline: no network, no app data written outside tmp_path.
"""
from test_chat_tutor import assert_clean, boot

P = '#lh-panel-tutor'
OFFER_REPLY = ('The partial sums settle on $a/(1-r)$ when $|r| < 1$.\n\n```lh-offer\n'
               '{"kind": "diagram", "topic": "partial sums of a geometric series"}\n```')


def test_create_offers_and_pack_mount_together_and_chain_in_the_real_tutor(harness, tmp_path):
    h, page = boot(harness, tmp_path, {'reply': OFFER_REPLY})
    page.wait_for_selector(f'{P} [data-part="create"]', timeout=10000)                     # H2 in the composer
    assert page.locator(f'{P} [data-part="header-slot"] .lh-pack-end').count() == 1        # H4 in the header

    page.click(f'{P} button:has-text("Tutor settings")')
    pop = page.locator(f'{P} [data-part="tutor-settings"]')
    pop.wait_for(state='visible')
    assert pop.locator('fieldset[data-lh-offers="settings"] input[type=radio]').count() == 3  # H3: Off / Ask / Auto
    assert pop.locator('[data-part="settings-slot"] fieldset').count() == 2                   # H3 + H4 controls
    assert not pop.locator('.lh-settings-empty').is_visible()
    page.keyboard.press('Escape')
    pop.wait_for(state='hidden')

    page.fill(f'{P} textarea', 'Why does it converge?')
    page.keyboard.press('Enter')                                                            # H1: Enter sends
    chip = page.locator(f'{P} .lh-offer[data-kind="diagram"] .lh-offer-make')
    chip.wait_for(timeout=15000)                                                            # H3 got render.offers
    reply = page.locator(f'{P} .lh-msg.tutor .lh-bubble').last.inner_text()
    assert 'lh-offer' not in reply and '"kind"' not in reply                               # the block is never shown
    assert page.locator(f'{P} .lh-offer').count() == 1
    chip.click()
    page.locator(f'{P} .lh-mc[data-kind="diagram"]').wait_for(timeout=8000)                # H2 made the card

    assert page.locator(f'{P} textarea').count() == 1                                       # H1's composer rules
    assert page.locator(f'{P} button[type=submit]').count() == 1
    assert_clean(h)
