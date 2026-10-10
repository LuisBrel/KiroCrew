/** KiroCrew adapter for the Personal Crew panel.
 *
 * Same pattern as research-studio/ui/index.mjs: React and @kirocrew/app-sdk come
 * from the host's import map (no bundle, no build step, no second React). The
 * panel is plain DOM, mounted once per component lifetime; hook values that
 * change identity are kept in refs so a re-render never wipes unsaved input.
 *
 * Authorization is server-side: useAppApi() sends the dashboard user's own
 * session (same-origin fetch) and the backend refuses anything that is not a
 * positively identified dashboard user.
 */
import React, {useEffect, useRef} from 'react';
import {useAppApi, useAppInfo} from '@kirocrew/app-sdk';
import {mountPanel} from './panel.mjs';

export default function PersonalCrew() {
  const node = useRef(null);
  const api = useAppApi(), info = useAppInfo();
  const apiRef = useRef(api);
  apiRef.current = api;
  useEffect(() => {
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = new URL('./panel.css', import.meta.url).href;
    document.head.appendChild(link);
    const dispose = mountPanel(node.current, {
      api: {
        get: path => apiRef.current.get(path, {redirect: 'error'}),
        post: (path, body) => apiRef.current.post(path, body),
      },
      version: info && info.version,
    });
    return () => { dispose(); link.remove(); };
  }, []);
  return React.createElement('div', {ref: node, style: {minHeight: '100%'}});
}
