/** Safe opt-in macOS Apple Reminders & iMessage outreach modal + mode-switching policy control. */
import {h, button, replace} from '../dom.mjs';
import {friendlyError} from '../api.mjs';

export function openOutreachDialog({api, dialog, toast, courseId, initialPreview = ''} = {}) {
  if (!api || !dialog) return null;
  let settings = null;
  let support = null;
  let activePreview = null;

  function showDelivery(result, success) {
    activePreview = null;
    renderPreview();
    if (result?.status === 'blocked' && result.fix_hint) {
      statusLine.textContent = `${result.error} ${result.fix_hint}`;
    } else if (result?.status === 'sent') {
      toast?.(success());
    } else {
      statusLine.textContent = 'Outreach delivery could not be confirmed.';
    }
  }

  const statusLine = h('p', {class: 'lh-small', text: 'Checking macOS Reminders & iMessage support…'});
  const remCheck = h('input', {type: 'checkbox', disabled: true});
  const msgCheck = h('input', {type: 'checkbox', disabled: true});
  const digestCheck = h('input', {type: 'checkbox', disabled: true});
  const listInput = h('input', {type: 'text', class: 'lh-input', value: 'Learning Hub', attrs: {'aria-label': 'Apple Reminders list name'}});
  const hourInput = h('input', {type: 'number', class: 'lh-input', min: '8', max: '21', value: '19', attrs: {'aria-label': 'Daily check-in hour'}});
  const minInput = h('input', {type: 'number', class: 'lh-input', min: '0', max: '59', value: '0', attrs: {'aria-label': 'Daily check-in minute'}});
  const previewBox = h('div', {class: 'lh-outreach-preview', hidden: true});
  const saveBtn = button('Save preferences', {cls: 'lh-btn-sm', onClick: () => savePrefs()});
  const remPreviewBtn = button('Preview study Reminders', {cls: 'lh-btn-sm', primary: true, onClick: () => loadPreview('reminders')});
  const msgPreviewBtn = button('Preview iMessage check-in', {cls: 'lh-btn-sm', onClick: () => loadPreview('imessage')});

  function syncUi() {
    const macOk = !!support?.supported;
    const msgOk = !!support?.imessage_supported;
    remCheck.disabled = !macOk;
    msgCheck.disabled = !msgOk;
    digestCheck.disabled = !msgOk || !msgCheck.checked;
    if (settings) {
      remCheck.checked = !!settings.reminders_enabled;
      msgCheck.checked = !!settings.imessage_enabled;
      digestCheck.checked = !!settings.daily_digest_enabled;
      listInput.value = settings.reminders_list || 'Learning Hub';
      hourInput.value = String(settings.digest_hour ?? 19);
      minInput.value = String(settings.digest_minute ?? 0);
    }
    remPreviewBtn.disabled = !macOk;
    msgPreviewBtn.disabled = !msgOk;
    if (!macOk) {
      statusLine.textContent = `Outreach unavailable here (${support?.reason || 'macOS only'}). Study plans stay inside Learning Hub.`;
    } else if (!msgOk) {
      statusLine.textContent = `Reminders ready via Shortcuts bridge. iMessage requires 1 configured owner handle (${support?.imessage_reason || 'not configured'}).`;
    } else {
      statusLine.textContent = 'Ready on this Mac. Reminders & iMessage run only when toggled on above and confirmed in Preview.';
    }
  }

  async function savePrefs() {
    saveBtn.disabled = true;
    try {
      const patch = {
        reminders_enabled: !!remCheck.checked,
        imessage_enabled: !!msgCheck.checked,
        daily_digest_enabled: !!msgCheck.checked && !!digestCheck.checked,
        reminders_list: listInput.value.trim() || 'Learning Hub',
        digest_hour: Math.max(8, Math.min(21, Number(hourInput.value) || 19)),
        digest_minute: Math.max(0, Math.min(59, Number(minInput.value) || 0)),
      };
      settings = await api.post(api.paths.outreachSettings(), patch);
      syncUi();
      toast?.('Outreach settings saved.');
    } catch (err) {
      toast?.(friendlyError(err));
    } finally {
      saveBtn.disabled = false;
    }
  }

  function renderPreview() {
    if (!activePreview) { previewBox.hidden = true; return; }
    previewBox.hidden = false;
    if (activePreview.kind === 'reminders') {
      const items = activePreview.data.items || [];
      replace(
        previewBox,
        h('h4', {text: `Preview: Add ${items.length} reminder(s) to “${activePreview.data.list_name}”`}),
        h('ul', {class: 'lh-outreach-items'}, items.map(it => h('li', null, h('strong', {text: it.title}), h('p', {class: 'lh-small', text: it.notes})))),
        !activePreview.data.reminders_enabled
          ? h('p', {class: 'lh-small', text: 'Enable “Allow Apple Reminders sync” above and save before confirming.'})
          : null,
        h('div', {class: 'lh-row'},
          button('Confirm & add to Reminders', {
            primary: true,
            attrs: {disabled: !activePreview.data.reminders_enabled},
            onClick: async event => {
              const confirm = event.currentTarget;
              confirm.disabled = true;
              try {
                const out = await api.post(api.paths.outreachRemindersCommit(), {preview_token: activePreview.data.preview_token});
                showDelivery(out, () => `Added ${out.added} reminder(s) to ${out.list_name}.`);
              } catch (err) {
                toast?.(friendlyError(err));
              }
            },
          }),
          button('Cancel', {onClick: () => { activePreview = null; renderPreview(); }}),
        ),
      );
      return;
    }
    const d = activePreview.data;
    replace(
      previewBox,
      h('h4', {text: `Preview: Send iMessage to owner (${d.handle_masked || '***'})`}),
      h('p', {class: 'lh-outreach-msg', text: d.message}),
      !d.imessage_enabled
        ? h('p', {class: 'lh-small', text: 'Enable “Allow single-handle iMessage check-ins” above and save before sending.'})
        : null,
      h('div', {class: 'lh-row'},
        button('Confirm & send iMessage', {
          primary: true,
          attrs: {disabled: !d.imessage_enabled},
          onClick: async event => {
            const confirm = event.currentTarget;
            confirm.disabled = true;
            try {
              const out = await api.post(api.paths.outreachImessageSend(), {preview_token: d.preview_token, course_id: courseId || undefined});
              showDelivery(out, () => 'Study check-in sent via iMessage.');
            } catch (err) {
              toast?.(friendlyError(err));
            }
          },
        }),
        button('Cancel', {onClick: () => { activePreview = null; renderPreview(); }}),
      ),
    );
  }

  async function loadPreview(kind) {
    try {
      const data = kind === 'reminders'
        ? await api.post(api.paths.outreachRemindersPreview(), {course_id: courseId})
        : await api.post(api.paths.outreachImessagePreview(), {course_id: courseId});
      activePreview = {kind, data};
      renderPreview();
    } catch (err) {
      toast?.(friendlyError(err));
    }
  }

  msgCheck.addEventListener('change', syncUi);

  const handle = dialog({
    title: 'Reminders & iMessage study check-ins',
    description: 'Opt-in notifications and to-dos from your SQLite study plan. Nothing is ever sent without preview confirmation.',
    body: () => h('div', {class: 'lh-outreach-dialog', dataset: {part: 'outreach-dialog'}},
      statusLine,
      h('label', {class: 'lh-outreach-row'}, remCheck, h('span', {text: 'Allow Apple Reminders sync (Shortcuts bridge)'})),
      h('div', {class: 'lh-outreach-row'}, h('span', {class: 'lh-small', text: 'Reminders list'}), listInput),
      h('label', {class: 'lh-outreach-row'}, msgCheck, h('span', {text: 'Allow single-handle iMessage check-ins'})),
      h('label', {class: 'lh-outreach-row'}, digestCheck, h('span', {text: 'Allow scheduled daily KPI digest (quiet hours 22:00–08:00)'})),
      h('div', {class: 'lh-outreach-row'}, h('span', {class: 'lh-small', text: 'Digest time (24h)'}), hourInput, h('span', {text: ':'}), minInput),
      h('div', {class: 'lh-row'}, saveBtn, remPreviewBtn, msgPreviewBtn),
      previewBox,
    ),
  });

  Promise.all([
    api.get(api.paths.outreachStatus()).catch(() => null),
  ]).then(([st]) => {
    if (st) {
      support = st;
      settings = st.settings || null;
      syncUi();
      if (initialPreview === 'reminders' && st.reminders_supported) loadPreview('reminders');
      else if (initialPreview === 'imessage' && st.imessage_supported) loadPreview('imessage');
    } else {
      statusLine.textContent = 'Could not read outreach status from Learning Hub backend.';
    }
  });
  return handle;
}
