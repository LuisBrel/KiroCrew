/** Modules uses the degree response with the complete handbook catalog supplied by
 * the test. Keeping the 50-row catalog in the source JSON avoids a second fixture copy. */
import {assessmentDegree, DEGREE, STUDY, routes as degreeRoutes} from './degree.mjs';

export {DEGREE, STUDY};

const API = '/apps/learning-hub/api';
const catalogRoute = {
  method: 'GET',
  pattern: new RegExp(`^${API}/study/degree$`),
  handle: () => {
    if (window.__lhHarness?.degreeFail) {
      const error = new Error('HTTP 503: degree fixture unavailable');
      error.status = 503;
      throw error;
    }
    if (window.__lhHarness?.catalogUnavailable) {
      return {...DEGREE, handbook: {
        ...DEGREE.handbook, state: 'unavailable', catalog: null,
        detail: 'The recorded handbook catalog could not be read (ValueError).',
      }};
    }
    if (window.__lhHarness?.degreeAssessment) return assessmentDegree();
    const catalog = window.__lhHarness?.catalog;
    return catalog
      ? {...DEGREE, handbook: {...DEGREE.handbook, catalog}}
      : DEGREE;
  },
};

export const routes = [
  catalogRoute,
  ...degreeRoutes.filter(row => !String(row.pattern).includes('/study/degree')),
];

export const name = 'modules';
