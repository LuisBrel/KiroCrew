import type { Action, DashboardState } from "./types.js";

export const initialState: DashboardState = {
  connection: "disconnected",
  snapshot: null,
  selectedTaskId: null,
  message: null,
  error: null,
};

export function reduce(state: DashboardState, action: Action): DashboardState {
  switch (action.type) {
    case "loading":
      return { ...state, connection: "loading", error: null };
    case "loaded": {
      const selectedStillExists = action.snapshot.tasks.some((task) => task.id === state.selectedTaskId);
      return {
        ...state,
        connection: "connected",
        snapshot: action.snapshot,
        selectedTaskId: selectedStillExists ? state.selectedTaskId : null,
        error: null,
      };
    }
    case "disconnected":
      return { ...state, snapshot: null, selectedTaskId: null, connection: "disconnected", error: action.reason };
    case "failed":
      return { ...state, connection: "error", error: action.message };
    case "select-task":
      return { ...state, selectedTaskId: action.taskId };
    case "notice":
      return { ...state, message: action.message };
  }
}

export function taskCounts(state: DashboardState): Readonly<Record<string, number>> {
  const counts: Record<string, number> = {};
  for (const task of state.snapshot?.tasks ?? []) {
    counts[task.state] = (counts[task.state] ?? 0) + 1;
  }
  return counts;
}
