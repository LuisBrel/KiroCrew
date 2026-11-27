/** Top-level Projects tab (Project Studio full-width IDE + Tutor handoff). */
import {askTutor} from '../quiz.mjs';
import {createProjectStudioPane} from './tutor-project.mjs';

export function mount(el, ctx) {
  const {api, store, navigate, render, dialog, toast} = ctx;
  const win = el.ownerDocument?.defaultView || window;
  let lastCourseId = '';

  const studio = createProjectStudioPane({
    win,
    api,
    render,
    dialog,
    toast,
    root: el,
    getCourseId: () => store.get().course?.id || '',
    onReturnToTutor: () => navigate({view: 'tutor'}),
    onProbeInTutor: prompt => askTutor(ctx, store.get().course?.id || '', prompt),
    onReviewInTutor: prompt => askTutor(ctx, store.get().course?.id || '', prompt),
  });

  el.replaceChildren(studio.el);

  const offStore = store.subscribe(st => {
    const cid = st.course?.id || '';
    if (cid && cid !== lastCourseId) {
      lastCourseId = cid;
      studio.load();
    }
  });
  const initCourse = store.get().course?.id || '';
  if (initCourse) {
    lastCourseId = initCourse;
    studio.load();
  }

  return () => {
    offStore();
    studio.dispose();
  };
}
