/** KiroCrew adapter for the Personal Crew panel.
 *
 * Same pattern as research-studio/ui/index.mjs: React and @kirocrew/app-sdk come
 * from the host's import map (no bundle, no build step, no second React). The
 * panel is plain DOM, mounted once per component lifetime; hook values that
 * change identity are kept in refs so a re-render never wipes unsaved input.
 * The panel module and stylesheet carry the app version in their URL so an app
 * update cannot silently keep rendering the previous UI from the module cache.
 *
 * Authorization is server-side: useAppApi() sends the dashboard user's own
 * session (same-origin fetch) and the backend refuses anything that is not a
 * positively identified dashboard user.
 */
import React, {useEffect, useRef} from 'react';
import {useAppApi, useAppInfo} from '@kirocrew/app-sdk';

export default function PersonalCrew() {
  const node = useRef(null);
  const api = useAppApi(), info = useAppInfo();
  const version = info && info.version || 'development';
  const apiRef = useRef(api);
  apiRef.current = api;
  useEffect(() => {
    let alive = true;
    let dispose = null;
    let link = null;
    const cssUrl = new URL('./panel.css', import.meta.url);
    const moduleUrl = new URL('./panel.mjs', import.meta.url);
    cssUrl.searchParams.set('v', version);
    moduleUrl.searchParams.set('v', version);
    link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = cssUrl.href;
    document.head.appendChild(link);
    import(moduleUrl.href).then(({mountPanel}) => {
      if (!alive) return;
      dispose = mountPanel(node.current, {
        api: {
          get: path => apiRef.current.get(path, {redirect: 'error'}),
          post: (path, body) => apiRef.current.post(path, body),
        },
        version,
      });
    });
    return () => {
      alive = false;
      if (dispose) dispose();
      if (link) link.remove();
    };
  }, [version]);
  return React.createElement('div', {ref: node, style: {minHeight: '100%'}});
}
