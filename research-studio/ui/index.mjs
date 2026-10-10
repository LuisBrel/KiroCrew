/** KiroCrew adapter. React, its hooks and ChatPanel come from the host import map.
 * One controller-view mount per component lifetime; changing hook identities must
 * not erase in-memory drafts. Host/session authorization remains server-side.
 */
import React, {useEffect, useRef, useState} from 'react';
import {useAppApi, useNavigate, useTheme, useAppInfo, ChatPanel} from '@kirocrew/app-sdk';
import {mountStudio} from './app.mjs';
import {NATIVE_CHAT_WARNING} from './presentation.mjs';

class ConversationBoundary extends React.Component {
  constructor(props) {super(props); this.state = {error: null};}
  static getDerivedStateFromError(error) {return {error};}
  render() {
    if (this.state.error) return React.createElement('div', {className: 'rs-banner rs-error', role: 'alert'},
      'The native conversation could not render. Your Studio records are unchanged. Open the linked session in KiroCrew Sessions and check the host SDK version.');
    return this.props.children;
  }
}
function Conversation({slot, theme, onClose}) {
  const panel = useRef(null), previousFocus = useRef(null);
  const warningId = useRef(null);
  if (!warningId.current) warningId.current = 'rs-native-panel-warning-' + crypto.randomUUID();
  useEffect(() => {
    previousFocus.current = document.activeElement;
    panel.current?.querySelector('button')?.focus();
    return () => {if (previousFocus.current?.isConnected) previousFocus.current.focus({preventScroll:true});};
  }, []);
  // Modeless: native chat popovers can remain in the host's own portal layer.
  // Do not put ChatPanel inside a modal top-layer dialog with incompatible portals.
  return React.createElement('section', {
    ref: panel, className: 'rs-studio rs-native-panel', 'data-theme': theme,
    'aria-label': 'Native KiroCrew research conversation',
    'aria-describedby': warningId.current,
    onKeyDown: e => {if (e.key === 'Escape' && !e.defaultPrevented && !document.querySelector('dialog[open]')) {e.stopPropagation(); onClose();}}
  },
    React.createElement('header', {className: 'rs-row rs-between'},
      React.createElement('strong', null, 'Native research conversation'),
      React.createElement('button', {className: 'rs-btn', onClick: onClose, type: 'button'}, 'Close conversation')),
    React.createElement('p', {className: 'rs-small rs-muted'},
      'A real host session. Messages are not automatically learner assessments; submit and review work in the Studio to record progress.'),
    React.createElement('p', {id: warningId.current, className: 'rs-inline-note rs-native-chat-warning'}, NATIVE_CHAT_WARNING),
    React.createElement('div', {style: {flex:1,minHeight:0,display:'flex'}},
      React.createElement(ConversationBoundary, {key:slot}, React.createElement(ChatPanel, {slotKey:slot,conversationOnly:true}))))
}
export default function ResearchStudio() {
  const node = useRef(null);
  const api = useAppApi(), navigate = useNavigate(), theme = useTheme(), info = useAppInfo();
  const apiRef = useRef(api), navRef = useRef(navigate), activeRef = useRef(true);
  apiRef.current = api; navRef.current = navigate; activeRef.current = info?.active !== false;
  const [chat, setChat] = useState(null);
  useEffect(() => {
    const link = document.createElement('link');
    link.rel = 'stylesheet'; link.href = new URL('./studio.css', import.meta.url).href;
    link.onload=()=>node.current?.dispatchEvent(new Event('rs:presentation-ready'));
    link.onerror=()=>node.current?.dispatchEvent(new Event('rs:presentation-failed'));
    document.head.appendChild(link);
    node.current.dataset.embedded='true';
    const dispose = mountStudio(node.current, {
      api: {
        get: path => apiRef.current.get(path, {redirect:'error'}),
        post: (path,data) => apiRef.current.post(path,data,{redirect:'error'}),
        async download(path) {
          if (!/^\/api\/apps\/research-studio\/projects\/[a-f0-9]+\/(export(?:\?private=1)?|manuscript\.html)$/.test(path)) throw new Error('Invalid export route');
          const response = await fetch(path, {redirect:'error', credentials:'same-origin'});
          if (!response.ok) throw new Error('Export failed: HTTP ' + response.status);
          return response.blob();
        }
      },
      host:true, isActive:()=>activeRef.current,
      navigate: path=>navRef.current(path), openConversation:slot=>setChat(slot)
    });
    return () => {link.onload=null;link.onerror=null;dispose(); link.remove();};
  }, []);
  useEffect(() => {if(node.current)node.current.dataset.hostTheme=theme?.mode||'light';},[theme?.mode]);
  return React.createElement(React.Fragment,null,
    React.createElement('div',{ref:node,className:'rs-studio'}),
    chat?React.createElement(Conversation,{slot:chat,theme:theme?.mode||'light',onClose:()=>setChat(null)}):null);
}
