/** Pipeline Studio 2.0 - KiroCrew page adapter. Hand-authored plain ESM, no build step.
 *
 * app.json ui.pages[].entryPoint names this file (dist/page.mjs, under ui/). It is the only
 * top-level module with bare imports: React and the app SDK come from the host import map.
 * The read-only views are framework-free (./studio.mjs) and are mounted once per component
 * lifetime; a new useAppApi() identity reaches them through a ref, never by remounting.
 *
 * 2.0: the production tabs moved from Video Pipeline Studio 0.3.8 (./production/) are React.
 * They render into an element this component owns; studio.mjs places that element in its
 * content area as the "Production studio" section. On load the page asks the backend whether
 * this PC can run the pipeline (GET /capabilities); until it says yes, every run control in
 * the production tabs is marked aria-disabled with the visible reason "Mac/Linux only".
 */
import React, {useEffect, useRef, useState} from 'react';
import {useAppApi, useTheme} from '@kirocrew/app-sdk';
import {mountPipelineStudio} from './studio.mjs';
import ProductionStudio from './production/studio.mjs';
import * as RC from './production/run_controls.mjs';

export {mountPipelineStudio};

const PRODUCTION_LABEL = 'Production studio';

export default function PipelineStudio() {
  const wrap = useRef(null);
  const node = useRef(null);
  const prod = useRef(null);
  const handle = useRef(null);
  const api = useAppApi();
  const theme = useTheme();
  const apiRef = useRef(api);
  apiRef.current = api;
  const mode = theme?.mode === 'dark' ? 'dark' : 'light';
  const modeRef = useRef(mode);
  modeRef.current = mode;
  const [prodOpen, setProdOpen] = useState(false);

  useEffect(() => {
    const el = node.current;
    const slot = prod.current;
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = new URL('./pipeline-studio.css', import.meta.url).href;
    link.dataset.psStyles = 'pipeline-studio';
    // Hold the first paint until the styles arrive (or fail), so the page never flashes unstyled.
    el.style.visibility = 'hidden';
    const reveal = () => { el.style.visibility = ''; };
    const timer = setTimeout(reveal, 2500);
    link.onload = reveal;
    link.onerror = reveal;
    document.head.appendChild(link);
    handle.current = mountPipelineStudio(el, {
      api: {get: path => apiRef.current.get(path, {redirect: 'error'})},
      hostTheme: modeRef.current,
      production: {slot, label: PRODUCTION_LABEL, onOpen: () => setProdOpen(true)},
    });

    // Run controls: the backend's answer, applied to the chrome and to every run control.
    let queued = false;
    const relock = () => {
      if (queued) return;
      queued = true;
      Promise.resolve().then(() => { queued = false; RC.lockRunControls(slot, RC.runCapabilities()); });
    };
    const unsubscribe = RC.subscribeRunCapabilities(caps => {
      handle.current?.setRunControls(RC.runControlsLabel(caps));
      relock();
    });
    handle.current.setRunControls(RC.runControlsLabel(RC.runCapabilities()));
    RC.loadRunCapabilities({get: (path, options) => apiRef.current.get(path, options)});
    // The tabs re-render their controls; re-mark them after every change React makes.
    const observer = new MutationObserver(relock);
    observer.observe(slot, {childList: true, subtree: true, characterData: true, attributes: true,
      attributeFilter: ['title', 'aria-label']});
    // A locked control does nothing: stop the event before it reaches React's handlers.
    const stop = event => {
      if (!RC.blockedRunControl(event.target)) return;
      if (event.type === 'keydown' && event.key !== 'Enter' && event.key !== ' ') return;
      event.preventDefault();
      event.stopPropagation();
    };
    slot.addEventListener('click', stop, true);
    slot.addEventListener('change', stop, true);
    slot.addEventListener('beforeinput', stop, true);
    slot.addEventListener('keydown', stop, true);

    return () => {
      clearTimeout(timer);
      unsubscribe();
      observer.disconnect();
      slot.removeEventListener('click', stop, true);
      slot.removeEventListener('change', stop, true);
      slot.removeEventListener('beforeinput', stop, true);
      slot.removeEventListener('keydown', stop, true);
      RC.resetRunCapabilities();
      link.onload = null;
      link.onerror = null;
      // Give the production element back to this component's tree before the page clears its own.
      if (wrap.current && slot.parentNode !== wrap.current) wrap.current.appendChild(slot);
      handle.current?.dispose();
      handle.current = null;
      link.remove();
    };
  }, []);

  useEffect(() => { handle.current?.setHostTheme(mode); }, [mode]);

  return React.createElement('div', {ref: wrap, className: 'ps-app'},
    React.createElement('div', {ref: node, className: 'ps-studio'}),
    React.createElement('div', {ref: prod, hidden: true},
      prodOpen ? React.createElement(ProductionStudio, null) : null));
}
