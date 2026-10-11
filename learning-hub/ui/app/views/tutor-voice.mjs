/**
 * The tutor's voice settings add-on (R16 hook contract).
 *
 * The tutor offers narration and podcast jobs through its offers add-on, so the voice the
 * learner picks applies to exactly those renders -- which is why this control lives in the
 * Tutor settings popover next to the other per-conversation settings rather than in the
 * Content studio only. It opens the same dialog the studio uses, so there is one place
 * where a voice is chosen, one place where it is auditioned, and one place where it is
 * saved.
 *
 * Deliberately only a settings entry: a "play" control here would promise the tutor
 * talking, and nothing in this app renders the tutor's own replies to audio.
 */
import {button} from '../dom.mjs';
import {openVoiceSettings} from '../voice-dialog.mjs';

export function mountVoice(hctx) {
  const slot = hctx && hctx.settingsSlot;
  if (!slot) return {alive: true};
  // The hooks run again whenever the open conversation changes, so the slot must be
  // filled once -- a second button would be a second way to do the same thing.
  if (slot.querySelector('[data-part="tutor-voice-settings"]')) return {alive: true};

  const open = button('Voice settings', {icon: 'tools', attrs: {'aria-haspopup': 'dialog'},
    onClick: () => openVoiceSettings({api: hctx.api, dialog: hctx.dialog, toast: hctx.toast},
                                     {kind: 'narration'})});
  open.dataset.part = 'tutor-voice-settings';

  slot.appendChild(open);
  return {alive: true};
}
