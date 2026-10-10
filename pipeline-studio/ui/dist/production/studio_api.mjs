/** Pipeline Studio 2.0 - the API door for the production tabs (moved from Video Pipeline Studio 0.3.8).
 *
 * The moved tabs keep calling useAppApi(); this module is that hook. It returns the host SDK's
 * signed client wrapped by gateApi(): while this PC has no run controls a gated studio route is
 * refused before it is sent, and a 501 run_controls_unavailable answer comes back as the error
 * "Mac/Linux only". It is the only production module that imports the host SDK.
 */
import * as React from "react";
import { useAppApi as useHostApi } from "@kirocrew/app-sdk";
import { gateApi } from "./run_controls.mjs";

export function useAppApi() {
  const api = useHostApi();
  return React.useMemo(() => gateApi(api), [api]);
}
